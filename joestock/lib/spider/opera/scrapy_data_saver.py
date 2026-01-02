import logging

from joestock.lib.http.http_client import request_main as req
from joestock.lib.storage.file_store import FileStore
from joestock.lib.settings.enums import CSV_TYPE, JSON_TYPE, TXT_TYPE
from joestock.lib.utils.common import turn_content_list_to_str
from joestock.lib.utils.os_main import get_abs_file_path, get_file_extension

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')


class ScrapyDataSaver:
    """
    数据保存中间件，支持多种数据库和本地文件格式。
    注意：数据库相关功能（mongodb, mysql, elasticsearch）需要额外配置，这里仅提供文件保存功能。
    """
    def __init__(self):
        """初始化数据保存器"""
        self.saver_engine = None

    def init_saver_engine(self, database_config_name, params):
        """
        根据指定的数据库配置名称初始化相应的保存引擎。
        Args:
            database_config_name: 数据库配置名称（mongodb, mysql, elasticsearch）。
            params: 初始化数据库所需的参数。
        
        注意：需要先安装并配置相应的数据库存储模块
        """
        # 数据库存储功能需要额外实现，这里仅提供接口
        # 如果需要数据库功能，请参考 joe-spider-scrapy 中的实现
        logging.warning(f"数据库存储功能需要额外配置: {database_config_name}")
        raise NotImplementedError(f"数据库存储功能需要额外实现: {database_config_name}")

    # 保存到csv
    def save_data_to_csv(self, results, source_file_path):
        """
        保存数据到 CSV 文件。
        Args:
            results: dict 或 list。
            source_file_path: 目标文件路径。
        """
        result_file = FileStore(source_file_path, 'r', 'w')
        save_results = [turn_content_list_to_str(r) for r in (results if isinstance(results, list) else [results])]
        try:
            result_file.write(save_results)
            logging.info(f'保存成功，文件路径：{source_file_path}')
        except Exception as e:
            logging.error(f'保存到CSV失败：{e}')

    # 保存到json
    def save_data_to_json(self, results, source_file_path):
        """
        保存数据到 JSON 文件。
        Args:
            results: dict 或 list。
            source_file_path: 目标文件路径。
        """
        result_file = FileStore(source_file_path, 'r', 'w')
        save_results = {'results': [turn_content_list_to_str(r) for r in (results if isinstance(results, list) else [results])]}
        try:
            result_file.write(save_results)
            logging.info(f'保存成功，文件路径：{source_file_path}')
        except Exception as e:
            logging.error(f'保存到JSON失败：{e}')

    # 保存到txt
    def save_data_to_txt(self, results, source_file_path):
        """
        保存数据到 TXT 文件。
        Args:
            results: dict、list 或 str。
            source_file_path: 目标文件路径。
        """
        result_file = FileStore(source_file_path, 'r', 'a')
        try:
            if isinstance(results, dict):
                results = [results]
            if isinstance(results, list):
                for result in results:
                    save_result = turn_content_list_to_str(result)
                    result_file.write(save_result)
            elif isinstance(results, str):
                result_file.write_file_mode = 'w'
                result_file.write(results)
            logging.info(f'保存成功，文件路径：{source_file_path}')
        except Exception as e:
            logging.error(f'保存到文本文件失败：{e}')

    # 根据扩展名保存文件
    def save_data_to_file(self, results, source_file_path):
        """
        根据文件扩展名保存数据到相应的文件格式中。
        Args:
            results: dict、list 或 str。
            source_file_path: 目标文件路径。
        """
        try:
            absolute_path = get_abs_file_path(source_file_path)
            extension = get_file_extension(source_file_path)
            if extension == TXT_TYPE:
                self.save_data_to_txt(results, absolute_path)
            elif extension == CSV_TYPE:
                self.save_data_to_csv(results, absolute_path)
            elif extension == JSON_TYPE:
                self.save_data_to_json(results, absolute_path)
            else:
                raise ValueError(f"Unsupported file extension: {extension}")
        except Exception as e:
            logging.error(f"Error saving data to file: {e}")

    # 下载流媒体
    def save_to_media(self, url, file_path, headers=None):
        """
        下载流媒体内容并保存到文件。
        Args:
            url: 流媒体 URL。
            file_path: 保存路径。
            headers: 可选，HTTP 头。
        """
        try:
            response = req.request("get", url, stream=True, verify=True, headers=headers)
            if response.status_code == 200:
                file = FileStore(file_path)
                file.write(response)
                logging.info(f"下载成功：{url}")
            else:
                logging.error(f"下载失败：{url}, 响应状态码：{response.status_code}")
        except Exception as e:
            logging.error(f"下载失败：{url}, 错误信息：{e}")

    def save_file_to_server(self, url, file_name, directory=None, headers=None):
        """
        下载文件并上传到服务器。
        Args:
            url: 文件 URL。
            file_name: 服务器文件名。
            directory: 可选，服务器目录。
            headers: 可选，HTTP 头。
        
        注意：需要先配置 saver_engine
        """
        try:
            if not self.saver_engine:
                raise ValueError("需要先配置 saver_engine")
            response = req.request("get", url, stream=True, verify=True, headers=headers)
            if response.status_code == 200:
                self.saver_engine.upload_byte_stream(file_name, response.content, directory)
                logging.info(f"文件下载并上传成功：{url}")
            else:
                logging.error(f"下载失败：{url}, 响应状态码：{response.status_code}")
        except Exception as e:
            logging.error(f"下载或上传失败：{url}, 错误信息：{e}")

    def check_file_exists(self, file_path):
        """
        检查指定路径的文件是否存在。
        Args:
            file_path: 文件路径。
        Returns:
            bool 或 None。
        """
        try:
            if not self.saver_engine:
                # 如果没有配置 saver_engine，使用本地文件系统检查
                import os
                return os.path.exists(file_path)
            return self.saver_engine.check_file_exists(file_path)
        except Exception as e:
            logging.error(f"检查文件存在性时发生错误：{e}")
            return None


if __name__ == '__main__':
    # 测试本地文件保存
    saver = ScrapyDataSaver()
    test_dict = {"name": "test", "value": 123}
    test_list = [
        {"name": "test1", "value": 1},
        {"name": "test2", "value": 2}
    ]
    saver.save_data_to_json(test_dict, "test_save.json")
    saver.save_data_to_json(test_list, "test_save_list.json")
    saver.save_data_to_csv(test_list, "test_save.csv")
    saver.save_data_to_txt(test_list, "test_save.txt")
    saver.save_data_to_file(test_dict, "test_save_auto.json")
    saver.save_data_to_file(test_list, "test_save_auto.csv")
    saver.save_data_to_file(test_list, "test_save_auto.txt")
    logging.info("ScrapyDataSaver 测试完成")

