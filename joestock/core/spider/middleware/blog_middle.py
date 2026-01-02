import logging
import threading

from joestock.lib.parser.html_parser import ParseHtml
from joestock.lib.http.http_client import request_main as req

from joestock.core.spider.base.base_scraper import BaseScraper
from joestock.core.spider.opera.scrapy_data_saver import ScrapyDataSaver
from joestock.core.spider.opera.scrapy_process import ScrapyProcess
from joestock.core.spider.opera.scrapy_result import ScrapyResult
from joestock.lib.utils.common import get_timestamp
from joestock.lib.utils.format import format_url_by_template, convert_dict_keys

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')


# 爬取不需要登录的博客类型的页面
class BlogMiddle(BaseScraper):
    """
    博客类页面的通用爬虫中间件，支持通过参数初始化，支持多进程/多线程爬取。
    
    注意：配置已从 JSON 文件迁移到数据库，请使用 config_manager 从数据库加载配置。
    """
    DEFAULT_ATTRS = [
        'script_name', 'resulter', 'database_config_param', 'database_config_name', 'search_keys',
        'paging_url', 'search_url', 'search_key', 'search_name', 'headers', 'proxy', 'saver',
        'detail_href', 'detail_url', 'detail_paging_url', 'target_dir', 'save_path',
        'enable_new_only', 'enable_save_database', 'enable_multi_process',
        'current_page', 'page_count', 'page_index'
    ]

    def __init__(self, params=None):
        """
        初始化 BlogMiddle。
        Args:
            params: 参数字典（通常从数据库加载）。
        """
        if not params:
            raise ValueError("必须提供 params 参数（建议使用 config_manager 从数据库加载配置）")
        
        # 批量初始化属性为 None 或默认值
        super().__init__(params)
        for attr in self.DEFAULT_ATTRS:
            setattr(self, attr, None)
        self.current_page = 1
        self.page_count = 1
        self.page_index = 1
        self.count_lock = threading.Lock()

        # 从参数初始化
        self.init_by_params(params)
        self.init_saver()
        self.init_resulter()
        self.init_processor()

    def init_by_params(self, params):
        """
        通过参数对象初始化爬虫。
        Args:
            params: 参数字典。
        """
        try:
            for key, value in params.items():
                setattr(self, key, value)
        except Exception as e:
            logging.error(f"通过参数初始化对象失败：{str(e)}")

    def init_saver(self):
        """
        初始化数据保存器。
        """
        try:
            self.saver = ScrapyDataSaver()
            if self.enable_save_database:
                self.database_config_param = convert_dict_keys(self.database_config_param)
                self.saver.init_saver_engine(self.database_config_name, self.database_config_param)
        except Exception as e:
            logging.error(f"初始化保存器失败：{str(e)}")

    def init_resulter(self):
        """
        初始化结果处理器。
        """
        try:
            start_time = get_timestamp()
            self.resulter = ScrapyResult(self.script_name, start_time)
        except Exception as e:
            logging.error(f"初始化结果处理器失败：{str(e)}")

    def init_processor(self):
        """
        初始化多进程处理器。
        """
        try:
            self.processor = ScrapyProcess()
        except Exception as e:
            logging.error(f"初始化多线程处理器失败：{str(e)}")

    def scrape_page_list(self, url):
        """
        爬取页面列表。
        Args:
            url: 列表页 URL。
        Returns:
            页面条目列表。
        """
        try:
            request_data = req.request('get', url, proxy=self.proxy, headers=self.headers, verify=True)
            if request_data.status_code == 200:
                parse_html = ParseHtml(request_data.text)
                self.get_pagination(parse_html)
                return self.get_page_list(parse_html)
            else:
                raise Exception(f"请求异常：{url}, Error Code: {request_data.status_code}")
        except Exception as e:
            logging.error(f"请求链接失败：{url}, 异常信息：{str(e)}")
            raise

    def scrape_page_detail(self, page, search_key=None):
        """
        爬取详情页（需子类实现）。
        """
        raise NotImplementedError

    def scrape_whole_page(self, search_key):
        """
        针对给定的搜索关键词，爬取整个网页，并处理分页。
        Args:
            search_key: 搜索关键词。
        """
        self.search_key = search_key
        search_url = format_url_by_template(self.search_url, self.__dict__)
        self._scrape_page_list_and_details(search_url, search_key)
        for i in range(2, self.page_count + 1):
            self.page_index = i
            page_url = format_url_by_template(self.paging_url, self.__dict__)
            self._scrape_page_list_and_details(page_url, search_key)

    def _scrape_page_list_and_details(self, page_url, search_key):
        """
        爬取指定页面URL的页面列表，并针对列表中的每个页面进行详细信息的爬取。
        Args:
            page_url: 页面列表的URL。
            search_key: 搜索关键字。
        """
        page_list = self.scrape_page_list(page_url)
        if page_list:
            for page in page_list:
                self.scrape_page_detail(page, search_key)
        else:
            logging.warning(f"未能从{page_url}获取页面列表。")

    def start_scraper(self):
        """
        启动爬虫程序，根据配置串行或并行处理搜索关键词，并爬取相关页面。
        Returns:
            dict: 爬取结果信息。
        """
        threads = []
        for search_key in self.search_keys:
            self.search_name = search_key.get('name')
            if self.enable_save_database or not self.enable_multi_process:
                self.scrape_whole_page(search_key.get('value'))
            elif self.enable_multi_process:
                args = (search_key.get('value'),)
                thread = threading.Thread(target=self.scrape_whole_page, args=args)
                threads.append(thread)
                thread.start()
        for thread in threads:
            thread.join()
        end_time = get_timestamp()
        self.resulter.set_consume_time_str(end_time)
        result_info = self.resulter.get_result_info()
        return {
            'msg': '爬取完成',
            'code': 200,
            'data': result_info
        }

    def scrapy_detail_page_content(self, url):
        """
        从给定的URL爬取详情页的内容。
        Args:
            url: 详情页的URL。
        Returns:
            详情内容或空字符串。
        """
        try:
            request_detail = req.request('get', url, proxy=self.proxy, headers=self.headers, verify=True)
            if request_detail.status_code == 200:
                parse_html = ParseHtml(request_detail.text)
                return self.get_detail_page_content(parse_html)
            else:
                logging.error(f"请求失败：{url}, 状态码：{request_detail.status_code}")
        except Exception as e:
            logging.error(f"请求详情页时发生异常：{url}, 异常信息：{str(e)}")
        return ''

