#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
国内新闻源工具测试
测试 ChinaNewsProvider 类和 get_china_stock_news 函数
"""

import sys
import os
import pytest
from datetime import datetime
import json
import io

# 设置控制台编码为 UTF-8，解决 Windows 控制台乱码问题
if sys.platform == 'win32':
    # Windows 系统：设置控制台代码页为 UTF-8
    try:
        # Python 3.7+
        import codecs
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')
    except AttributeError:
        # Python 3.6 或更早版本
        import codecs
        sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'replace')
        sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'replace')
    
    # 尝试设置控制台代码页（需要管理员权限，如果失败则忽略）
    try:
        import subprocess
        subprocess.run(['chcp', '65001'], shell=True, capture_output=True, check=False)
    except:
        pass

# 确保环境变量设置
os.environ['PYTHONIOENCODING'] = 'utf-8'

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))))

from joestock.tradingagents.dataflows.china_news_utils import ChinaNewsProvider, get_china_stock_news


def safe_print(*args, **kwargs):
    """
    安全打印函数，确保中文正确显示
    自动处理编码问题，避免 Windows 控制台乱码
    由于已经在文件开头设置了 sys.stdout 为 UTF-8，这里主要是处理 bytes 类型的数据
    """
    try:
        # 将所有参数转换为字符串并确保是 Unicode
        safe_args = []
        for arg in args:
            if isinstance(arg, bytes):
                try:
                    arg = arg.decode('utf-8')
                except UnicodeDecodeError:
                    try:
                        arg = arg.decode('gbk')
                    except UnicodeDecodeError:
                        arg = arg.decode('utf-8', errors='replace')
            safe_args.append(arg)
        
        # 使用普通的 print，因为 sys.stdout 已经设置为 UTF-8
        print(*safe_args, **kwargs)
        # 立即刷新，确保输出
        if hasattr(sys.stdout, 'flush'):
            sys.stdout.flush()
    except Exception as e:
        # 如果打印失败，尝试使用 ASCII 安全的方式
        try:
            print(*[repr(arg) for arg in args], **kwargs)
        except:
            print(f"Print error: {e}")


def safe_print_news(news, index=None):
    """
    安全地打印新闻内容，处理编码问题
    
    Args:
        news: 新闻字典
        index: 新闻索引（可选）
    """
    prefix = f"    {index}. " if index is not None else "    "
    
    # 打印标题
    title = news.get('title', '无标题')
    if title:
        # 尝试检测和处理编码
        if isinstance(title, bytes):
            try:
                title = title.decode('utf-8')
            except UnicodeDecodeError:
                try:
                    title = title.decode('gbk')
                except UnicodeDecodeError:
                    title = title.decode('utf-8', errors='replace')
        safe_print(f"{prefix}标题: {title}")
        safe_print(f"       标题类型: {type(title)}, 长度: {len(str(title))}")
        if isinstance(title, str):
            try:
                # 尝试显示原始字节（如果有问题）
                title_bytes = title.encode('utf-8')
                safe_print(f"       标题UTF-8字节: {title_bytes[:100]}")
            except:
                pass
    
    # 打印来源
    source = news.get('source', '未知')
    safe_print(f"       来源: {source}")
    
    # 打印时间
    publish_time = news.get('publish_time', '未知')
    safe_print(f"       时间: {publish_time}")
    
    # 打印内容
    content = news.get('content', '')
    if content:
        if isinstance(content, bytes):
            try:
                content = content.decode('utf-8')
            except UnicodeDecodeError:
                try:
                    content = content.decode('gbk')
                except UnicodeDecodeError:
                    content = content.decode('utf-8', errors='replace')
        safe_print(f"       内容: {content[:200]}{'...' if len(content) > 200 else ''}")
        safe_print(f"       内容类型: {type(content)}, 长度: {len(str(content))}")
    else:
        safe_print(f"       内容: (空)")
    
    # 打印URL
    url = news.get('url', '')
    if url:
        safe_print(f"       链接: {url}")
    
    # 打印完整的原始数据（JSON格式，用于调试）
    safe_print(f"       原始数据:")
    try:
        news_copy = {}
        for k, v in news.items():
            if isinstance(v, bytes):
                try:
                    news_copy[k] = v.decode('utf-8')
                except:
                    news_copy[k] = f"<bytes: {len(v)} bytes>"
            else:
                news_copy[k] = v
        safe_print(f"         {json.dumps(news_copy, ensure_ascii=False, indent=2)}")
    except Exception as e:
        safe_print(f"         (无法序列化: {e})")
    
    safe_print()


@pytest.fixture
def provider():
    """创建并返回 ChinaNewsProvider 实例"""
    return ChinaNewsProvider()


def test_china_news_provider_init(provider):
    """测试 ChinaNewsProvider 初始化"""
    print("=" * 80)
    print("测试 1: ChinaNewsProvider 初始化")
    print("=" * 80)
    
    assert provider is not None
    print(f"  [OK] 初始化成功")
    print(f"  Headers: {provider.headers.get('User-Agent', 'N/A')[:50]}...")
    print(f"  Timeout: {provider.timeout}秒")


def test_get_stock_news_cailianpress(provider):
    """测试财联社新闻获取"""
    stock_code = "000678"
    print("\n" + "=" * 80)
    print(f"测试 2: 财联社新闻获取 (股票代码: {stock_code})")
    print("=" * 80)
    
    try:
        news_list = provider.get_stock_news_cailianpress(stock_code, max_news=5)
        print(f"  [OK] 调用成功")
        print(f"  返回类型: {type(news_list)}")
        print(f"  新闻数量: {len(news_list)} 条")
        
        if news_list:
            print(f"\n  完整新闻内容:")
            for i, news in enumerate(news_list, 1):
                safe_print_news(news, index=i)
        else:
            print(f"  [WARN] 未获取到新闻（可能是API不可用或股票代码无新闻）")
        
        return news_list
    except Exception as e:
        print(f"  [ERROR] 调用失败: {e}")
        import traceback
        traceback.print_exc()
        return []


def test_get_stock_news_sina(provider):
    """测试新浪财经新闻获取"""
    stock_code = "000678"
    print("\n" + "=" * 80)
    print(f"测试 3: 新浪财经新闻获取 (股票代码: {stock_code})")
    print("=" * 80)
    
    try:
        news_list = provider.get_stock_news_sina(stock_code, max_news=5)
        print(f"  [OK] 调用成功")
        print(f"  返回类型: {type(news_list)}")
        print(f"  新闻数量: {len(news_list)} 条")
        
        if news_list:
            print(f"\n  完整新闻内容:")
            for i, news in enumerate(news_list, 1):
                safe_print_news(news, index=i)
        else:
            print(f"  [WARN] 未获取到新闻（可能是HTML结构变化或股票代码无新闻）")
        
        return news_list
    except Exception as e:
        print(f"  [ERROR] 调用失败: {e}")
        import traceback
        traceback.print_exc()
        return []


def test_get_stock_news_10jqka(provider):
    """测试同花顺新闻获取"""
    stock_code = "000678"
    print("\n" + "=" * 80)
    print(f"测试 4: 同花顺新闻获取 (股票代码: {stock_code})")
    print("=" * 80)
    
    try:
        news_list = provider.get_stock_news_10jqka(stock_code, max_news=5)
        print(f"  [OK] 调用成功")
        print(f"  返回类型: {type(news_list)}")
        print(f"  新闻数量: {len(news_list)} 条")
        
        if news_list:
            print(f"\n  完整新闻内容:")
            for i, news in enumerate(news_list, 1):
                safe_print_news(news, index=i)
        else:
            print(f"  [WARN] 未获取到新闻（可能是HTML结构变化或股票代码无新闻）")
        
        return news_list
    except Exception as e:
        print(f"  [ERROR] 调用失败: {e}")
        import traceback
        traceback.print_exc()
        return []


def test_get_stock_news_xueqiu(provider):
    """测试雪球新闻获取"""
    stock_code = "000678"
    print("\n" + "=" * 80)
    print(f"测试 5: 雪球新闻获取 (股票代码: {stock_code})")
    print("=" * 80)
    
    try:
        news_list = provider.get_stock_news_xueqiu(stock_code, max_news=5)
        print(f"  [OK] 调用成功")
        print(f"  返回类型: {type(news_list)}")
        print(f"  新闻数量: {len(news_list)} 条")
        
        if news_list:
            print(f"\n  完整新闻内容:")
            for i, news in enumerate(news_list, 1):
                safe_print_news(news, index=i)
        else:
            print(f"  [WARN] 未获取到新闻（可能是API限制或股票代码无新闻）")
        
        return news_list
    except Exception as e:
        print(f"  [ERROR] 调用失败: {e}")
        import traceback
        traceback.print_exc()
        return []


def test_get_stock_news_hexun(provider):
    """测试和讯网新闻获取"""
    stock_code = "000678"
    print("\n" + "=" * 80)
    print(f"测试 6: 和讯网新闻获取 (股票代码: {stock_code})")
    print("=" * 80)
    
    try:
        news_list = provider.get_stock_news_hexun(stock_code, max_news=5)
        print(f"  [OK] 调用成功")
        print(f"  返回类型: {type(news_list)}")
        print(f"  新闻数量: {len(news_list)} 条")
        
        if news_list:
            print(f"\n  完整新闻内容:")
            for i, news in enumerate(news_list, 1):
                safe_print_news(news, index=i)
        else:
            print(f"  [WARN] 未获取到新闻（可能是HTML结构变化或股票代码无新闻）")
        
        return news_list
    except Exception as e:
        print(f"  [ERROR] 调用失败: {e}")
        import traceback
        traceback.print_exc()
        return []


def test_get_china_stock_news_all_sources(stock_code="000678"):
    """测试统一接口 - 所有新闻源"""
    print("\n" + "=" * 80)
    print(f"测试 7: 统一接口 - 所有新闻源 (股票代码: {stock_code})")
    print("=" * 80)
    
    try:
        result = get_china_stock_news(stock_code, max_news=10, sources=None)
        print(f"  [OK] 调用成功")
        print(f"  返回类型: {type(result)}")
        print(f"  结果长度: {len(result)} 字符")
        
        # 显示完整结果
        print(f"\n  完整结果内容:")
        print("=" * 80)
        try:
            # 确保正确编码
            if isinstance(result, bytes):
                result = result.decode('utf-8', errors='replace')
            print(result)
        except Exception as e:
            print(f"  显示结果时出错: {e}")
            # 尝试其他编码
            try:
                if isinstance(result, bytes):
                    result = result.decode('gbk', errors='replace')
                    print(result)
            except:
                print(f"  原始结果 (前1000字符): {str(result)[:1000]}")
        
        print("=" * 80)
        
        if "[ERROR]" in result or "无法获取" in result:
            print(f"\n  [WARN] 返回包含错误信息")
        else:
            print(f"\n  [OK] 返回内容正常")
        
        return result
    except Exception as e:
        print(f"  [ERROR] 调用失败: {e}")
        import traceback
        traceback.print_exc()
        return None


def test_get_china_stock_news_specific_sources(stock_code="000678"):
    """测试统一接口 - 指定新闻源"""
    print("\n" + "=" * 80)
    print(f"测试 8: 统一接口 - 指定新闻源 (股票代码: {stock_code})")
    print("=" * 80)
    
    try:
        # 测试只使用财联社和新浪财经
        sources = ['cailianpress', 'sina']
        result = get_china_stock_news(stock_code, max_news=5, sources=sources)
        print(f"  [OK] 调用成功")
        print(f"  使用的新闻源: {sources}")
        print(f"  返回类型: {type(result)}")
        print(f"  结果长度: {len(result)} 字符")
        
        # 显示完整结果
        print(f"\n  完整结果内容:")
        print("=" * 80)
        try:
            # 确保正确编码
            if isinstance(result, bytes):
                result = result.decode('utf-8', errors='replace')
            print(result)
        except Exception as e:
            print(f"  显示结果时出错: {e}")
            # 尝试其他编码
            try:
                if isinstance(result, bytes):
                    result = result.decode('gbk', errors='replace')
                    print(result)
            except:
                print(f"  原始结果 (前1000字符): {str(result)[:1000]}")
        
        print("=" * 80)
        
        return result
    except Exception as e:
        print(f"  [ERROR] 调用失败: {e}")
        import traceback
        traceback.print_exc()
        return None


def test_get_china_stock_news_invalid_code():
    """测试统一接口 - 无效股票代码"""
    print("\n" + "=" * 80)
    print("测试 9: 统一接口 - 无效股票代码")
    print("=" * 80)
    
    try:
        result = get_china_stock_news("INVALID", max_news=5)
        print(f"  [OK] 调用成功（应该返回错误或空结果）")
        print(f"  返回类型: {type(result)}")
        print(f"  结果长度: {len(result)} 字符")
        # 处理可能包含特殊字符的结果
        preview = result[:200].encode('utf-8', errors='ignore').decode('utf-8', errors='ignore')
        print(f"\n  结果: {preview}")
        
        return result
    except Exception as e:
        print(f"  [ERROR] 调用失败: {e}")
        import traceback
        traceback.print_exc()
        return None


def test_get_china_stock_news_different_codes():
    """测试统一接口 - 不同股票代码"""
    print("\n" + "=" * 80)
    print("测试 10: 统一接口 - 不同股票代码")
    print("=" * 80)
    
    test_codes = ["000001", "600000", "300059"]
    
    for code in test_codes:
        print(f"\n  测试股票代码: {code}")
        try:
            result = get_china_stock_news(code, max_news=3, sources=['cailianpress', 'sina'])
            if "[ERROR]" not in result and "无法获取" not in result:
                print(f"    [OK] 成功获取新闻，长度: {len(result)} 字符")
            else:
                print(f"    [WARN] 未获取到新闻")
        except Exception as e:
            print(f"    [ERROR] 失败: {e}")


def test_display_raw_news_data(provider):
    """测试显示原始新闻数据 - 用于诊断乱码问题"""
    stock_code = "000678"
    print("\n" + "=" * 80)
    print(f"测试 11: 显示原始新闻数据 (股票代码: {stock_code})")
    print("=" * 80)
    print("此测试用于诊断乱码问题，显示所有新闻源的原始数据")
    print("=" * 80)
    
    # 测试所有新闻源
    source_methods = {
        'akshare': provider.get_stock_news_akshare,
        'eastmoney': provider.get_stock_news_eastmoney,
        '10jqka': provider.get_stock_news_10jqka,
        'sina': provider.get_stock_news_sina,
        'hexun': provider.get_stock_news_hexun,
        'cailianpress': provider.get_stock_news_cailianpress,
        'xueqiu': provider.get_stock_news_xueqiu
    }
    
    for source_name, method in source_methods.items():
        print(f"\n{'=' * 80}")
        print(f"新闻源: {source_name}")
        print(f"{'=' * 80}")
        try:
            news_list = method(stock_code, max_news=3)
            print(f"  获取到 {len(news_list)} 条新闻")
            
            if news_list:
                for i, news in enumerate(news_list, 1):
                    print(f"\n  --- 新闻 {i} ---")
                    safe_print_news(news)
            else:
                print(f"  [WARN] 未获取到新闻")
        except Exception as e:
            print(f"  [ERROR] 获取失败: {e}")
            import traceback
            traceback.print_exc()


if __name__ == "__main__":
    print("国内新闻源工具测试")
    # 如果直接运行此文件，执行所有测试
    print("国内新闻源工具测试")
    print("=" * 80)
    print(f"测试开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 80)
    print("\n注意: 使用 pytest 运行测试时，请使用命令: pytest test_china_news_utils.py")
    print("=" * 80)

