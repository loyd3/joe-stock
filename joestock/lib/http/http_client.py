import datetime
import logging
import time
import warnings
from typing import Optional, Dict, Any, Union, Tuple

import httpx
import requests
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
                           proxies: Optional[Dict], error_message: str) -> None:
        """Record request failure information to log file.

        Args:
            method (str): HTTP method used.
            url (str): Request URL.
            params (Optional[Dict]): Request parameters.
            proxies (Optional[Dict]): Proxy settings used.
            error_message (str): Error message.
        """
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

    @retry(stop_max_attempt_number=5, retry_on_result=lambda re_data: re_data is None, wait_fixed=2000)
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
            data (Optional[Union[Dict, bytes]]): Request body data.
            json (Optional[Dict]): JSON data to send.
            headers (Optional[Dict]): Request headers.
            files (Optional[Dict]): Files to upload.
            verify (bool): Whether to verify SSL certificates.
            cert (Optional[Union[str, Tuple[str, str]]]): SSL certificate.
            timeout (Optional[Union[int, Tuple[int, int]]]): Request timeout.
            proxy (Optional[str]): Proxy server address.
            **kwargs: Additional arguments for requests.

        Returns:
            Optional[requests.Response]: Response object or None if request fails.

        Raises:
            Exception: If request fails after all retries.
        """
        try:
            proxies = self._format_proxy(proxy)
            # 如果 verify 未指定，使用默认值
            if verify is None:
                verify = self.verify_ssl
            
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
        except Exception as e:
            logger.error("Request failed: %s", str(e), exc_info=True)
            self._record_failure_info(method, url, params, proxies, str(e))
            raise

    @retry(stop_max_attempt_number=5, retry_on_result=lambda re_data: re_data is None, wait_fixed=2000)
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
            timeout (Optional[float]): Request timeout.
            extensions (Optional[Dict]): Request extensions.
            proxy (Optional[str]): Proxy server address.
            **kwargs: Additional arguments for httpx.

        Returns:
            Optional[httpx.Response]: Response object or None if request fails.

        Raises:
            Exception: If request fails after all retries.
        """
        try:
            proxies = self._format_proxy(proxy)
            with httpx.Client(http2=is_http2, proxies=proxies) as client:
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
                    timeout=timeout,
                    extensions=extensions,
                    **kwargs
                )
                response.raise_for_status()
                return response
        except Exception as e:
            logger.error("Request failed: %s", str(e), exc_info=True)
            self._record_failure_info(method, url, params, proxies, str(e))
            raise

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
            logger.error("Request failed: %s", str(e), exc_info=True)
            self._record_failure_info(method, url, params, self._format_proxy(proxy), str(e))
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

