# 交易配置用户关联使用指南

## 一、概述

交易配置现在支持关联用户并保存在数据库中，每个用户可以有自己独立的交易配置，包括：
- 券商客户端类型（broker）
- 交易客户端配置（用户名、密码、客户端路径等）
- 风险控制参数
- 交易策略参数

## 二、数据库更新

### 2.1 执行数据库迁移

首先需要执行数据库迁移脚本，添加新字段：

```bash
mysql -u root -p stock < database/alter_auto_trade_config_add_broker.sql
```

### 2.2 新增字段说明

- `broker`: 券商客户端类型（htzq_client/ht_client/gj_client/universal_client/ths/xq/gf_client）
- `client_config_json`: 交易客户端配置JSON（存储 user, password, exe_path 等）

## 三、配置管理

### 3.1 通过 Web 界面配置

1. **登录系统**
   - 访问 `http://localhost:9988/trade`
   - 使用您的账户登录

2. **创建交易配置**
   - 点击"添加配置"按钮
   - 填写以下信息：
     - **策略名称**: 配置的名称（如"我的自动交易配置"）
     - **策略类型**: strategy/ai/manual
     - **券商类型**: 选择您使用的券商客户端类型
     - **客户端配置**: 
       - 如果是 `ths` 或 `gf_client`，需要填写 `exe_path`（客户端路径）
       - 如果是其他类型，需要填写 `user` 和 `password`
       - 如果是 `ht_client`，还需要填写 `comm_password`
       - 如果是 `xq`，需要填写 `cookies`, `portfolio_code`, `portfolio_market`
     - **风险控制参数**: 根据您的需求设置
     - **交易时间**: 设置交易时间段

3. **保存配置**
   - 配置会自动关联到当前登录的用户
   - 每个用户可以有多个配置，但只有一个可以启用

### 3.2 配置示例

#### 示例1：同花顺客户端（ths/gf_client）

```json
{
  "strategy_name": "我的自动交易",
  "strategy_type": "strategy",
  "broker": "ths",
  "client_config": {
    "exe_path": "C:/gfzqrzrq/xiadan.exe"
  },
  "max_position_count": 10,
  "max_single_position_ratio": 20.0,
  "max_total_position_ratio": 80.0,
  "min_trade_amount": 1000.0,
  "max_trade_amount": 100000.0,
  "stop_loss_ratio": 5.0,
  "take_profit_ratio": 10.0,
  "trade_time_start": "09:30:00",
  "trade_time_end": "15:00:00"
}
```

**注意**: 使用 `ths` 类型时，需要先手动打开并登录客户端，然后程序才能连接。

#### 示例2：国金客户端（gj_client）

```json
{
  "strategy_name": "我的自动交易",
  "strategy_type": "strategy",
  "broker": "gj_client",
  "client_config": {
    "user": "888888888888",
    "password": "888888"
  },
  "max_position_count": 10,
  "max_single_position_ratio": 20.0,
  "max_total_position_ratio": 80.0,
  "min_trade_amount": 1000.0,
  "max_trade_amount": 100000.0,
  "stop_loss_ratio": 5.0,
  "take_profit_ratio": 10.0,
  "trade_time_start": "09:30:00",
  "trade_time_end": "15:00:00"
}
```

#### 示例3：华泰客户端（ht_client）

```json
{
  "strategy_name": "我的自动交易",
  "strategy_type": "strategy",
  "broker": "ht_client",
  "client_config": {
    "user": "华泰用户名",
    "password": "华泰明文密码",
    "comm_password": "华泰通讯密码"
  },
  "max_position_count": 10,
  "max_single_position_ratio": 20.0,
  "max_total_position_ratio": 80.0,
  "min_trade_amount": 1000.0,
  "max_trade_amount": 100000.0,
  "stop_loss_ratio": 5.0,
  "take_profit_ratio": 10.0,
  "trade_time_start": "09:30:00",
  "trade_time_end": "15:00:00"
}
```

#### 示例4：东方财富客户端（eastmoney/dfcf）

**方式1：同花顺客户端方式**

```json
{
  "strategy_name": "东方财富自动交易",
  "strategy_type": "strategy",
  "broker": "eastmoney",
  "client_config": {
    "exe_path": "C:/Program Files/东方财富/xiadan.exe"
  },
  "max_position_count": 10,
  "max_single_position_ratio": 20.0,
  "max_total_position_ratio": 80.0,
  "min_trade_amount": 1000.0,
  "max_trade_amount": 100000.0,
  "stop_loss_ratio": 5.0,
  "take_profit_ratio": 10.0,
  "trade_time_start": "09:30:00",
  "trade_time_end": "15:00:00"
}
```

**方式2：自动登录方式**

```json
{
  "strategy_name": "东方财富自动交易",
  "strategy_type": "strategy",
  "broker": "eastmoney",
  "client_config": {
    "user": "东方财富账号",
    "password": "交易密码"
  },
  "max_position_count": 10,
  "max_single_position_ratio": 20.0,
  "max_total_position_ratio": 80.0,
  "min_trade_amount": 1000.0,
  "max_trade_amount": 100000.0,
  "stop_loss_ratio": 5.0,
  "take_profit_ratio": 10.0,
  "trade_time_start": "09:30:00",
  "trade_time_end": "15:00:00"
}
```

