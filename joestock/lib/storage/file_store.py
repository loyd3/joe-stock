import csv
import os
import logging
from typing import Union, Dict, List, Any, BinaryIO, Optional
import pandas as pd
import json
from joestock.lib.settings.enums import CSV_TYPE, JSON_TYPE, TXT_TYPE

logger = logging.getLogger(__name__)


# 文件保存不继承StorageBase
# 文件保存包含三种文件类型：txt,csv,json

class FileStore:
    """File storage implementation for handling different file types.
    
    This class provides methods for reading and writing various file types:
    - CSV files
    - JSON files
    - Text files
    - Binary files
    - Stream data
    """

    def __init__(self, file_path: str, read_file_mode: str = 'r', write_file_mode: str = None):
        """Initialize FileStore instance.

        Args:
            file_path (str): Path to the file
            read_file_mode (str): File open mode for reading, defaults to 'r'
            write_file_mode (str): File open mode for writing, defaults to None (auto by file type)

        Raises:
            ValueError: If file_path is invalid
        """
        if not file_path:
            raise ValueError("File path cannot be empty")

        self.file_path = file_path
        self.read_file_mode = read_file_mode
        self.file_type = os.path.splitext(file_path)[1][1:].lower()
        # 自动设置写入模式
        if write_file_mode is not None:
            self.write_file_mode = write_file_mode
        elif self.file_type in ("txt", "log", "json"):
            self.write_file_mode = "w"
        else:
            self.write_file_mode = "wb"

    def read(self) -> Union[List, Dict, str]:
        """Read file content.

        Returns:
            Union[List, Dict, str]: File content based on file type:
                - CSV: List[dict]（每行为对象，key为表头）
                - JSON: Dict or List
                - TXT: String

        Raises:
            FileNotFoundError: If file doesn't exist
            ValueError: If file type is not supported
            IOError: If reading fails
        """
        try:
            if not os.path.exists(self.file_path):
                raise FileNotFoundError(f"File not found: {self.file_path}")

            if self.file_type == CSV_TYPE:
                df = pd.read_csv(self.file_path)
                result = df.to_dict(orient="records")  # List[dict]
                logger.info(f"Successfully read CSV file: {self.file_path}")
                return result

            elif self.file_type == JSON_TYPE:
                with open(self.file_path, encoding='utf-8') as file:
                    result = json.load(file)
                logger.info(f"Successfully read JSON file: {self.file_path}")
                return result

            elif self.file_type == TXT_TYPE:
                with open(self.file_path, mode=self.read_file_mode, encoding='utf-8') as file:
                    result = file.read()
                logger.info(f"Successfully read text file: {self.file_path}")
                return result

            else:
                raise ValueError(f"Unsupported file type: {self.file_type}")

        except Exception as e:
            logger.error(f"Error reading file {self.file_path}: {str(e)}")
            raise

    def write(self, file_data: Union[Dict, List, str, bytes, BinaryIO]) -> None:
        """Write data to file.

        Args:
            file_data: Data to write, can be:
                - Dict or List for CSV/JSON
                - String for text files
                - Bytes for binary files
                - BinaryIO for stream data

        Raises:
            ValueError: If data type is not supported
            IOError: If writing fails
        """
        try:
            # 针对log和txt类型，强制转为字符串
            if self.file_type in ("log", TXT_TYPE):
                if not isinstance(file_data, str):
                    file_data = str(file_data)
                self.write_txt(file_data)
            elif self.file_type == CSV_TYPE:
                self.write_csv(file_data)
            elif self.file_type == JSON_TYPE:
                self.write_json(file_data)
            elif isinstance(file_data, bytes):
                self.write_bytes(file_data)
            elif isinstance(file_data, str):
                self.write_str(file_data)
            elif hasattr(file_data, '__iter__') and not isinstance(file_data, (str, bytes, dict, list)):
                self.write_stream(file_data)
            else:
                raise ValueError(f"Unsupported data type for file type {self.file_type}")

            logger.info(f"Successfully wrote data to file: {self.file_path}")

        except Exception as e:
            logger.error(f"Error writing to file {self.file_path}: {str(e)}")
            raise

    def write_csv(self, file_data: Union[Dict, List]) -> None:
        """Write data to CSV file.

        Args:
            file_data: Data to write, must be Dict or List

        Raises:
            ValueError: If data type is invalid
            IOError: If writing fails
        """
        try:
            if isinstance(file_data, dict):
                df = pd.DataFrame.from_records([file_data])
            elif isinstance(file_data, list):
                df = pd.DataFrame(file_data)
            else:
                raise ValueError("CSV file data must be a dict or list")

            df.to_csv(self.file_path, index=False, mode=self.write_file_mode)
            logger.info(f"Successfully wrote CSV data to: {self.file_path}")

        except Exception as e:
            logger.error(f"Error writing CSV file {self.file_path}: {str(e)}")
            raise

    def write_json(self, file_data: Union[Dict, List]) -> None:
        """Write data to JSON file.

        Args:
            file_data: Data to write, must be Dict or List

        Raises:
            ValueError: If data type is invalid
            IOError: If writing fails
        """
        try:
            if not isinstance(file_data, (dict, list)):
                raise ValueError("JSON file data must be a dict or list")

            dir_name = os.path.dirname(self.file_path)
            if dir_name:
                os.makedirs(dir_name, exist_ok=True)

            with open(self.file_path, self.write_file_mode, encoding='utf-8') as file:
                json.dump(file_data, file, indent=2, ensure_ascii=False)
            logger.info(f"Successfully wrote JSON data to: {self.file_path}")

        except Exception as e:
            logger.error(f"Error writing JSON file {self.file_path}: {str(e)}")
            raise

    def write_txt(self, file_data: Union[Dict, str]) -> None:
        """Write data to text file.

        Args:
            file_data: Data to write, can be Dict or str

        Raises:
            ValueError: If data type is invalid
            IOError: If writing fails
        """
        try:
            # 判断写入模式是否为二进制
            if 'b' in self.write_file_mode:
                file = open(self.file_path, self.write_file_mode)
            else:
                file = open(self.file_path, self.write_file_mode, encoding='utf-8')
            with file:
                if isinstance(file_data, dict):
                    for key, value in file_data.items():
                        file.write(f"{key}:{value}\n")
                elif isinstance(file_data, str):
                    file.write(file_data + '\n')
                else:
                    raise ValueError("Text file data must be a dict or str")

            logger.info(f"Successfully wrote text data to: {self.file_path}")

        except Exception as e:
            logger.error(f"Error writing text file {self.file_path}: {str(e)}")
            raise

    def write_bytes(self, file_data: bytes) -> None:
        """Write binary data to file.

        Args:
            file_data: Binary data to write

        Raises:
            ValueError: If data type is invalid
            IOError: If writing fails
        """
        try:
            if not isinstance(file_data, bytes):
                raise ValueError("Data must be bytes")

            with open(self.file_path, self.write_file_mode) as file:
                file.write(file_data)
            logger.info(f"Successfully wrote binary data to: {self.file_path}")

        except Exception as e:
            logger.error(f"Error writing binary file {self.file_path}: {str(e)}")
            raise

    def write_str(self, file_data: str) -> None:
        """Write string data to file.

        Args:
            file_data: String data to write

        Raises:
            ValueError: If data type is invalid
            IOError: If writing fails
        """
        try:
            if not isinstance(file_data, str):
                raise ValueError("Data must be string")

            with open(self.file_path, self.write_file_mode, encoding='utf-8') as file:
                file.write(file_data)
            logger.info(f"Successfully wrote string data to: {self.file_path}")

        except Exception as e:
            logger.error(f"Error writing string to file {self.file_path}: {str(e)}")
            raise

    def write_stream(self, file_data: BinaryIO) -> None:
        """Write stream data to file.

        Args:
            file_data: Stream data to write

        Raises:
            ValueError: If data type is invalid
            IOError: If writing fails
        """
        try:
            if not hasattr(file_data, '__iter__'):
                raise ValueError("Stream data must be iterable")

            with open(self.file_path, self.write_file_mode) as file:
                for chunk in file_data.iter_content(chunk_size=1024):
                    if chunk:
                        file.write(chunk)
            logger.info(f"Successfully wrote stream data to: {self.file_path}")

        except Exception as e:
            logger.error(f"Error writing stream to file {self.file_path}: {str(e)}")
            raise

