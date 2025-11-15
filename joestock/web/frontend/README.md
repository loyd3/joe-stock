# joestock Frontend (Vue 3 + Element Plus + Vite)

## 开发

### 启动开发服务器（支持热加载 HMR）

```bash
cd joestock/web/frontend
npm install
npm run dev
```

开发服务器将在 `http://localhost:9988` 启动，并自动启用**热模块替换（HMR）**功能。

**热加载功能说明：**
- ✅ 修改 Vue 组件、样式文件后，浏览器会自动更新，无需手动刷新
- ✅ 保持应用状态，不会丢失当前页面数据
- ✅ 快速反馈，修改后立即看到效果
- ✅ 支持 CSS、TypeScript、Vue 单文件组件的热更新

**注意事项：**
- Vite 已配置代理到本地 `/joestock/api` 接口（默认 127.0.0.1:8000）
- HMR WebSocket 连接使用 `ws://localhost:9988`
- 如果遇到 HMR 连接问题，请检查防火墙设置

## 构建

```bash
npm run build
```

产物输出至 `joestock/web/static/dist`，在 Python 模板中可通过

```html
<script type="module" src="/static/dist/assets/index.js"></script>
```

方式引用。

## 目录结构

- `src/views`：页面组件，如控制台、数据表、指标等
- `src/layouts`：全局布局/壳组件
- `src/api`：Axios 实例 + API 模块
- `src/stores`：Pinia 状态管理
- `src/router`：Vue Router 配置

如需获取后端菜单数据，可通过 `/joestock/api/menu` API 端点获取，前端代码在 `src/api/modules/dashboard.ts` 中的 `fetchMenuSections` 函数中实现。

