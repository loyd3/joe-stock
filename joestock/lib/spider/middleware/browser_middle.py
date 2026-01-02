import logging
import time

from joestock.lib.parser.html_parser import ParseHtml
from joestock.lib.http.http_client import request_main as req
from joestock.core.spider.base.base_scraper import BaseScraper
from joestock.lib.utils.format import format_url_by_template

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class BrowserMiddle(BaseScraper):
    """
    基于浏览器自动化的爬虫中间件，支持通过 start_url 或参数初始化。
    注意：需要安装 selenium 或 playwright 等浏览器自动化库
    """
    DEFAULT_ATTRS = [
        'start_url', 'current_page', 'page_count', 'page_index', 'browser_simulate',
        'search_keys', 'search_url', 'paging_url', 'proxy', 'headers'
    ]

    def __init__(self, start_url=None, params=None):
        """
        初始化 BrowserMiddle。
        Args:
            start_url: 可选，起始 URL。
            params: 可选，参数字典。
        """
        for attr in self.DEFAULT_ATTRS:
            setattr(self, attr, None)
        self.start_url = start_url
        self.current_page = 1
        self.page_count = 1
        self.page_index = 1
        if params:
            for key, value in params.items():
                setattr(self, key, value)
        # 浏览器模拟功能需要额外配置
        # self.start_browser()

    def start_browser(self):
        """启动浏览器模拟器。"""
        # 需要安装并配置浏览器自动化库
        # from joestock.lib.browser.selenium_simulate import SeleniumSimulate
        # self.browser_simulate = SeleniumSimulate()
        logging.warning("浏览器模拟功能需要额外配置")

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
            if request_data and request_data.status_code == 200:
                parse_html = ParseHtml(request_data.text)
                self.get_pagination(parse_html)
                return self.get_page_list(parse_html)
            else:
                raise Exception(f"请求异常：{url}, Error Code: {getattr(request_data, 'status_code', 'unknown')}")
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
        启动爬虫程序，串行处理搜索关键词并爬取相关页面。
        Returns:
            dict: 爬取结果信息。
        """
        for search_key in self.search_keys:
            self.scrape_whole_page(getattr(search_key, 'value', search_key))
        return {
            'msg': '爬取完成',
            'code': 200
        }

    def scrapy_detail_page_content(self, url):
        """
        爬取详细分页内容。
        Args:
            url: 详情页 URL。
        Returns:
            详情内容。
        """
        time.sleep(2)
        try:
            request_detail = req.request('get', url, proxy=self.proxy, headers=self.headers, verify=True)
            logging.info(f"请求链接：{url}")
            if request_detail and request_detail.status_code == 200:
                parse_html = ParseHtml(request_detail.text)
                return self.get_detail_page_content(parse_html)
            else:
                logging.error(f"请求失败：{url}, 状态码：{getattr(request_detail, 'status_code', 'unknown')}")
        except Exception as e:
            logging.error(f"请求详情页时发生异常：{url}, 异常信息：{str(e)}")
        return ''