**注意**: 
- 使用方式1时，需要先手动打开并登录客户端
- 使用方式2时，需要 easytrader 支持东方财富的自动登录
- 详细说明请参考 `docs/EASTMONEY_CONFIG.md`

## 四、代码使用

### 4.1 使用 TradeConfigManager

```python
from joestock.trade.trade_config_manager import TradeConfigManager

# 创建配置管理器
config_manager = TradeConfigManager()

# 获取用户配置
user_id = 1
config = config_manager.get_user_config(user_id)

# 初始化交易对象
trader = config_manager.init_trader(config)

# 或使用缓存方式
trader = config_manager.get_trader_for_user(user_id)
```

### 4.2 使用 AutoTradeEngine

```python
from joestock.trade.auto_trade_engine import AutoTradeEngine
from joestock.trade.trade_config_manager import TradeConfigManager

# 获取用户配置和交易对象
config_manager = TradeConfigManager()
user_id = 1
trader = config_manager.get_trader_for_user(user_id)

# 创建交易引擎（会自动从数据库加载用户配置）
trade_engine = AutoTradeEngine(trader, user_id=user_id)

# 执行交易
success, message, order_id = trade_engine.execute_buy(
    code='000001',
    name='平安银行',
    price=Decimal('10.50'),
    amount=100,
    strategy_name='test',
    reason='测试买入'
)
```

### 4.3 多用户支持

系统支持多个用户同时使用，每个用户有独立的配置：

```python
from joestock.trade.trade_config_manager import TradeConfigManager

config_manager = TradeConfigManager()

# 获取所有启用的配置
configs = config_manager.get_all_enabled_configs()

# 为每个用户创建交易引擎
for config in configs:
    user_id = config.get('user_id')
    if user_id:
        trader = config_manager.init_trader(config)
        if trader:
            trade_engine = AutoTradeEngine(trader, user_id=user_id)
            # 使用交易引擎...
```

## 五、策略更新

### 5.1 修改策略以支持多用户

如果需要支持多用户，可以修改策略文件：

```python
from joestock.trade.trade_config_manager import TradeConfigManager
from joestock.trade.auto_trade_engine import AutoTradeEngine

class Strategy(StrategyTemplate):
    name = 'auto_strategy_trade'
    
    def init(self):
        # 初始化配置管理器
        self.config_manager = TradeConfigManager()
        
        # 获取所有启用的配置
        self.configs = self.config_manager.get_all_enabled_configs()
        
        # 为每个配置创建交易引擎
        self.trade_engines = {}
        for config in self.configs:
            user_id = config.get('user_id')
            if user_id:
                trader = self.config_manager.init_trader(config)
                if trader:
                    trade_engine = AutoTradeEngine(trader, user_id=user_id)
                    self.trade_engines[user_id] = trade_engine
    
    def strategy(self):
        # 为每个用户执行策略
        for user_id, trade_engine in self.trade_engines.items():
            # 执行交易逻辑...
            pass
```

## 六、安全注意事项

1. **密码安全**
   - 客户端配置中的密码以明文形式存储在数据库中
   - 建议对数据库进行加密或使用加密字段
   - 不要将配置文件提交到代码仓库

2. **权限控制**
   - 每个用户只能访问和修改自己的配置
   - 系统默认配置（user_id 为 NULL）可以被所有用户查看，但只有管理员可以修改

3. **配置验证**
   - 系统会自动验证配置格式
   - 确保 broker 类型和 client_config 格式匹配

## 七、常见问题

### Q1: 如何切换不同的券商？

A: 在 Web 界面中创建新的配置，选择不同的 broker 类型和对应的客户端配置。

### Q2: 可以同时使用多个券商吗？

A: 可以，每个用户可以有多个配置，但同一时间只能启用一个配置。

### Q3: 如何备份配置？

A: 配置保存在数据库中，可以通过数据库备份功能备份。也可以通过 Web 界面导出配置 JSON。

### Q4: 忘记密码怎么办？

A: 可以通过 Web 界面修改配置中的密码。如果是同花顺客户端，需要重新手动登录。

### Q5: 配置不生效怎么办？

A: 
1. 检查配置是否已启用（is_enabled = 1）
2. 检查 broker 类型是否正确
3. 检查客户端配置格式是否正确
4. 查看日志文件了解详细错误信息

## 八、API 接口

### 8.1 获取配置

```
GET /joestock/api/trade/config?config_id=1
GET /joestock/api/trade/config
```

### 8.2 创建/更新配置

```
POST /joestock/api/trade/config
Content-Type: application/json

{
  "id": 1,  // 更新时提供，创建时不提供
  "strategy_name": "我的自动交易",
  "broker": "ths",
  "client_config": {
    "exe_path": "C:/gfzqrzrq/xiadan.exe"
  },
  "max_position_count": 10,
  ...
}
```

### 8.3 删除配置

```
DELETE /joestock/api/trade/config?config_id=1
```

---

**更新时间**: 2024-12-20  
**版本**: v1.0

