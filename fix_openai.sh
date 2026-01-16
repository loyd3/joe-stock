#!/bin/bash
# 快速修复 openai DefaultHttpxClient 错误

echo "🔧 正在升级 openai 到支持 DefaultHttpxClient 的版本..."

# 升级 openai 到 >= 1.17.0
pip install --upgrade "openai>=1.17.0,<2.0.0"

# 验证安装
python3 -c "import openai; print(f'✅ openai 版本: {openai.__version__}'); assert hasattr(openai, 'DefaultHttpxClient'), '❌ DefaultHttpxClient 不存在'; print('✅ DefaultHttpxClient 可用')" 2>&1

if [ $? -eq 0 ]; then
    echo "✅ openai 升级成功！"
else
    echo "❌ openai 升级失败，请手动运行: pip install --upgrade 'openai>=1.17.0,<2.0.0'"
    exit 1
fi
