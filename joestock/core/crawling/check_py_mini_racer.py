#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
诊断 py_mini_racer 安装问题的脚本
"""
import sys
import platform

print("=" * 60)
print("py_mini_racer 诊断工具")
print("=" * 60)
print(f"Python 版本: {sys.version}")
print(f"平台: {platform.platform()}")
print(f"架构: {platform.machine()}")
print()

# 检查 py_mini_racer 是否安装
try:
    import py_mini_racer
    print("✅ py_mini_racer 已安装")
    try:
        version = py_mini_racer.__version__
        print(f"   版本: {version}")
    except:
        print("   版本: 未知")
except ImportError as e:
    print(f"❌ py_mini_racer 未安装: {e}")
    print()
    print("安装命令:")
    print("  pip install py_mini_racer")
    sys.exit(1)

print()

# 检查是否可以初始化
try:
    print("尝试初始化 MiniRacer...")
    js_code = py_mini_racer.MiniRacer()
    print("✅ MiniRacer 初始化成功")
    
    # 测试执行代码
    try:
        result = js_code.eval("1+1")
        print(f"✅ JavaScript 执行测试成功: {result}")
    except Exception as e:
        print(f"❌ JavaScript 执行测试失败: {e}")
        
except Exception as e:
    print(f"❌ MiniRacer 初始化失败: {e}")
    print()
    print("=" * 60)
    print("问题诊断:")
    print("=" * 60)
    
    error_msg = str(e)
    if "symbol not found" in error_msg or "dlsym" in error_msg:
        print("问题: 底层 V8 引擎库符号找不到")
        print()
        print("这是 macOS 上常见的问题，通常是因为:")
        print("1. V8 库没有正确安装")
        print("2. py_mini_racer 编译时没有正确链接 V8")
        print("3. 架构不匹配（Intel vs Apple Silicon）")
        print()
        print("解决方案（macOS Apple Silicon）:")
        print()
        print("方法 1: 使用 Homebrew 安装 V8")
        print("  brew install v8")
        print("  pip uninstall py_mini_racer")
        print("  pip install py_mini_racer")
        print()
        print("方法 2: 使用 conda（推荐）")
        print("  conda install -c conda-forge py_mini_racer")
        print()
        print("方法 3: 从源码重新编译")
        print("  pip uninstall py_mini_racer")
        print("  pip install --no-binary py_mini_racer py_mini_racer")
        print()
        print("方法 4: 检查环境变量")
        print("  export DYLD_LIBRARY_PATH=$(brew --prefix v8)/lib:$DYLD_LIBRARY_PATH")
        print("  pip install --force-reinstall py_mini_racer")
    else:
        print(f"未知错误: {error_msg}")
        print()
        print("尝试重新安装:")
        print("  pip uninstall py_mini_racer")
        print("  pip install py_mini_racer")
    
    sys.exit(1)

print()
print("=" * 60)
print("✅ 所有检查通过！py_mini_racer 工作正常")
print("=" * 60)

