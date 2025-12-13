# 部署指南

## 架构概览

```
                    ┌─────────────┐
                    │   Nginx     │  (可选，生产环境)
                    │  :80/:443   │
                    └──────┬──────┘
                           │
                    ┌──────▼──────┐
                    │   API       │  接收请求
                    │   :8000     │  
                    └──────┬──────┘
                           │
              ┌────────────┼────────────┐
              │            │            │
        ┌─────▼─────┐┌─────▼─────┐┌─────▼─────┐
        │  Worker 1 ││  Worker 2 ││  Worker N │  验证码求解
        │ (10 ctx)  ││ (10 ctx)  ││ (10 ctx)  │  每个有浏览器池
        └───────────┘└───────────┘└───────────┘
              │            │            │
              └────────────┼────────────┘
                           │
        ┌──────────────────┼──────────────────┐
        │                  │                  │
   ┌────▼────┐       ┌─────▼─────┐      ┌─────▼─────┐
   │  Redis  │       │ PostgreSQL│      │  Proxies  │
   │  队列   │       │   数据库   │      │  (可选)   │
   └─────────┘       └───────────┘      └───────────┘
```

## 快速启动

### 开发环境

```bash
# 启动所有服务
docker-compose up -d

# 查看日志
docker-compose logs -f

# 停止服务
docker-compose down
```

### 生产环境

```bash
# 1. 配置环境变量
cp deploy/.env.production .env
# 编辑 .env 填入实际值

# 2. 准备 SSL 证书 (文件名必须为 cert.pem 和 key.pem)
mkdir -p deploy/ssl
# 放入 cert.pem (证书) 和 key.pem (私钥)

# 3. 启动 (包含 Nginx)
docker-compose --profile production up -d
```

## 扩展 Worker

```bash
# 启动 5 个 Worker 容器
docker-compose up -d --scale worker=5

# 查看 Worker 状态
docker-compose ps worker
```

**并发能力计算**：
- 每个 Worker: 10 个浏览器上下文
- 5 个 Worker = 50 个并发任务

## 监控 (可选)

```bash
# 启动监控服务 (Prometheus + Grafana)
docker-compose --profile monitoring up -d

# 访问
# Prometheus: http://localhost:9090
# Grafana: http://localhost:3000 (admin/admin)
```

## 代理配置

强烈建议配置代理以避免 Google 限流：

```env
# .env
BROWSER_PROXIES=http://p1:8080,http://user:pass@p2:8080,socks5://p3:1080
```

代理会轮换分配给每个浏览器上下文。

## 资源需求

| 组件 | CPU | 内存 | 说明 |
|------|-----|------|------|
| API | 0.5 核 | 512MB | 轻量级 |
| Worker | 2 核 | 2-4GB | 运行浏览器 |
| Redis | 0.5 核 | 256MB | 任务队列 |
| PostgreSQL | 1 核 | 512MB | 数据库 |

**推荐配置** (3 Worker):
- VPS: 4 核 CPU, 8GB 内存
- 并发: ~30 任务/分钟

## 常见问题

### Worker 启动失败

检查共享内存设置：
```yaml
shm_size: '2gb'  # docker-compose.yml 中
```

### 数据库迁移

```bash
docker-compose exec api alembic upgrade head
```

### 查看实时日志

```bash
# 所有服务
docker-compose logs -f

# 仅 Worker
docker-compose logs -f worker
```
