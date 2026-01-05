import datetime
import logging
import time
import warnings
from typing import Optional, Dict, Any, Union, Tuple

import httpx
import requests
from requests.exceptions import ReadTimeout, ConnectTimeout, Timeout, HTTPError, ConnectionError as RequestsConnectionError
from retrying import retry
import urllib3

# 禁用 urllib3 的 SSL 警告（某些网站证书可能有问题，但功能正常）
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

from joestock.lib.storage.file_store import FileStore
from joestock.lib.utils.os_main import get_abs_file_path

logging.basicConfig(filename=get_abs_file_path('logs/request.log'),  # Specify the file to save logs
                    level=logging.DEBUG,
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class RequestMain:
    """A class to handle HTTP requests with support for both requests and httpx libraries.
    
    This class provides methods for making HTTP requests with automatic retry mechanism,
    proxy support, and comprehensive error handling.
    """

    def __init__(self, verify_ssl: bool = True):
        """Initialize RequestMain with default settings.
        
        Args:
            verify_ssl: Whether to verify SSL certificates by default. Default is True.
                        Set to False only if you understand the security implications.
        """
        self.session = requests.Session()
        self.httpx_client = httpx.Client()
        self.verify_ssl = verify_ssl

    def _format_proxy(self, proxy: Optional[str]) -> Optional[Dict[str, str]]:
        """Format proxy string into dictionary format.

        Args:
            proxy (Optional[str]): Proxy string in format 'host:port'.

        Returns:
            Optional[Dict[str, str]]: Formatted proxy dictionary or None.
        """
        if not proxy:
            return None
        return {
            'http://': f'http://{proxy}',
            'https://': f'https://{proxy}',
        }

    def _record_failure_info(self, method: str, url: str, params: Optional[Dict], 
                           proxies: Optional[Dict], error_message: str, 
                           skip_logging: bool = False) -> None:
        """Record request failure information to log file.

        Args:
            method (str): HTTP method used.
            url (str): Request URL.
            params (Optional[Dict]): Request parameters.
            proxies (Optional[Dict]): Proxy settings used.
            error_message (str): Error message.
            skip_logging (bool): If True, skip logging to file (for expected errors like 403).
        """
        if skip_logging:
            # 对于预期的错误（如403），只记录到日志，不写入文件
            logger.debug(f"Request skipped (expected error): {method} {url} - {error_message}")
            return
            
        fail_info = {
            'method': method,
            'url': url,
            'params': params,
            'proxies': proxies,
            'error': f"请求失败：{error_message}",
            'time': datetime.datetime.now(),
            'divide': f'{"=" * 50}\n',
        }
        fail_file = FileStore(get_abs_file_path('logs/failures.log'), 'a')
        fail_file.write(fail_info)
    
    def _is_retryable_error(self, error: Exception) -> bool:
        """判断错误是否可重试
        
        Args:
            error: 异常对象
            
        Returns:
            bool: True表示可重试，False表示不可重试
        """
        # 客户端错误（4xx）通常不应该重试
        if isinstance(error, HTTPError):
            if hasattr(error.response, 'status_code'):
                status_code = error.response.status_code
                # 400-499 客户端错误，通常不应该重试
                if 400 <= status_code < 500:
                    # 408 Request Timeout 可以重试
                    if status_code == 408:
                        return True
                    return False
                # 500-599 服务器错误，可以重试
                if 500 <= status_code < 600:
                    return True
        
        # 网络超时错误可以重试
        if isinstance(error, (ReadTimeout, ConnectTimeout, Timeout)):
            return True
        
        # 连接错误可以重试
        if isinstance(error, RequestsConnectionError):
            return True
        
        # 其他未知错误，默认不重试
        return False

    def requests_request(self, method: str, url: str, params: Optional[Dict] = None,
                        data: Optional[Union[Dict, bytes]] = None, json: Optional[Dict] = None,
                        headers: Optional[Dict] = None, files: Optional[Dict] = None,
                        verify: Optional[bool] = None, cert: Optional[Union[str, Tuple[str, str]]] = None,
                        timeout: Optional[Union[int, Tuple[int, int]]] = None,
                        proxy: Optional[str] = None, **kwargs) -> Optional[requests.Response]:
        """Make HTTP request using requests library.

        Args:
            method (str): HTTP method (GET, POST, etc.).
            url (str): Request URL.
            params (Optional[Dict]): URL parameters.
            data (Optional[Union[Dict, bytes]): Request body data.
            json (Optional[Dict]): JSON data to send.
            headers (Optional[Dict]): Request headers.
            files (Optional[Dict]): Files to upload.
            verify (bool): Whether to verify SSL certificates.
            cert (Optional[Union[str, Tuple[str, str]]): SSL certificate.
            timeout (Optional[Union[int, Tuple[int, int]]): Request timeout. 
                     Default is (10, 30) for (connect, read) timeout.
            proxy (Optional[str]): Proxy server address.
            **kwargs: Additional arguments for requests.

        Returns:
            Optional[requests.Response]: Response object or None if request fails.

        Raises:
            Exception: If request fails after all retries (only for retryable errors).
        """
        proxies = self._format_proxy(proxy)
        # 如果 verify 未指定，使用默认值
        if verify is None:
            verify = self.verify_ssl
        
        # 设置默认超时时间：连接超时10秒，读取超时30秒（对于某些慢速网站）
        if timeout is None:
            timeout = (10, 30)
        elif isinstance(timeout, (int, float)):
            # 如果只提供了一个数字，同时用于连接和读取超时
            timeout = (timeout, timeout * 3)
        
        max_retries = 3
        last_error = None
        
        for attempt in range(max_retries):
            try:
                response = self.session.request(
                    method=method,
                    url=url,
                    params=params,
                    data=data,
                    json=json,
                    headers=headers,
                    files=files,
                    verify=verify,
                    cert=cert,
                    timeout=timeout,
                    proxies=proxies,
                    **kwargs
                )
                response.raise_for_status()
                return response
            except HTTPError as e:
                # HTTP错误（如403, 404等）
                last_error = e
                status_code = e.response.status_code if hasattr(e, 'response') and e.response else None
                
                # 客户端错误（4xx），不重试，直接返回None或抛出
                if status_code and 400 <= status_code < 500:
                    # 403 Forbidden 是预期的错误，不记录到失败日志
                    skip_logging = status_code == 403
                    log_level = logger.debug if skip_logging else logger.warning
                    log_level(f"HTTP %d error for %s %s: %s", status_code, method, url, str(e))
                    self._record_failure_info(method, url, params, proxies, str(e), skip_logging=skip_logging)
                    # 对于403等客户端错误，返回None而不是抛出异常
                    return None
                
                # 服务器错误（5xx），可以重试
                if status_code and 500 <= status_code < 600:
                    logger.warning(f"HTTP {status_code} error for {method} {url}, attempt {attempt + 1}/{max_retries}: {e}")
                    if attempt < max_retries - 1:
                        time.sleep(2 ** attempt)  # 指数退避
                        continue
                
                # 其他HTTP错误，记录并抛出
                logger.error("Request failed: %s", str(e), exc_info=True)
                self._record_failure_info(method, url, params, proxies, str(e))
                raise
                
            except (ReadTimeout, ConnectTimeout, Timeout) as e:
                # 超时错误，可以重试
                last_error = e
                logger.warning(f"Timeout error for {method} {url}, attempt {attempt + 1}/{max_retries}: {e}")
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)  # 指数退避
                    continue
                # 最后一次尝试也失败，记录并抛出
                logger.error("Request failed after retries: %s", str(e), exc_info=True)
                self._record_failure_info(method, url, params, proxies, str(e))
                raise
                
            except RequestsConnectionError as e:
                # 连接错误，可以重试
                last_error = e
                logger.warning(f"Connection error for {method} {url}, attempt {attempt + 1}/{max_retries}: {e}")
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)  # 指数退避
                    continue
                # 最后一次尝试也失败，记录并抛出
                logger.error("Request failed after retries: %s", str(e), exc_info=True)
                self._record_failure_info(method, url, params, proxies, str(e))
                raise
                
            except Exception as e:
                # 其他未知错误
                last_error = e
                logger.error("Request failed: %s", str(e), exc_info=True)
                self._record_failure_info(method, url, params, proxies, str(e))
                raise
        
        # 如果所有重试都失败
        if last_error:
            raise last_error

    def httpx_request(self, method: str, url: str, is_http2: bool = False,
                     content: Optional[bytes] = None, data: Optional[Dict] = None,
                     files: Optional[Dict] = None, json: Optional[Dict] = None,
                     params: Optional[Dict] = None, headers: Optional[Dict] = None,
                     cookies: Optional[Dict] = None, timeout: Optional[float] = None,
                     extensions: Optional[Dict] = None, proxy: Optional[str] = None,
                     **kwargs) -> Optional[httpx.Response]:
        """Make HTTP request using httpx library.

        Args:
            method (str): HTTP method (GET, POST, etc.).
            url (str): Request URL.
            is_http2 (bool): Whether to use HTTP/2.
            content (Optional[bytes]): Raw request content.
            data (Optional[Dict]): Form data.
            files (Optional[Dict]): Files to upload.
            json (Optional[Dict]): JSON data to send.
            params (Optional[Dict]): URL parameters.
            headers (Optional[Dict]): Request headers.
            cookies (Optional[Dict]): Request cookies.
            timeout (Optional[float]): Request timeout. Default is 30.0 seconds.
            extensions (Optional[Dict]): Request extensions.
            proxy (Optional[str]): Proxy server address.
            **kwargs: Additional arguments for httpx.

        Returns:
            Optional[httpx.Response]: Response object or None if request fails.

        Raises:
            Exception: If request fails after all retries (only for retryable errors).
        """
        proxies = self._format_proxy(proxy)
        if timeout is None:
            timeout = 30.0
        
        max_retries = 3
        last_error = None
        
        for attempt in range(max_retries):
            try:
                with httpx.Client(http2=is_http2, proxies=proxies, timeout=timeout) as client:
                    response = client.request(
                        method=method.upper(),
                        url=url,
                        content=content,
                        data=data,
                        files=files,
                        json=json,
                        params=params,
                        headers=headers,
                        cookies=cookies,
                        extensions=extensions,
                        **kwargs
                    )
                    response.raise_for_status()
                    return response
            except httpx.HTTPStatusError as e:
                # HTTP错误
                last_error = e
                status_code = e.response.status_code
                
                # 客户端错误（4xx），不重试
                if 400 <= status_code < 500:
                    skip_logging = status_code == 403
                    log_level = logger.debug if skip_logging else logger.warning
                    log_level(f"HTTP %d error for %s %s: %s", status_code, method, url, str(e))
                    self._record_failure_info(method, url, params, proxies, str(e), skip_logging=skip_logging)
                    return None
                
                # 服务器错误（5xx），可以重试
                if 500 <= status_code < 600:
                    logger.warning(f"HTTP {status_code} error for {method} {url}, attempt {attempt + 1}/{max_retries}: {e}")
                    if attempt < max_retries - 1:
                        time.sleep(2 ** attempt)
                        continue
                
                logger.error("Request failed: %s", str(e), exc_info=True)
                self._record_failure_info(method, url, params, proxies, str(e))
                raise
                
            except (httpx.ReadTimeout, httpx.ConnectTimeout, httpx.TimeoutException) as e:
                # 超时错误，可以重试
                last_error = e
                logger.warning(f"Timeout error for {method} {url}, attempt {attempt + 1}/{max_retries}: {e}")
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)
                    continue
                logger.error("Request failed after retries: %s", str(e), exc_info=True)
                self._record_failure_info(method, url, params, proxies, str(e))
                raise
                
            except httpx.RequestError as e:
                # 连接错误，可以重试
                last_error = e
                logger.warning(f"Connection error for {method} {url}, attempt {attempt + 1}/{max_retries}: {e}")
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)
                    continue
                logger.error("Request failed after retries: %s", str(e), exc_info=True)
                self._record_failure_info(method, url, params, proxies, str(e))
                raise
                
            except Exception as e:
                # 其他未知错误
                last_error = e
                logger.error("Request failed: %s", str(e), exc_info=True)
                self._record_failure_info(method, url, params, proxies, str(e))
                raise
        
        if last_error:
            raise last_error

    def request(self, method: str, url: str, is_http2: bool = False,
                params: Optional[Dict] = None, data: Optional[Union[Dict, bytes]] = None,
                json: Optional[Dict] = None, headers: Optional[Dict] = None,
                files: Optional[Dict] = None, verify: Optional[bool] = None,
                cert: Optional[Union[str, Tuple[str, str]]] = None,
                timeout: Optional[Union[int, Tuple[int, int], float]] = None,
                proxy: Optional[str] = None, content: Optional[bytes] = None,
                cookies: Optional[Dict] = None, extensions: Optional[Dict] = None,
                **kwargs) -> Optional[Union[requests.Response, httpx.Response]]:
        """Make HTTP request using either requests or httpx library.

        Args:
            method (str): HTTP method (GET, POST, etc.).
            url (str): Request URL.
            is_http2 (bool): Whether to use HTTP/2 (requires httpx).
            params (Optional[Dict]): URL parameters.
            data (Optional[Union[Dict, bytes]]): Request body data.
            json (Optional[Dict]): JSON data to send.
            headers (Optional[Dict]): Request headers.
            files (Optional[Dict]): Files to upload.
            verify (bool): Whether to verify SSL certificates.
            cert (Optional[Union[str, Tuple[str, str]]]): SSL certificate.
            timeout (Optional[Union[int, Tuple[int, int], float]]): Request timeout.
            proxy (Optional[str]): Proxy server address.
            content (Optional[bytes]): Raw request content.
            cookies (Optional[Dict]): Request cookies.
            extensions (Optional[Dict]): Request extensions.
            **kwargs: Additional arguments for the request.

        Returns:
            Optional[Union[requests.Response, httpx.Response]]: Response object or None if request fails.

        Raises:
            Exception: If request fails after all retries.
        """
        try:
            if is_http2:
                return self.httpx_request(
                    method=method,
                    url=url,
                    is_http2=is_http2,
                    content=content,
                    data=data,
                    files=files,
                    json=json,
                    params=params,
                    headers=headers,
                    cookies=cookies,
                    timeout=timeout,
                    extensions=extensions,
                    proxy=proxy,
                    **kwargs
                )
            return self.requests_request(
                method=method,
                url=url,
                params=params,
                data=data,
                json=json,
                headers=headers,
                files=files,
                verify=verify,
                cert=cert,
                timeout=timeout,
                proxy=proxy,
                **kwargs
            )
        except Exception as e:
            # 错误已经在子方法中处理，这里只需要记录
            logger.error("Request failed in request() method: %s", str(e), exc_info=True)
            raise

    def request_with_time_sleep(self, timesecond: float, method: str, url: str,
                              is_http2: bool = False, params: Optional[Dict] = None,
                              data: Optional[Union[Dict, bytes]] = None,
                              json: Optional[Dict] = None, headers: Optional[Dict] = None,
                              files: Optional[Dict] = None, verify: Optional[bool] = None,
                              cert: Optional[Union[str, Tuple[str, str]]] = None,
                              timeout: Optional[Union[int, Tuple[int, int], float]] = None,
                              proxy: Optional[str] = None, content: Optional[bytes] = None,
                              cookies: Optional[Dict] = None, extensions: Optional[Dict] = None,
                              **kwargs) -> Optional[Union[requests.Response, httpx.Response]]:
        """Make HTTP request with a delay before sending.

        Args:
            timesecond (float): Delay time in seconds.
            method (str): HTTP method (GET, POST, etc.).
            url (str): Request URL.
            is_http2 (bool): Whether to use HTTP/2.
            params (Optional[Dict]): URL parameters.
            data (Optional[Union[Dict, bytes]]): Request body data.
            json (Optional[Dict]): JSON data to send.
            headers (Optional[Dict]): Request headers.
            files (Optional[Dict]): Files to upload.
            verify (bool): Whether to verify SSL certificates.
            cert (Optional[Union[str, Tuple[str, str]]]): SSL certificate.
            timeout (Optional[Union[int, Tuple[int, int], float]]): Request timeout.
            proxy (Optional[str]): Proxy server address.
            content (Optional[bytes]): Raw request content.
            cookies (Optional[Dict]): Request cookies.
            extensions (Optional[Dict]): Request extensions.
            **kwargs: Additional arguments for the request.

        Returns:
            Optional[Union[requests.Response, httpx.Response]]: Response object or None if request fails.
        """
        time.sleep(timesecond)
        return self.request(
            method=method,
            url=url,
            is_http2=is_http2,
            params=params,
            data=data,
            json=json,
            headers=headers,
            files=files,
            verify=verify,
            cert=cert,
            timeout=timeout,
            proxy=proxy,
            content=content,
            cookies=cookies,
            extensions=extensions,
            **kwargs
        )



# Create singleton instance (with SSL verification disabled by default to avoid warnings)
# Warning: urllib3 InsecureRequestWarning has been disabled globally
request_main = RequestMain(verify_ssl=False)

