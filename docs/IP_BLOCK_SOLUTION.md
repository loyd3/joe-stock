# IP封禁解决方案

## 问题描述

当IP被东方财富网封禁后，会出现以下错误：
- `Connection aborted. RemoteDisconnected('Remote end closed connection without response')`
- HTTP 403 错误
- 连续多次连接失败

## 解决方案

### 方案1: 使用代理（推荐）

#### 1.1 设置环境变量

**Windows (PowerShell)**:
```powershell
$env:EASTMONEY_PROXY = "http://proxy.example.com:8080"
# 或
$env:HTTP_PROXY = "http://proxy.example.com:8080"
$env:HTTPS_PROXY = "http://proxy.example.com:8080"
```

**Windows (CMD)**:
```cmd
set EASTMONEY_PROXY=http://proxy.example.com:8080
set HTTP_PROXY=http://proxy.example.com:8080
set HTTPS_PROXY=http://proxy.example.com:8080
```

**Linux/Mac**:
```bash
export EASTMONEY_PROXY=http://proxy.example.com:8080
# 或
export HTTP_PROXY=http://proxy.example.com:8080
export HTTPS_PROXY=http://proxy.example.com:8080
```

#### 1.2 代理格式

- HTTP代理: `http://username:password@proxy.example.com:8080`
- SOCKS5代理: `socks5://username:password@proxy.example.com:1080`
- 无认证代理: `http://proxy.example.com:8080`

#### 1.3 验证代理

运行诊断脚本检查代理是否生效：
```bash
python scripts/check_eastmoney_api.py
```

### 方案2: 从数据库读取缓存数据（自动降级）

系统已实现自动降级机制，当API获取失败时会自动从数据库读取缓存数据。

**前提条件**:
- 数据库中已有历史数据（通过定时任务或其他方式获取）
- 数据表 `cn_stock_spot` 存在

**工作流程**:
1. 尝试从东方财富API获取数据
2. 如果失败且检测到IP封禁，自动从数据库读取
3. 优先读取指定日期的数据
4. 如果没有指定日期的数据，读取最近的数据

### 方案3: 等待IP解封

**临时限流**: 等待 10-30 分钟
**IP封禁**: 等待 30-60 分钟或更长时间

**建议**:
- 在等待期间不要继续请求
- 降低后续请求频率（至少5-10秒间隔）

### 方案4: 更换网络环境

1. **使用手机热点**: 切换到移动网络
2. **使用VPN**: 更换IP地址
3. **更换网络**: 使用其他网络环境

### 方案5: 使用其他数据源（需要代码修改）

可以考虑使用以下备用数据源：
- **AKShare**: 开源金融数据接口库
- **Tushare**: 官方金融数据平台（需要注册）
- **Yahoo Finance**: 国际股票数据（通过yfinance库）

## 配置示例

### 使用代理的完整配置

创建 `.env` 文件（如果项目支持）:
```env
EASTMONEY_PROXY=http://proxy.example.com:8080
```

或在代码中设置:
```python
import os
os.environ['EASTMONEY_PROXY'] = 'http://proxy.example.com:8080'
```

### 验证配置

```python
from joestock.core.crawling.stock_hist_em import check_eastmoney_api_status

status = check_eastmoney_api_status()
print(status)
```

## 最佳实践

1. **预防IP封禁**:
   - 请求间隔至少5-10秒
   - 避免高频并发请求
   - 在非交易时间减少请求频率

2. **监控和诊断**:
   - 定期运行诊断脚本检查API状态
   - 监控错误日志
   - 设置告警机制

3. **降级策略**:
   - 优先使用API获取最新数据
   - API失败时自动使用数据库缓存
   - 定期更新数据库缓存

4. **代理管理**:
   - 使用稳定的代理服务
   - 定期更换代理IP
   - 监控代理可用性

## 故障排查

### 检查IP是否被封禁

```bash
python scripts/check_eastmoney_api.py
```

### 检查代理是否生效

```python
import os
print("EASTMONEY_PROXY:", os.environ.get('EASTMONEY_PROXY'))
print("HTTP_PROXY:", os.environ.get('HTTP_PROXY'))
print("HTTPS_PROXY:", os.environ.get('HTTPS_PROXY'))
```

### 检查数据库缓存

```sql
SELECT MAX(date) as latest_date, COUNT(*) as count 
FROM cn_stock_spot;
```

## 相关文件

- `joestock/core/crawling/stock_hist_em.py` - 东方财富API实现（支持代理）
- `joestock/core/stockfetch.py` - 股票数据获取（支持数据库降级）
- `scripts/check_eastmoney_api.py` - API诊断工具
- `docs/EASTMONEY_API_RULES.md` - API使用规则

