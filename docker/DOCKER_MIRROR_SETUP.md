# Docker 镜像加速器配置指南

## 问题说明

如果遇到以下错误：
```
failed to resolve source metadata for docker.io/library/python:3.11-slim
dial tcp: connectex: A connection attempt failed
```

这通常是因为无法访问 Docker Hub，需要配置镜像加速器。

## 解决方案

### 方案一：配置 Docker 镜像加速器（推荐）

#### Windows (Docker Desktop)

1. 打开 Docker Desktop
2. 点击右上角 **设置** (Settings)
3. 选择 **Docker Engine**
4. 在 JSON 配置中添加以下内容：

```json
{
  "registry-mirrors": [
    "https://docker.mirrors.ustc.edu.cn",
    "https://hub-mirror.c.163.com",
    "https://mirror.baidubce.com"
  ]
}
```

5. 点击 **Apply & Restart** 重启 Docker

#### Linux

1. 创建或编辑 `/etc/docker/daemon.json`：

```bash
sudo mkdir -p /etc/docker
sudo tee /etc/docker/daemon.json <<-'EOF'
{
  "registry-mirrors": [
    "https://docker.mirrors.ustc.edu.cn",
    "https://hub-mirror.c.163.com",
    "https://mirror.baidubce.com"
  ]
}
EOF
```

2. 重启 Docker 服务：

```bash
sudo systemctl daemon-reload
sudo systemctl restart docker
```

#### Mac (Docker Desktop)

1. 打开 Docker Desktop
2. 点击右上角 **设置** (Settings)
3. 选择 **Docker Engine**
4. 在 JSON 配置中添加镜像加速器配置（同 Windows）
5. 点击 **Apply & Restart**

### 方案二：使用国内镜像源构建

如果无法配置镜像加速器，可以修改 Dockerfile 使用国内镜像源。

#### 使用阿里云镜像

修改 Dockerfile 的第一行：

```dockerfile
# 使用阿里云镜像
FROM registry.cn-hangzhou.aliyuncs.com/acs/python:3.11-slim
```

或者使用其他国内镜像：

```dockerfile
# 使用腾讯云镜像
FROM ccr.ccs.tencentyun.com/library/python:3.11-slim

# 或使用网易镜像
FROM hub.c.163.com/library/python:3.11-slim
```

### 方案三：使用代理

如果有可用的代理，可以配置 Docker 使用代理：

#### Windows/Mac (Docker Desktop)

1. 打开 Docker Desktop 设置
2. 选择 **Resources** -> **Proxies**
3. 配置代理服务器

#### Linux

创建 `/etc/systemd/system/docker.service.d/http-proxy.conf`：

```ini
[Service]
Environment="HTTP_PROXY=http://proxy.example.com:8080"
Environment="HTTPS_PROXY=http://proxy.example.com:8080"
Environment="NO_PROXY=localhost,127.0.0.1"
```

然后重启 Docker：

```bash
sudo systemctl daemon-reload
sudo systemctl restart docker
```

## 验证配置

配置完成后，验证是否生效：

```bash
docker info | grep -A 10 "Registry Mirrors"
```

应该能看到配置的镜像地址。

## 常用国内镜像源

| 镜像源 | 地址 |
|--------|------|
| 中科大 | https://docker.mirrors.ustc.edu.cn |
| 网易 | https://hub-mirror.c.163.com |
| 百度云 | https://mirror.baidubce.com |
| 阿里云 | https://registry.cn-hangzhou.aliyuncs.com |
| 腾讯云 | https://mirror.ccs.tencentyun.com |

## 测试连接

测试是否能正常拉取镜像：

```bash
docker pull python:3.11-slim
```

如果成功，说明配置生效。

## 其他解决方案

### 1. 使用预构建的镜像

如果项目有预构建的镜像，可以直接使用：

```bash
docker pull mayanghua/joestock:latest
```

### 2. 离线构建

如果网络环境确实无法访问，可以考虑：
1. 在有网络的环境构建镜像
2. 导出镜像：`docker save -o joestock.tar joestock:latest`
3. 在目标机器导入：`docker load -i joestock.tar`

## 故障排查

### 问题：配置后仍然无法连接

1. **检查配置格式**：确保 JSON 格式正确
2. **重启 Docker**：配置后必须重启 Docker 服务
3. **检查网络**：确保能访问镜像源地址
4. **尝试多个镜像源**：如果某个镜像源失效，尝试其他

### 问题：镜像拉取很慢

1. **使用多个镜像源**：配置多个镜像源，Docker 会自动选择最快的
2. **使用国内镜像仓库**：如阿里云容器镜像服务
3. **使用代理**：如果有稳定的代理，配置代理加速

## 参考链接

- [Docker 官方文档 - 配置镜像加速器](https://docs.docker.com/registry/recipes/mirror/)
- [阿里云容器镜像服务](https://cr.console.aliyun.com/)
- [中科大镜像站](https://mirrors.ustc.edu.cn/)

