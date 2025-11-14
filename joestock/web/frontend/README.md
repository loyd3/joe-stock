# joestock Frontend (Vue 3 + Element Plus + Vite)

## 开发

```bash
cd joestock/web/frontend
npm install
npm run dev -- --host
```

Vite 已配置代理到本地 `/joestock` 接口（默认 127.0.0.1:8000）。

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

如需注入后端菜单、用户信息，可继续扩展 `window.__INSTOCK_LEFT_MENU__` 等全局变量并在 `src/api/modules` 中消费。

