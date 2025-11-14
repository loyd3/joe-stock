# joestock 股票系统快速启动指南

## 一、最简单的启动方式

### Windows 系统

```bash
# 方式1：双击运行
start.bat

# 方式2：命令行运行
python main.py
```

### Linux/Mac 系统

```bash
# 方式1：使用启动脚本
chmod +x start.sh
./start.sh

# 方式2：直接运行
python3 main.py
```

启动后访问：**http://localhost:9988/**

## 二、首次使用

### 1. 初始化数据库

```bash
python main.py --init-db
```

或者：

```bash
cd joestock/job
python init_job.py
```

### 2. 检查系统环境

```bash
python main.py --check
```

这会检查：
- Python依赖包是否安装
- 数据库连接是否正常

## 三、常用启动选项

### 指定端口启动

```bash
python main.py --port 8080
```

### 初始化数据库并启动

```bash
python main.py --init-db --start
```

### 不检查数据库直接启动

```bash
python main.py --no-check-db
```

### 查看帮助

```bash
python main.py --help
```

## 四、完整启动流程

### 第一次使用

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 配置数据库（可选，默认使用本地MySQL）
cp env.example .env
# 编辑 .env 文件设置数据库密码等

# 3. 初始化数据库
python main.py --init-db

# 4. 启动Web服务
python main.py
```

### 日常使用

```bash
# 直接启动即可
python main.py
```

## 五、功能说明

启动后可以访问：

- **首页**: http://localhost:9988/
- **数据管理**: http://localhost:9988/joestock/data/management
- **股票数据**: http://localhost:9988/joestock/data?table_name=cn_stock_spot

## 六、常见问题

### 1. 端口被占用

```bash
# 使用其他端口
python main.py --port 9999
```

### 2. 数据库连接失败

- 确保MySQL服务已启动
- 检查数据库配置（.env文件或环境变量）
- 使用 `--no-check-db` 跳过检查（不推荐）

### 3. 依赖包缺失

```bash
# 重新安装依赖
pip install -r requirements.txt
```

### 4. 权限问题（Linux/Mac）

```bash
# 给启动脚本添加执行权限
chmod +x start.sh
```

## 七、停止服务

在运行服务的终端窗口按 `Ctrl+C` 停止服务。

## 八、后台运行（Linux/Mac）

```bash
# 使用 nohup 后台运行
nohup python3 main.py > /dev/null 2>&1 &

# 或使用 screen
screen -S joestock
python3 main.py
# 按 Ctrl+A 然后 D 退出screen，服务继续运行
# 重新连接：screen -r joestock
```

## 九、系统要求

- Python 3.8+
- MySQL 5.7+ 或 MariaDB 10.3+
- 至少 2GB 内存
- 至少 10GB 磁盘空间（用于存储数据）

## 十、获取帮助

- 查看完整文档：`README.md`
- 查看项目结构：`PROJECT_STRUCTURE.md`
- 查看数据库配置：`database/README.md`
- 查看开发指南：`docs/STRATEGY_DEVELOPMENT.md`

