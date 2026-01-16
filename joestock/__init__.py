"""
joestock 股票系统包初始化
在导入时自动修复 PyCharm 调试器在 Python 3.11+ 中的兼容性问题
"""

# 修复 PyCharm 调试器在 Python 3.11+ 中的兼容性问题
# 必须在任何其他导入之前执行
import sys
import os

# 无论是否在调试模式下，都尝试修复（因为调试器可能在导入时就开始工作）
try:
    import _thread
    import threading
    
    # 如果 _thread 模块没有 start_new_thread 方法（Python 3.11+）
    if not hasattr(_thread, 'start_new_thread'):
        def _compat_start_new_thread(func, args, kwargs=None):
            """兼容性包装函数，使用 threading.Thread 替代已移除的 start_new_thread"""
            thread = threading.Thread(
                target=func, 
                args=args or (), 
                kwargs=kwargs or {}, 
                daemon=True
            )
            thread.start()
            return thread.ident
        
        # 为 _thread 模块添加 start_new_thread 方法
        _thread.start_new_thread = _compat_start_new_thread
        
        # 如果存在 thread 模块（Python 2 兼容），也为其添加
        try:
            import thread
            if not hasattr(thread, 'start_new_thread'):
                thread.start_new_thread = _compat_start_new_thread
        except ImportError:
            pass  # Python 3 中没有 thread 模块，这是正常的
except (ImportError, AttributeError):
    pass


