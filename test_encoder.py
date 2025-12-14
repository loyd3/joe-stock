import json
from datetime import date, datetime
from decimal import Decimal

# 从profile_handler.py中复制MyEncoder类
class MyEncoder(json.JSONEncoder):
    """自定义 JSON 编码器，处理日期和 Decimal 类型"""
    def default(self, obj):
        if isinstance(obj, (date, datetime)):
            return obj.strftime("%Y-%m-%d %H:%M:%S" if isinstance(obj, datetime) else "%Y-%m-%d")
        elif isinstance(obj, Decimal):
            return float(obj)
        else:
            return json.JSONEncoder.default(self, obj)

# 测试数据
test_data = {
    "date_obj": date.today(),
    "datetime_obj": datetime.now(),
    "decimal_obj": Decimal("123.45"),
    "normal_str": "test"
}

# 测试编码
try:
    result = json.dumps(test_data, cls=MyEncoder)
    print("Encoding successful!")
    print(f"Result: {result}")
    print("\nAll isinstance checks passed!")
except Exception as e:
    print(f"Encoding failed: {e}")
