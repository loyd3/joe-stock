import re
from typing import Any, Dict

# ===================== 文本处理 =====================

def format_txt(text: str) -> str:
    """
    去除文本中的所有空格和换行符。
    :param text: 原始文本
    :return: 格式化后的文本
    """
    formatted_text = text.replace("\n", "").replace(" ", "")
    return formatted_text


def format_txt_eng(text: str) -> str:
    """
    去除英文文本中的所有换行符和反斜杠。
    :param text: 原始文本
    :return: 格式化后的文本
    """
    formatted_text = text.replace("\n", "").replace("\\", "")
    return formatted_text

# ===================== URL模板处理 =====================

def replace_parameters(match: re.Match, parameters: Dict[str, Any]) -> str:
    """
    用于 re.sub 的回调，替换模板参数。
    :param match: 正则匹配对象
    :param parameters: 参数字典
    :return: 替换后的字符串
    """
    parameter_name = match.group(1)
    return str(parameters.get(parameter_name, ""))


def format_url_by_template(template: str, parameters: Dict[str, Any]) -> str:
    """
    根据模板和参数字典生成实际 URL。
    :param template: URL 模板，如 "{{host}}?s={{search_key}}"
    :param parameters: 参数字典
    :return: 格式化后的 URL
    """
    url = re.sub(r"{{(.*?)}}", lambda x: replace_parameters(x, parameters), template)
    return url

# ===================== 命名风格转换 =====================

def camel_to_snake(name: str) -> str:
    """
    驼峰命名转蛇形命名。
    :param name: 驼峰命名字符串
    :return: 蛇形命名字符串
    """
    s1 = re.sub('(.)([A-Z][a-z]+)', r'\1_\2', name)
    return re.sub('([a-z0-9])([A-Z])', r'\1_\2', s1).lower()


def convert_dict_keys(dictionary: Dict[str, Any]) -> Dict[str, Any]:
    """
    递归将字典的所有键从驼峰命名转为蛇形命名。
    :param dictionary: 原始字典
    :return: 键已转换的新字典
    """
    new_dict = {}
    for key, value in dictionary.items():
        new_key = camel_to_snake(key)
        if isinstance(value, dict):
            new_dict[new_key] = convert_dict_keys(value)
        else:
            new_dict[new_key] = value
    return new_dict

