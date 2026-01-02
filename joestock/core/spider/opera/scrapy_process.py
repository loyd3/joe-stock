import multiprocessing

# 定义进程状态常量
PROCESS_STOP = 0  # 表示过程或任务已停止。
PROCESS_BEGIN = 1  # 表示过程或任务已开始。
PROCESS_ING = 2  # 表示过程或任务正在进行中。
PROCESS_SUSPEND = 3  # 表示过程或任务已暂停。

class ScrapyProcess:
    """
    爬虫多进程/多线程状态管理类。
    支持进程状态切换、计数器管理等。
    """
    def __init__(self):
        """
        初始化 ScrapyProcess。
        """
        self.process_status = PROCESS_BEGIN
        self.counter = multiprocessing.Value('i', 0)
        self.processes = []

    def start_process(self):
        """
        启动进程，将状态设为进行中。
        """
        self.process_status = PROCESS_ING

    def is_processing(self):
        """
        检查进程是否正在进行中。
        Returns:
            bool: True 表示进行中，False 表示未进行。
        """
        return self.process_status == PROCESS_ING

    def stop_process(self):
        """
        停止进程，将状态设为停止，重置计数器和进程列表。
        """
        self.process_status = PROCESS_STOP
        self.processes = []
        self.counter = multiprocessing.Value('i', 0)

    def suspend_process(self):
        """
        暂停进程，将状态设为暂停。
        """
        self.process_status = PROCESS_SUSPEND

    def resume_process(self):
        """
        恢复进程，将状态设为进行中。
        """
        if self.process_status == PROCESS_SUSPEND:
            self.process_status = PROCESS_ING

    def get_status(self):
        """
        获取当前进程状态。
        Returns:
            int: 当前进程状态常量。
        """
        return self.process_status

    def increment_counter(self, value=1):
        """
        增加计数器。
        Args:
            value: 增加的数值，默认为 1。
        """
        with self.counter.get_lock():
            self.counter.value += value

    def get_counter(self):
        """
        获取当前计数器值。
        Returns:
            int: 当前计数器值。
        """
        return self.counter.value

if __name__ == '__main__':
    # 简单测试
    proc = ScrapyProcess()
    print(f"初始状态: {proc.get_status()} (应为1)")
    print(f"初始计数: {proc.get_counter()} (应为0)")
    proc.start_process()
    print(f"启动后状态: {proc.get_status()} (应为2)")
    proc.increment_counter(5)
    print(f"计数+5: {proc.get_counter()} (应为5)")
    proc.suspend_process()
    print(f"暂停后状态: {proc.get_status()} (应为3)")
    proc.resume_process()
    print(f"恢复后状态: {proc.get_status()} (应为2)")
    proc.stop_process()
    print(f"停止后状态: {proc.get_status()} (应为0)")
    print(f"停止后计数: {proc.get_counter()} (应为0)")

