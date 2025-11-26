# 定时任务快速开始

## 快速开始

### 1. 查看所有任务

```bash
python cron/task_manager.py list
```

### 2. 启用/禁用任务

```bash
# 启用每小时任务
python cron/task_manager.py enable hourly

# 禁用每小时任务
python cron/task_manager.py disable hourly
```

### 3. 手动执行任务

```bash
# 执行每日数据更新
python cron/task_runner.py daily

# 执行每周日志清理
python cron/task_runner.py weekly
```

### 4. 生成 crontab 配置

```bash
# 生成并保存到文件
python cron/task_manager.py crontab --output cron/crontab.example

# 导入到系统 crontab
crontab cron/crontab.example
```

## 常用命令

| 命令 | 说明 |
|------|------|
| `python cron/task_manager.py list` | 列出所有任务 |
| `python cron/task_manager.py show <task_name>` | 查看任务详情 |
| `python cron/task_manager.py enable <task_name>` | 启用任务 |
| `python cron/task_manager.py disable <task_name>` | 禁用任务 |
| `python cron/task_manager.py crontab` | 生成 crontab 配置 |
| `python cron/task_runner.py <task_name>` | 执行任务 |

## 任务名称

- `hourly` - 每小时数据更新
- `daily` - 每天数据更新（默认启用）
- `workdayly` - 工作日数据更新
- `weekly` - 每周日志清理（默认启用）
- `monthly` - 每月缓存清理
- `cleanup_eval_results` - 清理过期评估结果（默认启用）

## 配置文件

所有任务配置在 `cron/tasks.json` 文件中，可以手动编辑或使用 `task_manager.py` 管理。

## 更多信息

详细文档请参考 [README.md](README.md)

