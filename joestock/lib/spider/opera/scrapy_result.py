from joestock.lib.utils.common import format_time_difference


# 爬取结果展示

class ScrapyResult:
    """
    爬取结果展示与统计类。
    支持记录爬虫名、文件数量、起止时间、耗时等。
    """
    def __init__(self, scrapy_name=None, start_time=None):
        """
        初始化 ScrapyResult 对象。
        Args:
            scrapy_name: 爬虫名。
            start_time: 爬虫开始时间（时间戳）。
        """
        # 爬虫名
        self.scrapy_name = scrapy_name
        # 文件数量
        self.count = 0
        # 记录爬虫开始时间（时间戳）
        self.start_time = start_time
        # 记录爬虫结束时间，初始为 None（时间戳）
        self.end_time = None
        # 记录爬虫运行时间，初始为 None（时间戳）
        self.consume_time = None
        self.consume_time_str = None

    def set_consume_time_str(self, end_time):
        """
        设置爬虫消耗时间字符串。
        Args:
            end_time: 结束时间（时间戳）。
        """
        self.end_time = end_time
        formatted_time = format_time_difference(self.start_time, end_time)
        self.consume_time_str = f"{formatted_time}"
        if self.start_time and end_time:
            self.consume_time = end_time - self.start_time

    def get_result_info(self):
        """
        获取爬虫结果信息。
        Returns:
            dict: 结果信息。
        """
        return {
            'scrapy_name': self.scrapy_name,
            'count': self.count,
            'consume_time_str': self.consume_time_str,
            'start_time': self.start_time,
            'end_time': self.end_time,
            'consume_time': self.consume_time,
        }


if __name__ == '__main__':
    import time
    result = ScrapyResult("test_spider", start_time=int(time.time()))
    time.sleep(1)
    result.count = 42
    result.set_consume_time_str(int(time.time()))
    print(result.get_result_info())

