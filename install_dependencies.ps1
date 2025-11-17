# 分批安装依赖脚本
# 用于解决依赖解析深度过深的问题

Write-Host "开始分批安装依赖..." -ForegroundColor Green

# 第1批：基础依赖（无复杂依赖关系的包）
Write-Host "`n[1/4] 安装基础依赖..." -ForegroundColor Yellow
pip install arrow==1.3.0 attr==0.3.2 beautifulsoup4==4.13.5 ConfigParser==7.2.0 cryptography==46.0.1
pip install docutils>=0.20,<0.22 easytrader==0.23.7 filelock==3.19.1
pip install HTMLParser==0.0.2 ipython==8.12.3 ipywidgets==8.1.7
pip install keyring>=25.6.0 Logbook==1.8.2 numpy==2.3.3 pandas==2.3.2
pip install protobuf==6.32.1 py_mini_racer==0.6.0 pycryptodome==3.23.0
pip install pymysql==1.1.2 pyOpenSSL==25.3.0 python_dateutil==2.9.0.post0
pip install redis==6.4.0 Sphinx>=8.2.3 SQLAlchemy==2.0.43
pip install thread==2.0.5 tornado==6.5.2 tqdm==4.67.1
pip install urllib3_secure_extra==0.1.0 openpyxl==3.1.2

# 第2批：数据可视化（bokeh 可能有复杂依赖）
Write-Host "`n[2/4] 安装数据可视化依赖..." -ForegroundColor Yellow
pip install bokeh==3.8.0

# 第3批：AI 分析核心框架
Write-Host "`n[3/4] 安装 AI 分析核心框架..." -ForegroundColor Yellow
pip install langchain-core>=0.3.0,<0.4.0
pip install langchain>=0.3.0,<0.4.0
pip install langchain-openai>=0.3.23,<0.4.0
pip install langchain-anthropic>=0.3.15,<0.4.0
pip install langchain-google-genai>=2.1.5,<3.0.0
pip install langgraph>=0.4.8,<0.5.0

# 第4批：AI 分析其他依赖
Write-Host "`n[4/4] 安装 AI 分析其他依赖..." -ForegroundColor Yellow
pip install openai>=1.0.0,<2.0.0
pip install dashscope>=1.20.0,<2.0.0
# google-generativeai 已包含在 langchain-google-genai 中，不需要单独安装
pip install yfinance>=0.2.63,<1.0.0
pip install akshare>=1.16.98,<2.0.0
pip install tushare>=1.4.21,<2.0.0
pip install finnhub-python>=2.4.23,<3.0.0
pip install feedparser>=6.0.11,<7.0.0
pip install praw>=7.8.1,<8.0.0
pip install chromadb>=1.0.12,<2.0.0
pip install python-dotenv>=1.0.0,<2.0.0
pip install requests>=2.32.4,<3.0.0

Write-Host "`n依赖安装完成！" -ForegroundColor Green
Write-Host "注意：TA_Lib 和 jnius 需要单独处理（见 requirements.txt 中的说明）" -ForegroundColor Yellow

