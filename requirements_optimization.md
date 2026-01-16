# Requirements.txt 优化说明

## 优化目标
降低依赖解析复杂度，解决 `resolution-too-deep` 错误。

## 优化措施

### 1. 移除可选依赖
- Jupyter/IPython 相关（ipython, ipywidgets, jupyterlab_widgets 等）
- Kubernetes 相关（kubernetes）
- 开发工具（jedi, parso, prompt_toolkit 等）
- 图像处理（opencv-python, onnxruntime）- 如果不需要可以移除

### 2. 移除重复依赖
- `bs4==0.0.2` - beautifulsoup4 已包含
- `HTMLParser==0.0.2` - Python 标准库
- `attr==0.3.2` - attrs 已包含
- `roman-numerals` 和 `roman-numerals-py` - 重复

### 3. 版本约束优化
- 将固定版本（`==`）改为版本范围（`>=,<`）
- 例如：`pandas==2.3.2` → `pandas>=2.3.0,<3.0.0`
- 这样 pip 可以更灵活地解析依赖

### 4. 简化 OpenTelemetry
- 注释掉 OpenTelemetry 相关依赖（如果不需要可观测性功能）
- 如果需要，可以取消注释

### 5. 移除不必要的杂项
- 移除了大量不必要的包（如 `sgmllib3k`, `thread`, `update-checker` 等）

## 使用建议

1. **首次安装**：
   ```bash
   pip install -r requirements.txt
   ```

2. **如果仍有依赖冲突**：
   - 可以尝试使用 `pip-tools` 生成锁定版本：
     ```bash
     pip install pip-tools
     pip-compile requirements.txt
     ```

3. **如果需要可选功能**：
   - 取消注释 OpenTelemetry 相关依赖
   - 根据需要添加其他可选依赖

## 依赖统计

- **优化前**：319 行，大量固定版本
- **优化后**：182 行，使用版本范围
- **减少**：约 43% 的依赖项

## 注意事项

- 如果遇到特定包的版本问题，可以在对应行添加更严格的版本约束
- 建议定期更新依赖版本，保持安全性
- 生产环境建议使用 `pip-tools` 生成锁定版本文件
