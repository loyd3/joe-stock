import logging
from datetime import datetime, timedelta
from typing import Optional
import tushare as ts
import os
from joestock.core.spider.middleware.data_middle import DataMiddle
from joestock.core.spider.config_manager import get_config_manager
from joestock.lib.utils.os_main import create_directory, get_abs_file_path

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class StockScraper(DataMiddle):
    """
    Tushare 股票数据爬虫，支持获取5天, 一周, 一月, 一季, 半年, 一年的日K线数据。
    继承自 DataMiddle，支持本地保存。
    
    配置从数据库加载，不再支持 JSON 文件。
    """
    def __init__(self, script_name: str = 'stock', user_id: Optional[int] = None, 
                 params: Optional[dict] = None, stop_event=None):
        """
        初始化股票爬虫
        
        Args:
            script_name: 爬虫脚本名称，用于从数据库加载配置（必填）
            user_id: 用户ID（可选，用于获取用户特定配置）
            params: 参数字典，可以覆盖从数据库加载的配置
            stop_event: 停止事件
        """
        # 从数据库加载配置
        config_manager = get_config_manager()
        config = config_manager.get_config(script_name, user_id)
        
        if not config:
            raise ValueError(f"未找到爬虫配置: {script_name}，请先在数据库中创建配置")
        
        logging.info(f"从数据库加载配置: {script_name}")
        
        # 支持 params 覆盖
        if params:
            config.update(params)
        
        self.tushare_token = config.get('tushare_token')
        self.target_dir = config.get('target_dir', 'output')
        self.default_periods = config.get('default_periods', ['1mo'])
        
        if self.tushare_token:
            ts.set_token(self.tushare_token)
            self.pro = ts.pro_api()
        else:
            logging.warning("未配置 tushare_token，部分功能可能无法使用")
            self.pro = None
        
        self.stop_event = stop_event
        
        # 调用父类初始化
        super().__init__(params=config)

    def get_stock_data(self, ts_code: str, start_date: str, end_date: str):
        """
        获取股票历史数据。
        :param ts_code: 股票代码（如 '600519.SH', '000001.SZ', 'AAPL.O', 'TSLA.O'）
        :param start_date: 开始日期 'YYYYMMDD'
        :param end_date: 结束日期 'YYYYMMDD'
        :return: DataFrame
        """
        try:
            data = self.pro.daily(ts_code=ts_code, start_date=start_date, end_date=end_date)
            if data.empty:
                logging.warning(f"未获取到 {ts_code} 的数据。")
            return data
        except Exception as e:
            logging.error(f"获取股票数据失败: {e}")
            return None

    COLUMN_MAP = {
        'ts_code': '股票代码',
        'trade_date': '交易日期',
        'open': '开盘价',
        'high': '最高价',
        'low': '最低价',
        'close': '收盘价',
        'pre_close': '昨收价',
        'change': '涨跌额',
        'pct_chg': '涨跌幅(%)',
        'vol': '成交量(手)',
        'amount': '成交额(元)'
    }

    def save_to_local(self, data, name:str, ts_code: str,period: str):
        """
        保存数据到本地CSV。
        :param data: DataFrame
        :param name: 名称
        :param ts_code: 股票代码
        :param period: 周期
        :return: 文件路径
        """
        save_dir = get_abs_file_path(f"{self.target_dir}/{name}")
        create_directory(save_dir)
        file_path = os.path.join(save_dir, f"{ts_code}_{period}.csv")
        # 列重命名为中文
        # data = data.rename(columns=self.COLUMN_MAP)
        data.to_csv(file_path, encoding='utf-8', index=False)
        return file_path

    PERIOD_ALIAS_MAP = {
        '5d': 5, '5天': 5,
        '1w': 7, '一周': 7, '7天': 7, '7d': 7,
        '1mo': 30, '一月': 30, '30天': 30, '30d': 30,
        '1q': 90, '一季': 90, '一季度': 90, '90天': 90, '90d': 90,
        '6mo': 182, '半年': 182, '180天': 182, '182天': 182, '180d': 182, '182d': 182,
        '1y': 365, '一年': 365, '365天': 365, '365d': 365,
    }

    def scrape_by_period(self, name: str, ts_code: str, period: str):
        """
        按周期抓取数据，period 支持中英文常用表达，如 '5天', '一周', '1mo', '半年', '1y', '一年' 等

        :param name: 名称
        :param ts_code: 股票代码
        :param period: 周期字符串
        :return: 结果字典
        """
        if self.stop_event and self.stop_event.is_set():
            logging.info('检测到终止信号，优雅退出 StockScraper...')
            return {"msg": "终止信号，已退出", "file": None}
        days = self.PERIOD_ALIAS_MAP.get(period)
        if not days:
            raise ValueError(f"不支持的周期: {period}")
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        start_str = start_date.strftime('%Y%m%d')
        end_str = end_date.strftime('%Y%m%d')
        data = self.get_stock_data(ts_code, start_str, end_str)
        if data is None or data.empty:
            return {"msg": "未获取到数据", "file": None}
        file_path = self.save_to_local(data, name, ts_code, period)
        self.resulter.count += 1
        return {"msg": "success", "file": file_path}

    def scrape_data(self, search_condition):
        """
        通用数据爬取入口，支持 search_condition 字典参数。
        search_condition 应包含 code, period 字段。
        period 支持逗号分隔的字符串，自动遍历抓取。
        """
        name = search_condition.get('name')
        code = search_condition.get('code')
        period_str = search_condition.get('period', '1mo')
        # 支持逗号分隔
        if isinstance(period_str, str):
            periods = [p.strip() for p in period_str.split(',') if p.strip()]
        else:
            periods = [period_str]
        ts_code = code

        results = []
        for period in periods:
            if self.stop_event and self.stop_event.is_set():
                logging.info('检测到终止信号，优雅退出 StockScraper...')
                results.append({"period": period, "result": {"msg": "终止信号，已退出", "file": None}})
                break
            result = self.scrape_by_period(name, ts_code, period)
            logging.info(f"scrape_data: {code} {period} => {result}")
            results.append({"period": period, "result": result})
        return results

    @staticmethod
    def build_ts_code(market: str, code: str) -> str:
        """
        根据市场和股票代码拼接 Tushare ts_code
        :param market: 'SH'（上证）、'SZ'（深证）、'BJ'（北交所）、'HK'（港股）、'US'（美股）
        :param code: 股票代码，如 '600519'
        :return: ts_code，如 '600519.SH'
        """
        market = market.upper()
        code = code.zfill(6) if market in ['SH', 'SZ', 'BJ'] else code
        if market in ['SH', 'SZ', 'BJ']:
            return f"{code}.{market}"
        elif market == 'HK':
            return f"{code.zfill(5)}.HK"
        elif market == 'US':
            return f"{code}.O"
        else:
            raise ValueError(f"不支持的市场类型: {market}")

    @staticmethod
    def get_supported_markets():
        """
        返回支持的市场类型列表
        """
        return [
            {"code": "SH", "name": "上证A股"},
            {"code": "SZ", "name": "深证A股"},
            {"code": "BJ", "name": "北交所"},
            {"code": "HK", "name": "港股"},
            {"code": "US", "name": "美股"}
        ]

    def get_stock_company_info(self, ts_code: str = None, name: str = None):
        """
        获取上市公司基本信息。
        :param ts_code: 股票代码（可选）
        :param name: 公司名称（可选）
        :return: DataFrame 或 dict
        """
        try:
            params = {}
            if ts_code:
                params['ts_code'] = ts_code
            if name:
                params['name'] = name
            df = self.pro.stock_company(**params)
            if df is not None and not df.empty:
                return df
            else:
                return None
        except Exception as e:
            logging.error(f"获取上市公司基本信息失败: {e}")
            return None

    def get_stock_basic_info(self, exchange: str = '', list_status: str = 'L', fields: str = None):
        """
        获取股票基础信息（免费接口）。
        :param exchange: 交易所代码（'SSE'上交所, 'SZSE'深交所, 'BSE'北交所, 为空则全部）
        :param list_status: 上市状态（'L'上市, 'D'退市, 'P'暂停上市, 为空则全部）
        :param fields: 返回字段（逗号分隔字符串，默认为全部字段）
        :return: DataFrame
        """
        try:
            df = self.pro.stock_basic(exchange=exchange, list_status=list_status, fields=fields)
            if df is not None and not df.empty:
                return df
            else:
                return None
        except Exception as e:
            logging.error(f'获取股票基础信息失败: {e}')
            return None

    def get_company_basic_info(self, name=None, symbol=None, ts_code=None):
        """
        获取特定公司的基础信息（通过名称、symbol或ts_code筛选）。
        :param name: 公司名称
        :param symbol: 股票代码
        :param ts_code: Tushare股票代码
        :return: DataFrame
        """
        try:
            df = self.pro.stock_basic(fields='ts_code,symbol,name,area,industry,list_date')
            if name:
                return df[df['name'] == name]
            if symbol:
                return df[df['symbol'] == symbol]
            if ts_code:
                return df[df['ts_code'] == ts_code]
            return None
        except Exception as e:
            logging.error(f'获取公司基础信息失败: {e}')
            return None

if __name__ == '__main__':
    # 从数据库加载配置
    scraper = StockScraper(script_name='stock')

    print('\n查询ts_code为600519.SH的公司信息：')
    if scraper.pro:
        print(scraper.get_company_basic_info(ts_code='600519.SH'))
    else:
        print("Tushare 未初始化，请配置 tushare_token")

