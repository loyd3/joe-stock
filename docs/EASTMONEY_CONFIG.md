# 东方财富交易配置指南

## 一、概述

东方财富证券（East Money）是支持自动交易的券商之一。本系统支持通过 easytrader 连接东方财富进行自动交易。

## 二、支持的连接方式

东方财富支持两种连接方式：

### 方式1：同花顺客户端方式（推荐）

如果东方财富支持同花顺客户端，可以使用 `ths` 或 `eastmoney` broker 类型，通过 `exe_path` 连接。

### 方式2：自动登录方式

如果 easytrader 支持东方财富的自动登录，可以使用 `eastmoney` 或 `dfcf` broker 类型，通过 `user` 和 `password` 自动登录。

## 三、配置步骤

### 3.1 通过 Web 界面配置

1. **登录系统**
   - 访问 `http://localhost:9988/trade`
   - 使用您的账户登录

2. **创建交易配置**
   - 点击"添加配置"按钮
   - 填写配置信息：
     - **策略名称**: 例如"东方财富自动交易"
     - **策略类型**: strategy/ai/manual
     - **券商类型**: 选择 `eastmoney` 或 `dfcf`
     - **客户端配置**: 
       - **方式1（同花顺方式）**: 填写 `exe_path`（客户端路径）
       - **方式2（自动登录）**: 填写 `user`（用户名）和 `password`（密码）

### 3.2 配置示例

#### 示例1：同花顺客户端方式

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

**注意**: 
- 使用此方式时，需要先手动打开并登录东方财富客户端
- 程序启动后会自动连接已登录的客户端
- 如果客户端未登录，程序会无法连接

#### 示例2：自动登录方式

```json
{
  "strategy_name": "东方财富自动交易",
  "strategy_type": "strategy",
  "broker": "eastmoney",
  "client_config": {
    "user": "您的东方财富账号",
    "password": "您的交易密码"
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
- 此方式需要 easytrader 支持东方财富的自动登录
- 如果 easytrader 不支持，请使用方式1（同花顺客户端方式）

## 四、使用说明

### 4.1 同花顺客户端方式

1. **安装东方财富客户端**
   - 从东方财富官网下载并安装客户端
   - 确保客户端支持同花顺接口

2. **手动登录客户端**
   - 打开东方财富客户端
   - 使用您的账号和密码登录
   - 保持客户端处于登录状态

3. **配置系统**
   - 在 Web 界面中创建交易配置
   - broker 类型选择 `eastmoney` 或 `dfcf`
   - client_config 中填写 `exe_path`（客户端路径）

4. **启动交易服务**
   - 系统会自动连接已登录的客户端
   - 开始执行自动交易策略

### 4.2 自动登录方式

1. **配置系统**
   - 在 Web 界面中创建交易配置
   - broker 类型选择 `eastmoney` 或 `dfcf`
   - client_config 中填写 `user` 和 `password`

2. **启动交易服务**
   - 系统会自动登录并连接
   - 开始执行自动交易策略

## 五、常见问题

### Q1: 如何确认东方财富是否支持同花顺客户端？

A: 可以查看东方财富官网是否有提供同花顺版本的客户端，或者联系东方财富客服咨询。

### Q2: 使用同花顺方式时，客户端需要一直保持登录吗？

A: 是的，使用同花顺方式时，需要先手动登录客户端，并保持登录状态。程序会连接到已登录的客户端。

### Q3: 自动登录方式不工作怎么办？

A: 
1. 确认 easytrader 是否支持东方财富的自动登录
2. 检查用户名和密码是否正确
3. 尝试使用同花顺客户端方式（方式1）

### Q4: 如何找到客户端的 exe_path？

A: 
- Windows: 通常在 `C:/Program Files/东方财富/` 或安装目录下
- 可以右键点击客户端快捷方式，查看"属性"中的"目标"路径
- 或者使用文件搜索功能查找 `xiadan.exe` 或 `东方财富.exe`

### Q5: 支持哪些东方财富的 broker 类型？

A: 系统支持以下 broker 类型：
- `eastmoney`: 东方财富（标准名称）
- `dfcf`: 东方财富（别名，dfcf 是东方财富的拼音缩写）

### Q6: 配置保存后不生效怎么办？

A: 
1. 检查配置是否已启用（is_enabled = 1）
2. 检查 broker 类型是否正确
3. 检查客户端配置格式是否正确
4. 查看日志文件了解详细错误信息
5. 重启交易服务

## 六、安全注意事项

1. **密码安全**
   - 客户端配置中的密码以明文形式存储在数据库中
   - 建议对数据库进行加密或使用加密字段
   - 不要将配置文件提交到代码仓库

2. **权限控制**
   - 每个用户只能访问和修改自己的配置
   - 确保数据库访问权限设置正确

3. **测试建议**
   - 建议先在测试环境或小额账户中测试
   - 确认配置正确后再用于实盘交易

## 七、技术支持

如果遇到问题，可以：

1. 查看系统日志文件：`joestock/log/stock_trade.log`
2. 检查交易配置是否正确
3. 确认 easytrader 版本是否支持东方财富
4. 参考 easytrader 官方文档

---

**更新时间**: 2024-12-20  
**版本**: v1.0

