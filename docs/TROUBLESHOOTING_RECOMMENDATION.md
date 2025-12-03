# 智能选股问题排查指南

## 常见问题

### 1. "生成推荐失败" 错误

#### 可能原因：
1. **数据库中没有股票数据**
   - 检查 `cn_stock_spot` 表是否有数据
   - 检查选择的日期是否有数据

2. **API路由未注册**
   - 确认模块已正确注册到 `joestock/web/modules/loader.py`
   - 检查路由 `/joestock/api/stock/recommendation` 是否正确

3. **数据格式不匹配**
   - 检查数据库字段名是否匹配
   - 检查SQL查询返回的字段名

#### 排查步骤：

1. **检查后端日志**
   ```bash
   # 查看后端日志，查找错误信息
   # 日志中会显示：
   # - 收到的请求参数
   # - 获取到的数据数量
   # - 错误详情
   ```

2. **检查数据库**
   ```sql
   -- 检查是否有股票数据
   SELECT COUNT(*) FROM cn_stock_spot;
   
   -- 检查最新日期
   SELECT MAX(date) FROM cn_stock_spot;
   
   -- 检查A股数据
   SELECT COUNT(*) FROM cn_stock_spot 
   WHERE (code LIKE '6%' OR code LIKE '0%' OR code LIKE '3%');
   ```

3. **检查前端控制台**
   - 打开浏览器开发者工具 (F12)
   - 查看 Console 标签页的错误信息
   - 查看 Network 标签页的API请求和响应

4. **测试API接口**
   ```bash
   # 使用curl测试API
   curl -X POST http://localhost:8888/joestock/api/stock/recommendation \
     -H "Content-Type: application/json" \
     -d '{
       "filters": {
         "marketType": "A股"
       },
       "minScore": 60,
       "maxRecommendations": 10
     }'
   ```

### 2. "未找到股票数据" 错误

#### 解决方案：
1. **检查日期设置**
   - 如果不指定日期，系统会使用最新日期
   - 确保数据库中有该日期的数据

2. **检查市场类型**
   - A股：代码以6、0、3开头
   - 确保筛选条件正确

3. **手动指定日期**
   - 在前端选择有数据的日期
   - 或使用SQL查询确认有数据的日期

### 3. 推荐结果为空

#### 可能原因：
1. **评分阈值过高**
   - 降低 `minScore` 参数（默认60）
   - 尝试设置为50或更低

2. **推荐类型过滤过严**
   - 检查 `recommendationTypes` 设置
   - 尝试包含更多类型：['strong_buy', 'buy', 'hold']

3. **数据质量问题**
   - 检查股票数据是否完整
   - 检查技术指标数据是否存在

### 4. 前端响应处理错误

#### 问题：
- http.ts的响应拦截器返回 `response.data`
- 前端代码应该直接访问 `response` 而不是 `response.data`

#### 已修复：
- 前端代码已更新为正确的响应处理方式

## 调试技巧

### 1. 启用详细日志

在后端Handler中添加日志：
```python
logging.info(f"收到推荐请求: {json.dumps(data, ensure_ascii=False)}")
logging.info(f"获取到 {len(stocks_data)} 条股票数据")
logging.info(f"生成推荐完成，共 {len(recommendations)} 条推荐")
```

### 2. 检查数据流

1. **检查SQL查询结果**
   ```python
   # 在 _get_stocks_data 中添加
   logging.info(f"SQL查询结果: {len(rows)} 条")
   if rows:
       logging.info(f"第一条数据示例: {rows[0]}")
   ```

2. **检查评分计算**
   ```python
   # 在 calculate_stock_score 中添加
   logger.info(f"股票 {code} 评分: 总分={total_score}, 基本面={fundamental_score}")
   ```

### 3. 前端调试

1. **查看API响应**
   ```javascript
   // 在 generateRecommendations 中添加
   console.log('API响应:', response);
   console.log('推荐数据:', recommendations.value);
   ```

2. **检查网络请求**
   - 打开浏览器开发者工具
   - Network 标签页
   - 找到 `/api/stock/recommendation` 请求
   - 查看 Request 和 Response

## 快速修复

如果遇到问题，可以尝试：

1. **重启服务**
   ```bash
   # 重启后端服务
   python main.py
   ```

2. **清除浏览器缓存**
   - 按 Ctrl+Shift+Delete
   - 清除缓存和Cookie
   - 刷新页面

3. **检查依赖**
   ```bash
   # 确保所有依赖已安装
   pip install -r requirements.txt
   ```

4. **验证模块导入**
   ```python
   # 测试导入
   from joestock.core.stock_recommendation import StockRecommendationService
   service = StockRecommendationService()
   print("导入成功")
   ```

## 联系支持

如果问题仍然存在，请提供：
1. 后端日志（完整的错误堆栈）
2. 前端控制台错误信息
3. 网络请求的Request和Response
4. 数据库查询结果

