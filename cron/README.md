# 定时任务配置说明

本目录包含项目的定时任务脚本和配置，采用统一的配置管理系统。

## 目录结构

```
cron/
├── tasks.json              # 统一的定时任务配置文件（核心）
├── task_runner.py          # 统一的任务执行器
├── task_manager.py          # 任务管理器（用于管理任务）
├── crontab.example          # Crontab 配置示例
├── README.md               # 本文件
├── cron.daily/             # 每天执行的任务脚本
│   ├── run_daily_data_update
│   └── run_daily_data_update.bat
├── cron.weekly/            # 每周执行的任务脚本
│   ├── run_weekly_log_cleanup
│   └── run_weekly_log_cleanup.bat
├── cron.hourly/            # 每小时执行的任务脚本
│   └── run_hourly
├── cron.workdayly/         # 工作日执行的任务脚本
│   └── run_workdayly
└── cron.monthly/           # 每月执行的任务脚本
    └── run_monthly
```

## 统一管理系统

### 核心文件

1. **`tasks.json`** - 统一的定时任务配置文件
   - 所有定时任务的配置都在此文件中
   - 支持启用/禁用、重试、超时等配置
   - 支持自定义操作（如shell命令）

2. **`task_runner.py`** - 统一的任务执行器
   - 所有定时任务脚本都通过此执行器运行
   - 自动处理日志记录、错误重试、超时控制
   - 支持环境变量替换

3. **`task_manager.py`** - 任务管理器
   - 用于查看、启用、禁用任务
   - 生成 crontab 配置

## 定时任务说明

### 1. 每小时数据更新 (hourly)

- **执行时间**: 每小时整点
- **功能**: 执行基础数据更新
- **脚本**: `joestock/job/basic_data_daily_job.py`
- **默认状态**: 禁用

### 2. 每天数据更新 (daily)

- **执行时间**: 每天凌晨 2:30
- **功能**: 执行完整的数据更新流程，包括：
  - 创建数据库
  - 股票基础数据更新
  - 股票其它基础数据更新
  - 股票指标数据更新
  - 股票k线形态更新
  - 股票策略数据更新
  - 股票回测数据更新
- **脚本**: `joestock/job/execute_daily_job.py`
- **默认状态**: 启用
- **重试**: 启用（最多3次，延迟10分钟）

### 3. 工作日数据更新 (workdayly)

- **执行时间**: 工作日（周一到周五）上午 9:00
- **功能**: 执行数据更新（与daily相同）
- **脚本**: `joestock/job/execute_daily_job.py`
- **默认状态**: 禁用

### 4. 每周日志清理 (weekly)

- **执行时间**: 每周一凌晨 3:00
- **功能**: 清理过期的日志文件
  - 删除7天前的日志文件
  - 清理轮转日志的旧备份（保留最近10个）
  - 清理以下目录的日志：
    - `joestock/log/`
    - `logs/`
    - `joestock/tradingagents/logs/` (如果存在)
- **脚本**: `joestock/job/cleanup_logs_job.py`
- **默认状态**: 启用

### 5. 每月缓存清理 (monthly)

- **执行时间**: 每月1日凌晨 4:00
- **功能**: 清理过期的缓存数据
  - 删除超过30天的历史缓存（`joestock/cache/hist/` 目录）
  - 缓存文件按月份组织（YYYYMM/YYYYMMDD/），便于清理
- **脚本**: `joestock/job/cleanup_cache_job.py`
- **默认状态**: ✅ 启用
- **保留天数**: 30天（可在配置中修改）

### 6. 清理过期评估结果 (cleanup_eval_results)

- **执行时间**: 每周日凌晨 5:00
- **功能**: 清理 `eval_results` 目录中过期的评估结果
  - 删除超过30天的评估结果文件
  - 因为评估结果已经保存在数据库中（`cn_stock_ai_analysis` 表），所以可以安全删除旧文件
  - 释放磁盘空间
- **脚本**: `joestock/job/cleanup_eval_results_job.py`
- **默认状态**: 启用
- **保留天数**: 30天（可在配置中修改）

## 使用方法

### 1. 查看所有任务

```bash
python cron/task_manager.py list
```

### 2. 查看任务详情

```bash
python cron/task_manager.py show daily
```

### 3. 启用/禁用任务

```bash
# 启用任务
python cron/task_manager.py enable hourly

# 禁用任务
python cron/task_manager.py disable hourly
```

### 4. 生成 crontab 配置

```bash
# 输出到控制台
python cron/task_manager.py crontab

# 输出到文件
python cron/task_manager.py crontab --output cron/crontab.example
```

### 5. 手动执行任务

```bash
# 使用统一执行器
python cron/task_runner.py daily

# 或直接运行原始脚本（仍然支持）
python joestock/job/execute_daily_job.py
```

## 安装和配置

### 方法1: 使用 crontab（推荐）

