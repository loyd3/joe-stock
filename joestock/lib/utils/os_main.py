import json
import os
import logging
from typing import List

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# ===================== 目录操作 =====================

def create_directory(directory_path: str) -> None:
    """
    创建目录，若已存在则忽略。
    :param directory_path: 目录路径
    """
    try:
        os.makedirs(directory_path, exist_ok=True)
        logging.info(f"Directory '{directory_path}' created or already exists.")
    except Exception as e:
        logging.error(f"Failed to create directory '{directory_path}': {e}")


def list_files(directory_path: str) -> List[str]:
    """
    列出指定目录下的文件。
    :param directory_path: 目录路径
    :return: 文件名列表
    """
    try:
        files = os.listdir(directory_path)
        logging.info(f"Files in '{directory_path}': {files}")
        return files
    except Exception as e:
        logging.error(f"Failed to list files in '{directory_path}': {e}")
        return []


def get_files_list(directory_path: str) -> List[str]:
    """
    列出指定目录下的文件（使用绝对路径）。
    :param directory_path: 目录路径
    :return: 文件名列表
    """
    try:
        files_list = os.listdir(get_abs_file_path(directory_path))
        return files_list
    except Exception as e:
        logging.error(f"Failed to get files list in '{directory_path}': {e}")
        return []

# ===================== 文件操作 =====================

def delete_file(file_path: str) -> None:
    """
    删除文件。
    :param file_path: 文件路径
    """
    try:
        os.remove(file_path)
        logging.info(f"File '{file_path}' deleted successfully.")
    except FileNotFoundError:
        logging.warning(f"File '{file_path}' not found.")
    except Exception as e:
        logging.error(f"Failed to delete file '{file_path}': {e}")


def does_file_exist(file_path: str) -> bool:
    """
    判断文件是否存在。
    :param file_path: 文件路径
    :return: 是否存在
    """
    return os.path.exists(file_path)


def does_directory_exist(directory_path: str) -> bool:
    """
    判断目录是否存在。
    :param directory_path: 目录路径
    :return: 是否存在
    """
    return os.path.exists(directory_path)

# ===================== 路径处理 =====================

def get_abs_file_path(file_path: str) -> str:
    """
    获取文件的绝对路径。
    :param file_path: 文件路径
    :return: 绝对路径
    """
    if os.path.isabs(file_path):
        return file_path
    # 获取项目根目录（joe-stock）
    script_path = os.path.abspath(__file__)
    # 从 joestock/lib/utils/os_main.py 向上找到项目根目录
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(script_path))))
    project_file_path = project_root
    paths = file_path.split('/')
    for path in paths:
        project_file_path = os.path.join(project_file_path, path)
    return project_file_path


def get_file_extension(file_path: str) -> str:
    """
    获取文件扩展名（不含点）。
    :param file_path: 文件路径
    :return: 扩展名
    """
    return os.path.splitext(file_path)[1][1:]


def get_base_name(url: str) -> str:
    """
    从路径或 URL 中提取文件名。
    :param url: 路径或 URL
    :return: 文件名
    """
    return os.path.basename(url)

