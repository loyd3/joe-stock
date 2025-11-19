# 定时任务配置说明

本目录包含项目的定时任务脚本和配置。

## 目录结构

```
cron/
├── cron.daily/          # 每天执行的任务
│   ├── run_daily_data_update      # Linux/Unix 脚本
│   └── run_daily_data_update.bat  # Windows 批处理脚本
├── cron.weekly/         # 每周执行的任务
│   ├── run_weekly_log_cleanup      # Linux/Unix 脚本
│   └── run_weekly_log_cleanup.bat  # Windows 批处理脚本
├── cron.hourly/         # 每小时执行的任务
│   └── run_hourly
├── cron.workdayly/      # 工作日执行的任务
│   └── run_workdayly
├── cron.monthly/        # 每月执行的任务
│   └── run_monthly
├── crontab.example      # Crontab 配置示例
└── README.md           # 本文件
```

## 定时任务说明

### 1. 每天数据更新任务 (cron.daily/run_daily_data_update)

- **执行时间**: 每天凌晨 2:30
- **功能**: 执行完整的数据更新流程，包括：
  - 创建数据库
  - 股票基础数据更新
  - 股票其它基础数据更新
  - 股票指标数据更新
  - 股票k线形态更新
  - 股票策略数据更新
  - 股票回测数据更新

### 2. 每周日志清理任务 (cron.weekly/run_weekly_log_cleanup)

- **执行时间**: 每周一凌晨 3:00
- **功能**: 清理过期的日志文件
  - 删除7天前的日志文件
  - 清理轮转日志的旧备份（保留最近10个）
  - 清理以下目录的日志：
    - `joestock/log/`
    - `logs/`
    - `joestock/tradingagents/logs/` (如果存在)

## 安装和配置

### 方法1: 使用 crontab

1. 确保所有脚本文件具有执行权限：
```bash
chmod +x cron/cron.daily/run_daily_data_update
chmod +x cron/cron.weekly/run_weekly_log_cleanup
```

2. 编辑 crontab：
```bash
crontab -e
```

3. 添加以下内容（根据实际路径调整）：
```
# 每天凌晨2:30执行数据更新任务
30 2 * * * /data/joestock/cron/cron.daily/run_daily_data_update >> /data/logs/cron_daily.log 2>&1

# 每周一凌晨3:00执行日志清理任务
0 3 * * 1 /data/joestock/cron/cron.weekly/run_weekly_log_cleanup >> /data/logs/cron_weekly.log 2>&1
```

4. 或者直接导入配置：
```bash
crontab cron/crontab.example
```

### 方法2: 使用 Supervisor (推荐)

如果项目使用 Supervisor 管理进程，可以通过 `supervisor/supervisord.conf` 配置定时任务。

### 方法3: 使用 systemd timer (Linux)

创建 systemd timer 单元文件来管理定时任务。

### 方法4: 使用 Windows 任务计划程序

在 Windows 系统上，可以使用任务计划程序来配置定时任务：

#### 配置每天2:30的数据更新任务

1. 打开"任务计划程序"（Task Scheduler）
2. 创建基本任务：
   - 名称: `JoeStock Daily Data Update`
   - 触发器: 每天，时间: 02:30
   - 操作: 启动程序
   - 程序或脚本: `D:\projects\joe-stock\cron\cron.daily\run_daily_data_update.bat`
   - 起始于: `D:\projects\joe-stock\cron\cron.daily\`

#### 配置每周一的日志清理任务

1. 打开"任务计划程序"（Task Scheduler）
2. 创建基本任务：
   - 名称: `JoeStock Weekly Log Cleanup`
   - 触发器: 每周，选择星期一，时间: 03:00
   - 操作: 启动程序
   - 程序或脚本: `D:\projects\joe-stock\cron\cron.weekly\run_weekly_log_cleanup.bat`
   - 起始于: `D:\projects\joe-stock\cron\cron.weekly\`

**注意**: 请根据实际项目路径修改上述路径。

## 路径配置

**重要**: 脚本中的路径需要根据实际部署路径进行调整。

### Linux/Unix 系统
脚本中的路径 `/data/joestock` 需要根据实际部署路径进行调整。请修改以下文件：
- `cron/cron.daily/run_daily_data_update`
- `cron/cron.weekly/run_weekly_log_cleanup`
- `cron/crontab.example`

### Windows 系统
批处理脚本中的路径 `D:\projects\joe-stock` 需要根据实际部署路径进行调整。请修改以下文件：
- `cron/cron.daily/run_daily_data_update.bat`
- `cron/cron.weekly/run_weekly_log_cleanup.bat`

## 日志记录

- 数据更新任务的执行日志: `/data/logs/daily_data_update.log`
- 日志清理任务的执行日志: `/data/logs/weekly_log_cleanup.log`
- 日志清理操作的详细日志: `joestock/log/log_cleanup.log`

## 手动执行

### 手动执行数据更新任务
```bash
/data/joestock/cron/cron.daily/run_daily_data_update
```

或者直接运行 Python 脚本：
```bash
python3 /data/joestock/joestock/job/execute_daily_job.py
```

### 手动执行日志清理任务

**Linux/Unix:**
```bash
/data/joestock/cron/cron.weekly/run_weekly_log_cleanup
```

**Windows:**
```cmd
D:\projects\joe-stock\cron\cron.weekly\run_weekly_log_cleanup.bat
```

或者直接运行 Python 脚本：
```bash
# Linux/Unix
python3 /data/joestock/joestock/job/cleanup_logs_job.py

# Windows
python D:\projects\joe-stock\joestock\job\cleanup_logs_job.py
```

## 注意事项

1. 确保 Python 路径正确（脚本中使用 `/usr/local/bin/python3`）
2. 确保日志目录有写入权限
3. 建议在非交易时间执行数据更新任务
4. 日志清理任务会永久删除文件，请确保备份重要日志
5. 可以根据需要调整日志保留天数（在 `cleanup_logs_job.py` 中修改 `days_to_keep` 参数）

