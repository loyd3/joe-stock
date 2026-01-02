from typing import Any, Dict, Optional


class BaseScraper:
    """
    爬虫基类，定义所有爬虫应实现的接口和通用初始化逻辑。
    子类需实现各自的页面解析与爬取方法。
    
    注意：配置已从 JSON 文件迁移到数据库，请使用 config_manager 从数据库加载配置。
    """
    def __init__(self, params: Optional[Dict[str, Any]] = None):
        """
        初始化爬虫基类。
        Args:
            params: 参数字典（通常从数据库加载）。
        """
        self.params = params or {}
        # 可扩展：日志、状态等
        # self.logger = ...
        if not params:
            raise ValueError("必须提供 params 参数（建议从数据库加载配置）")

    # 通过参数对象初始化
    def init_by_params(self, params: Dict[str, Any]):
        """
        通过参数对象初始化爬虫。
        Args:
            params: 参数字典。
        """
        raise NotImplementedError("子类需实现 init_by_params 方法")

    # 通过参数对象初始化
    def init_saver(self):
        """
        初始化数据保存器。
        """
        raise NotImplementedError("子类需实现 init_saver 方法")

    # 获取列表页
    def get_page_list(self, html: str):
        """
        解析列表页 HTML，返回页面条目列表。
        Args:
            html: 列表页 HTML 内容。
        Returns:
            页面条目列表。
        """
        raise NotImplementedError("子类需实现 get_page_list 方法")

    # 获取详情页
    def get_page_detail(self, html: str):
        """
        解析详情页 HTML，返回详情内容。
        Args:
            html: 详情页 HTML 内容。
        Returns:
            详情内容。
        """
        raise NotImplementedError("子类需实现 get_page_detail 方法")

    # 获取页码
    def get_pagination(self, html: str):
        """
        解析分页信息。
        Args:
            html: HTML 内容。
        Returns:
            分页信息。
        """
        raise NotImplementedError("子类需实现 get_pagination 方法")

    # 获取详情页内容
    def get_detail_page_content(self, html: str):
        """
        获取详情页内容。
        Args:
            html: 详情页 HTML 内容。
        Returns:
            详情内容。
        """
        raise NotImplementedError("子类需实现 get_detail_page_content 方法")

    # 爬取列表
    def scrape_page_list(self, url: str):
        """
        爬取列表页。
        Args:
            url: 列表页 URL。
        Returns:
            页面条目列表。
        """
        raise NotImplementedError("子类需实现 scrape_page_list 方法")

    # 爬取详情页
    def scrape_page_detail(self, page: Any, search_key: Optional[str] = None):
        """
        爬取详情页。
        Args:
            page: 页面对象。
            search_key: 可选，搜索关键词。
        Returns:
            详情内容。
        """
        raise NotImplementedError("子类需实现 scrape_page_detail 方法")

    # 爬取整个页面 包括列表页和详情页
    def scrape_whole_page(self, search_key: str):
        """
        爬取整个页面，包括列表页和详情页。
        Args:
            search_key: 搜索关键词。
        Returns:
            全部内容。
        """
        raise NotImplementedError("子类需实现 scrape_whole_page 方法")

    # 开始爬取
    def start_scraper(self):
        """
        启动爬虫。
        """
        raise NotImplementedError("子类需实现 start_scraper 方法")

    # 爬取详细的分页内容
    def scrapy_detail_page_content(self, url: str):
        """
        爬取详细分页内容。
        Args:
            url: 详情页 URL。
        Returns:
            详情内容。
        """
        raise NotImplementedError("子类需实现 scrapy_detail_page_content 方法")

    def simulate_whole_page(self):
        """
        模拟爬取整个页面。
        """
        raise NotImplementedError("子类需实现 simulate_whole_page 方法")

    def simulate_page_list(self):
        """
        模拟爬取列表页。
        """
        raise NotImplementedError("子类需实现 simulate_page_list 方法")

    def simulate_page_detail(self, page: Any):
        """
        模拟爬取详情页。
        Args:
            page: 页面对象。
        """
        raise NotImplementedError("子类需实现 simulate_page_detail 方法")

