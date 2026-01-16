from typing import Optional, List, Union, Dict, Any
from bs4 import BeautifulSoup, Tag, ResultSet
import re
try:
    import htmlmin2 as htmlmin
except ImportError:
    # 如果 htmlmin2 不可用，尝试使用 htmlmin（可能不兼容 Python 3.13）
    try:
        import htmlmin
    except ImportError:
        # 如果都不可用，使用简单的正则表达式实现
        htmlmin = None
from functools import lru_cache


# 解析html
# 以BeautifulSoup为主，然后结合etree让其能处理xpath
# BeautifulSoup功能足够强大且语法比较简便，结合etree让其有处理xpath，能更好的扩展其功能
# 此外，在以后遇到更好的解析html的模块，可以通过该类进行扩展
class ParseHtml:
    def __init__(self, html: str):
        """
        Initialize the ParseHtml class with HTML content.

        Args:
            html (str): HTML content to parse.

        Raises:
            ValueError: If html is empty or None.
            Exception: If HTML parsing fails.
        """
        if not html or not isinstance(html, str):
            raise ValueError("HTML content must be a non-empty string")

        try:
            # Initialize BeautifulSoup with HTML parser
            self.soup = BeautifulSoup(html, 'html.parser')
            self.soup.prettify()
            
            # Store original HTML
            self._original_html = html
        except Exception as e:
            raise Exception(f"Failed to parse HTML: {str(e)}")

    @lru_cache(maxsize=128)
    def minify_html(self, html: str) -> str:
        """
        Minify HTML code by removing unnecessary whitespace and comments.

        Args:
            html (str): Original HTML code.

        Returns:
            str: Minified HTML code.

        Raises:
            ValueError: If html is empty or None.
        """
        if not html or not isinstance(html, str):
            raise ValueError("HTML content must be a non-empty string")
        
        if htmlmin is None:
            # 简单的 HTML 压缩实现（如果 htmlmin 不可用）
            # 移除注释
            html = re.sub(r'<!--.*?-->', '', html, flags=re.DOTALL)
            # 移除多余空白
            html = re.sub(r'\s+', ' ', html)
            # 移除标签之间的空白
            html = re.sub(r'>\s+<', '><', html)
            return html.strip()
        
        # 使用 htmlmin 或 htmlmin2
        try:
            return htmlmin.minify(html, remove_empty_space=True)
        except TypeError:
            # htmlmin2 可能使用不同的参数名
            return htmlmin.minify(html)

    def to_string(self, minify: bool = False) -> str:
        """
        Convert the parsed HTML to string format.

        Args:
            minify (bool): Whether to return minified HTML. Defaults to False.

        Returns:
            str: HTML string representation.
        """
        if minify:
            return self.minify_html(self._original_html)
        return self.soup.prettify()

    def find_by_selector(self, selector: str) -> ResultSet:
        """
        Find elements using CSS selector.

        Args:
            selector (str): CSS selector string.

        Returns:
            ResultSet: Matching elements.

        Raises:
            ValueError: If selector is empty or None.
        """
        if not selector or not isinstance(selector, str):
            raise ValueError("Selector must be a non-empty string")

        try:
            return self.soup.select(selector)
        except Exception as e:
            print(f"Invalid selector '{selector}'. Error: {e}")
            return ResultSet([])

    def get_by_attr(self, element: Tag, attr: str, default: str = '') -> str:
        """
        Get attribute value from an element.

        Args:
            element (Tag): BeautifulSoup Tag object.
            attr (str): Attribute name.
            default (str): Default value if attribute not found.

        Returns:
            str: Attribute value or default.
        """
        if not isinstance(element, Tag):
            raise ValueError("Element must be a BeautifulSoup Tag object")
        if not attr or not isinstance(attr, str):
            raise ValueError("Attribute name must be a non-empty string")

        try:
            return element.attrs.get(attr, default)
        except Exception as e:
            print(f"Error getting attribute '{attr}': {e}")
            return default

    def get_innertext(self, element: Tag, separator: str = ' ') -> str:
        """
        Get text content from an element.

        Args:
            element (Tag): BeautifulSoup Tag object.
            separator (str): String to use between text segments.

        Returns:
            str: Text content.
        """
        if not isinstance(element, Tag):
            raise ValueError("Element must be a BeautifulSoup Tag object")
        return element.get_text(separator, strip=True)

    def get_child_innertext(self, element: Tag, separator: str = ' ') -> List[str]:
        """
        Get text content from child elements.

        Args:
            element (Tag): BeautifulSoup Tag object.
            separator (str): String to use between text segments.

        Returns:
            List[str]: List of text content from child elements.
        """
        if not isinstance(element, Tag):
            raise ValueError("Element must be a BeautifulSoup Tag object")
        return [self.get_innertext(child, separator) for child in element.children if child != '\n']

    def find_all_by_id(self, element_id: str) -> List[Tag]:
        """
        Find all elements with specific ID.

        Args:
            element_id (str): ID to search for.

        Returns:
            List[Tag]: Matching elements.
        """
        if not element_id or not isinstance(element_id, str):
            raise ValueError("Element ID must be a non-empty string")
        return self.soup.find_all(id=element_id)

    def find_all_by_class(self, class_name: str) -> List[Tag]:
        """
        Find all elements with specific class.

        Args:
            class_name (str): Class name to search for.

        Returns:
            List[Tag]: Matching elements.
        """
        if not class_name or not isinstance(class_name, str):
            raise ValueError("Class name must be a non-empty string")
        return self.soup.find_all(class_=class_name)

    def find(self, name: str, attrs: Optional[Dict[str, Any]] = None) -> Optional[Tag]:
        """
        Find first element matching criteria.

        Args:
            name (str): Tag name.
            attrs (Dict[str, Any], optional): Attribute filters.

        Returns:
            Optional[Tag]: First matching element or None.
        """
        if not name or not isinstance(name, str):
            raise ValueError("Tag name must be a non-empty string")
        if attrs is not None and not isinstance(attrs, dict):
            raise ValueError("Attributes must be a dictionary")

        try:
            return self.soup.find(name, attrs=attrs)
        except Exception as e:
            print(f"Error finding element: {e}")
            return None

    def find_all(self, name: str, attrs: Optional[Dict[str, Any]] = None) -> List[Tag]:
        """
        Find all elements matching criteria.

        Args:
            name (str): Tag name.
            attrs (Dict[str, Any], optional): Attribute filters.

        Returns:
            List[Tag]: All matching elements.
        """
        if not name or not isinstance(name, str):
            raise ValueError("Tag name must be a non-empty string")
        if attrs is not None and not isinstance(attrs, dict):
            raise ValueError("Attributes must be a dictionary")

        try:
            return self.soup.find_all(name, attrs=attrs)
        except Exception as e:
            print(f"Error finding elements: {e}")
            return []

