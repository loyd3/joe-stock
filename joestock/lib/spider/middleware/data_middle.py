import logging
import threading
from joestock.core.spider.base.base_scraper import BaseScraper
from joestock.core.spider.opera.scrapy_data_saver import ScrapyDataSaver
from joestock.core.spider.opera.scrapy_process import ScrapyProcess
from joestock.core.spider.opera.scrapy_result import ScrapyResult
from joestock.lib.utils.common import get_timestamp
from joestock.lib.utils.format import convert_dict_keys


logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class DataMiddle(BaseScraper):
    """
    通用数据爬虫中间件，支持通过参数初始化，支持多进程/多线程爬取。
    
    注意：配置已从 JSON 文件迁移到数据库，请使用 config_manager 从数据库加载配置。
    """
    DEFAULT_ATTRS = [
        'script_name', 'resulter', 'database_config_param', 'database_config_name', 'search_conditions',
        'headers', 'proxy', 'saver', 'target_dir', 'save_path',
        'enable_new_only', 'enable_save_database', 'enable_multi_process'
    ]

    def __init__(self, params=None):
        """
        初始化数据爬虫中间件。
        Args:
            params: 参数字典（通常从数据库加载）。
        """
        if not params:
            raise ValueError("必须提供 params 参数（建议使用 config_manager 从数据库加载配置）")
        
        # 批量初始化属性为 None 或默认值
        super().__init__(params)
        for attr in self.DEFAULT_ATTRS:
            setattr(self, attr, None)
        self.count_lock = threading.Lock()

        # 从参数初始化
        self.init_by_params(params)
        self.init_saver()
        self.init_resulter()
        self.init_processor()

    def init_by_params(self, params):
        try:
            for key, value in params.items():
                setattr(self, key, value)
        except Exception as e:
            logging.error(f"通过参数初始化对象失败：{str(e)}")

    def init_saver(self):
        try:
            self.saver = ScrapyDataSaver()
            if self.enable_save_database:
                self.database_config_param = convert_dict_keys(self.database_config_param)
                self.saver.init_saver_engine(self.database_config_name, self.database_config_param)
        except Exception as e:
            logging.error(f"初始化保存器失败：{str(e)}")

    def init_resulter(self):
        try:
            start_time = get_timestamp()
            self.resulter = ScrapyResult(self.script_name, start_time)
        except Exception as e:
            logging.error(f"初始化结果处理器失败：{str(e)}")

    def init_processor(self):
        try:
            self.processor = ScrapyProcess()
        except Exception as e:
            logging.error(f"初始化多线程处理器失败：{str(e)}")

    def start_scraper(self):
        """
        启动爬虫程序，根据配置串行或并行处理搜索关键词。
        Returns:
            dict: 爬取结果信息。
        """
        threads = []
        for search_condition in getattr(self, 'search_conditions', []) or []:
            self.search_name = search_condition.get('name')
            if self.enable_save_database or not self.enable_multi_process:
                self.scrape_data(search_condition)
            elif self.enable_multi_process:
                args = (search_condition.get('value'),)
                thread = threading.Thread(target=self.scrape_data, args=args)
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

    def scrape_data(self, search_condition):
        """
        数据爬取主逻辑（需子类实现）。
        """
        raise NotImplementedError

