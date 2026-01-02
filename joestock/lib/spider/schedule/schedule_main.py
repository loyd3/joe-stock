import os
import importlib
from joestock.core.spider.config_manager import get_config_manager

# 获取项目根目录
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
SCRAPERS_DIR = os.path.join(BASE_DIR, 'joestock', 'core', 'spider', 'scrapers')

class ScheduleMain:
    """
    动态调度爬虫脚本和配置的主控类。
    支持自动发现、参数校验、异常处理和统一调度。
    
    注意：配置已从 JSON 文件迁移到数据库，所有配置从数据库加载。
    """
    def __init__(self, scraper_name, stop_event=None, user_id=None):
        """
        初始化 ScheduleMain。
        Args:
            scraper_name: 爬虫脚本名（如 'stock'）。
            stop_event: 全局停止事件（用于优雅终止），可选。
            user_id: 用户ID（可选，用于获取用户特定配置）。
        """
        self.scraper_name = scraper_name
        self.scraper = None
        self.user_id = user_id
        self.scraper_mapping = self.discover_scrapers()
        self.stop_event = stop_event
        self.config_manager = get_config_manager()

    @staticmethod
    def discover_scrapers():
        """
        动态扫描 scrapers 目录，自动发现所有爬虫类。
        Returns:
            dict: {name: {'class': ScraperClass}}
        """
        mapping = {}
        if not os.path.exists(SCRAPERS_DIR):
            return mapping
        for fname in os.listdir(SCRAPERS_DIR):
            if fname.endswith('_scraper.py'):
                name = fname.replace('_scraper.py', '')
                class_name = ''.join([part.capitalize() for part in name.split('_')]) + 'Scraper'
                module_name = f'joestock.core.spider.scrapers.{name}_scraper'
                try:
                    module = importlib.import_module(module_name)
                    scraper_class = getattr(module, class_name)
                except Exception as e:
                    print(f"[WARN] Failed to import {class_name} from {module_name}: {e}")
                    continue
                mapping[name] = {'class': scraper_class}
        return mapping

    def run(self, params=None):
        """
        调度并运行指定爬虫。
        Args:
            params: 可选，传递给爬虫的参数字典（会覆盖数据库配置）。
        Returns:
            dict: 运行结果或错误信息。
        """
        if self.scraper_name not in self.scraper_mapping:
            return {
                'msg': f"Unknown scraper: {self.scraper_name}",
                'code': 500
            }
        scraper_info = self.scraper_mapping[self.scraper_name]
        scraper_class = scraper_info['class']
        try:
            # 从数据库加载配置
            config = self.config_manager.get_config(self.scraper_name, self.user_id)
            if not config:
                return {'msg': f'No config found for scraper: {self.scraper_name}', 'code': 400}
            
            # 如果提供了 params，则覆盖配置
            if params:
                config.update(params)
            
            # 创建爬虫实例（传递 script_name 和 user_id）
            # 检查爬虫类是否支持这些参数
            if hasattr(scraper_class, '__init__'):
                import inspect
                sig = inspect.signature(scraper_class.__init__)
                if 'script_name' in sig.parameters:
                    self.scraper = scraper_class(
                        script_name=self.scraper_name,
                        user_id=self.user_id,
                        params=params,
                        stop_event=self.stop_event
                    )
                else:
                    # 兼容旧版本，直接传递 params
                    self.scraper = scraper_class(params=config, stop_event=self.stop_event)
            else:
                self.scraper = scraper_class(params=config, stop_event=self.stop_event)

            result = self.scraper.start_scraper()
            return {'msg': 'success', 'code': 200, 'data': result}
        except Exception as e:
            return {'msg': f'Error running scraper: {e}', 'code': 500}

if __name__ == '__main__':
    # 测试自动发现和调度
    print("可用爬虫:")
    mapping = ScheduleMain.discover_scrapers_and_configs()
    for name, info in mapping.items():
        print(f"- {name}: class={info['class'].__name__}, config={info['config_path']}")
    # 测试调度
    if mapping:
        first_scraper = list(mapping.keys())[0]
        scheduler = ScheduleMain(first_scraper)
        result = scheduler.run()
        print("调度结果:", result)

