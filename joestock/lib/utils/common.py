import copy
import io
import re
import string
import random
import logging
from typing import Any, Dict, List, Optional, Union
from urllib.parse import urlencode

# pip install opencv-python
import cv2
import numpy as np
# pip install pillow
from PIL import ImageFont, ImageDraw, Image
from datetime import datetime, timedelta

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# ===================== 字符串与选择器处理 =====================

def replace_chars_by_dit(text: str, dictionary: Dict[str, str]) -> str:
    """
    用字典批量替换字符串中的字符。
    :param text: 原始字符串
    :param dictionary: 替换映射
    :return: 替换后的字符串
    """
    for key, value in dictionary.items():
        text = text.replace(key, value)
    return text


def identify_selector_type(selector: str) -> str:
    """
    判断选择器类型（id/css/xpath/tag/link/partial link/name/class/unknown）。
    :param selector: 选择器字符串
    :return: 类型字符串
    """
    if re.match(r'^#[\w-]+$', selector):
        return 'id'
    elif re.match(r'^[.\w-]+[\w-]*$', selector):
        return 'css'
    elif re.match(r'^(//.*|\(//.*|\*\[contains\(.*\)\]|\*\[@id=\'.*\'\])', selector):
        return 'xpath'
    elif re.match(r'^<[\w-]+>$', selector):
        return 'tag'
    elif re.match(r'^<a.*>.*</a>$', selector):
        return 'link'
    elif re.match(r'.*<a.*>.*</a>.*', selector):
        return 'partial link'
    elif re.match(r'^\[name=[\'\"].*[\'\"]\]$', selector):
        return 'name'
    elif re.match(r'^\[class=[\'\"].*[\'\"]\]$', selector):
        return 'class'
    else:
        return 'unknown'


def extract_value_from_selector(selector: str) -> Optional[str]:
    """
    从选择器字符串中提取主要内容。
    :param selector: 选择器字符串
    :return: 提取的内容或 None
    """
    match = re.match(r'^#([\w-]+)$', selector)
    if match:
        return match.group(1)
    match = re.match(r'^\.([\w-]+[\w-]*)$', selector)
    if match:
        return match.group(1)
    match = re.match(r'^(//.*|\(//.*|\*\[contains\((.*)\)\]|\*\[@id=\'(.*)\'\])', selector)
    if match:
        return match.group(1)
    match = re.match(r'^<([\w-]+)>$', selector)
    if match:
        return match.group(1)
    match = re.match(r'^<a.*>(.*)</a>$', selector)
    if match:
        return match.group(1)
    match = re.match(r'.*<a.*>(.*)</a>.*', selector)
    if match:
        return match.group(1)
    match = re.match(r'^\[name=[\"\'](.*)[\"\']\]$', selector)
    if match:
        return match.group(1)
    match = re.match(r'^\[class=[\"\'](.*)[\"\']\]$', selector)
    if match:
        return match.group(1)
    return None


def is_function(f: Any) -> bool:
    """判断对象是否可调用。"""
    return callable(f)


def is_string(o: Any) -> bool:
    """判断对象是否为字符串。"""
    return isinstance(o, str)


def ellipsize(s: str, max_length: int) -> str:
    """
    超长字符串截断并加省略号。
    :param s: 原始字符串
    :param max_length: 最大长度
    :return: 截断后的字符串
    """
    if len(s) <= max_length:
        return s
    max_length = max_length - 2
    truncated = s[:max_length]
    # 检查代理对
    if 0xd800 <= ord(truncated[max_length - 1]) <= 0xdbff and \
            0xdc00 <= ord(s[max_length]) <= 0xdfff:
        truncated = s[:max_length + 1]
    return truncated + '……'

# ===================== 文件名与路径处理 =====================

def safe_file_name(name: str, max_length: int = 255) -> str:
    """
    将无效文件名字符替换为下划线，并截断到最大长度。
    :param name: 原始文件名
    :param max_length: 最大长度
    :return: 安全文件名
    """
    INVALID_FILE_NAME_CHARS = set('"<>|\0\u0001\u0002\u0003\u0004\u0005\u0006\u0007\b\t\n\v\f\r\u000e\u000f'
                                  + '\u0010\u0011\u0012\u0013\u0014\u0015\u0016\u0017\u0018\u0019\u001a\u001b\u001c\u001d\u001e\u001f'
                                  + ':*?\\/')
    safe_name = ''
    for ch in name:
        if ch in INVALID_FILE_NAME_CHARS:
            safe_name += '_'
        else:
            safe_name += ch
    safe_name = safe_name[:max_length]
    return safe_name

# ===================== 图片处理 =====================