1. **生成 crontab 配置**：
   ```bash
   python cron/task_manager.py crontab --output cron/crontab.example
   ```

2. **编辑配置文件**，修改 `PROJECT_PATH` 和 `PYTHON_PATH` 为实际路径

3. **导入配置**：
   ```bash
   crontab cron/crontab.example
   ```

4. **验证配置**：
   ```bash
   crontab -l
   ```

### 方法2: 使用 Supervisor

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
   - 程序或脚本: `python`
   - 添加参数: `D:\projects\joe-stock\cron\task_runner.py daily`
   - 起始于: `D:\projects\joe-stock`

#### 配置每周一的日志清理任务

1. 打开"任务计划程序"（Task Scheduler）
2. 创建基本任务：
   - 名称: `JoeStock Weekly Log Cleanup`
   - 触发器: 每周，选择星期一，时间: 03:00
   - 操作: 启动程序
   - 程序或脚本: `python`
   - 添加参数: `D:\projects\joe-stock\cron\task_runner.py weekly`
   - 起始于: `D:\projects\joe-stock`

**注意**: 请根据实际项目路径修改上述路径。

## 配置文件说明

### tasks.json 结构

```json
{
  "version": "1.0.0",
  "project_path": "${PROJECT_PATH}",
  "python_path": "${PYTHON_PATH}",
  "log_dir": "${PROJECT_PATH}/logs",
  "tasks": {
    "task_name": {
      "name": "任务显示名称",
      "description": "任务描述",
      "enabled": true,              // 是否启用
      "schedule": "30 2 * * *",    // Crontab 时间表达式
      "script": "joestock/job/xxx.py",  // Python 脚本路径
      "log_file": "cron_xxx.log",   // 日志文件名
      "timeout": 3600,              // 超时时间（秒）
      "retry": {                    // 重试配置
        "enabled": true,
        "max_retries": 3,
        "retry_delay": 600
      },
      "custom_action": {            // 自定义操作（可选）
        "type": "shell",
        "command": "rm -rf ${PROJECT_PATH}/cache/*"
      }
    }
  }
}
```

### 环境变量

配置文件支持以下环境变量：
- `${PROJECT_PATH}` - 项目根目录（自动检测）
- `${PYTHON_PATH}` - Python 解释器路径（自动检测）

## 日志记录

所有任务的执行日志都记录在 `logs/` 目录下：

- 数据更新任务: `logs/cron_daily.log`
- 日志清理任务: `logs/cron_weekly.log`
- 每小时任务: `logs/cron_hourly.log`
- 工作日任务: `logs/cron_workdayly.log`
- 每月任务: `logs/cron_monthly.log`

每个任务执行后会在日志文件中记录：
```
[2024-01-01 02:30:00] daily - SUCCESS
[2024-01-01 02:30:15] daily - FAILED
```

## 路径配置

**重要**: 脚本会自动检测项目路径，无需手动配置。但如果需要自定义，可以：

1. 修改 `tasks.json` 中的 `project_path` 和 `python_path`
2. 或设置环境变量 `PROJECT_PATH` 和 `PYTHON_PATH`

## 注意事项

1. **Python 路径**: 脚本会自动使用当前 Python 解释器，无需手动配置
2. **日志目录**: 脚本会自动创建日志目录，确保有写入权限
3. **执行时间**: 建议在非交易时间执行数据更新任务
4. **日志清理**: 日志清理任务会永久删除文件，请确保备份重要日志
5. **任务启用**: 只有 `tasks.json` 中 `enabled: true` 的任务才会执行
6. **重试机制**: 启用重试的任务在失败后会自动重试，避免临时性错误
7. **超时控制**: 每个任务都有超时时间限制，防止任务长时间挂起

## 故障排查

### 任务未执行

1. 检查任务是否启用：
   ```bash
   python cron/task_manager.py show task_name
   ```

2. 检查 crontab 配置：
   ```bash
   crontab -l
   ```

3. 检查日志文件：
   ```bash
   tail -f logs/cron_daily.log
   ```

### 任务执行失败

1. 查看详细日志：
   ```bash
   python cron/task_runner.py task_name
   ```

2. 检查 Python 脚本路径是否正确
3. 检查数据库连接是否正常
4. 检查文件权限

### 手动测试任务

```bash
# 直接运行任务执行器
python cron/task_runner.py daily

# 或运行原始 Python 脚本
python joestock/job/execute_daily_job.py
```

## 迁移说明

如果你之前使用的是旧版本的 cron 脚本，新的统一管理系统完全向后兼容：

1. 所有旧的 cron 脚本仍然可以正常使用
2. 新的脚本会自动调用统一的任务执行器
3. 可以逐步迁移到新的配置系统

## 更新日志

- **v1.0.0** (2024-01-01)
  - 创建统一的定时任务管理系统
  - 支持配置文件管理所有任务
  - 支持任务启用/禁用
  - 支持自动重试和超时控制
  - 支持任务管理器工具