def add_text_to_image(file_path: str, text: str, left: int, top: int, textColor: tuple = (255, 0, 0), text_size: int = 20) -> Optional[bytes]:
    """
    给图片指定位置添加文字，返回图片字节流。
    :param file_path: 图片路径
    :param text: 添加的文字
    :param left: 左边距
    :param top: 上边距
    :param textColor: 文字颜色
    :param text_size: 字号
    :return: 图片字节流或 None
    """
    try:
        image = cv2.imread(file_path)
        if image is None:
            logging.error(f"无法读取图片: {file_path}")
            return None
        image = Image.fromarray(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
        draw = ImageDraw.Draw(image)
        font = ImageFont.truetype('simsun.ttc', text_size, encoding="utf-8")
        draw.text((left, top), text, textColor, font=font)
        painted_image = cv2.cvtColor(np.asarray(image), cv2.COLOR_RGB2BGR)
        return io.BytesIO(cv2.imencode('.png', painted_image)[1]).getvalue()
    except Exception as e:
        logging.error(f"add_text_to_image 失败: {e}")
        return None

# ===================== 时间与日期处理 =====================

def get_timestamp() -> int:
    """
    获取当前时间的时间戳（秒数）。
    :return: 当前时间的时间戳
    """
    return int(datetime.now().timestamp())


def format_time_difference(timestamp_start: int, timestamp_end: int) -> str:
    """
    计算两个时间戳之间的时间差，并格式化为人类可读的时间格式。
    :param timestamp_start: 起始时间戳
    :param timestamp_end: 结束时间戳
    :return: 格式化的时间差字符串
    """
    start_time = datetime.utcfromtimestamp(timestamp_start)
    end_time = datetime.utcfromtimestamp(timestamp_end)
    time_difference = end_time - start_time
    days = time_difference.days
    hours, remainder = divmod(time_difference.seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    formatted_parts = []
    if days > 0:
        formatted_parts.append("{:02}天".format(days))
    if hours > 0 or (days == 0 and hours == 0):
        formatted_parts.append("{:02}小时".format(hours))
    if minutes > 0 or (days == 0 and hours == 0 and minutes == 0):
        formatted_parts.append("{:02}分钟".format(minutes))
    formatted_parts.append("{:02}秒".format(seconds))
    formatted_time = " ".join(formatted_parts)
    return formatted_time

# ===================== 随机数据生成 =====================

def generate_realistic_username() -> str:
    """
    生成贴近真人的用户名。
    :return: 生成的用户名
    """
    surnames = ["Smith", "Johnson", "Williams", "Jones", "Brown", "Davis", "Miller"]
    first_names = ["Emma", "Liam", "Olivia", "Noah", "Ava", "Sophia", "Jackson"]
    surname = random.choice(surnames)
    first_name = random.choice(first_names)
    username = f"{first_name.lower()}{surname.lower()}{random.randint(100, 999)}"
    return username


def generate_random_password(length: int = 12) -> str:
    """
    生成随机密码。
    :param length: 密码长度，默认为 12
    :return: 生成的密码
    """
    characters = string.ascii_letters + string.digits + string.punctuation
    random_password = ''.join(random.choice(characters) for _ in range(length))
    return random_password


def generate_random_email() -> str:
    """
    生成随机邮箱。
    :return: 生成的邮箱
    """
    username = generate_random_username()
    domain = random.choice(["gmail.com", "yahoo.com", "hotmail.com", "example.com", "domain.com"])
    email = f"{username}@{domain}"
    return email


def generate_random_username(length: int = 8) -> str:
    """
    生成随机用户名。
    :param length: 用户名长度，默认为 8
    :return: 生成的用户名
    """
    characters = string.ascii_letters + string.digits
    username = ''.join(random.choice(characters) for _ in range(length))
    return username


def generate_random_last_name() -> str:
    """
    生成随机姓氏。
    :return: 生成的姓氏
    """
    last_names = ["Smith", "Johnson", "Williams", "Jones", "Brown", "Davis", "Miller", "Wilson", "Moore", "Taylor"]
    last_name = random.choice(last_names)
    return last_name


def generate_random_first_name() -> str:
    """
    生成随机名字。
    :return: 生成的名字
    """
    first_names = ["Emma", "Liam", "Olivia", "Noah", "Ava", "Sophia", "Jackson", "Isabella", "Lucas", "Mia"]
    first_name = random.choice(first_names)
    return first_name

# ===================== 其他工具函数 =====================

def obj_to_query_string(obj: Optional[Dict[str, Union[str, List[str]]]]) -> str:
    """
    字典转 URL 查询字符串。
    :param obj: 参数字典
    :return: 查询字符串
    """
    if not obj:
        return ''
    query_params = []
    for key, value in obj.items():
        if isinstance(value, list):
            for item in value:
                query_params.append((key, item))
        else:
            query_params.append((key, value))
    return urlencode(query_params)


def turn_content_list_to_str(result: Dict[str, Any]) -> Dict[str, Any]:
    """
    将结果字典中的列表值转换为字符串。
    如果列表中包含字典，将这些字典的所有值用逗号和空格连接成一个字符串。
    :param result: 包含列表和/或字典的结果字典。
    :return: 转换后的结果字典，原始结果字典的结构不变，新增加的字符串作为新键值对添加。
    """
    save_result = copy.deepcopy(result)
    for key, value in result.items():
        if isinstance(value, list):
            detail_content = ', '.join(
                str(val) for content in value if isinstance(content, dict) for val in content.values())
            save_result[key + '_values'] = detail_content
            logging.info(f"{key}_values: {detail_content}")
    return save_result

