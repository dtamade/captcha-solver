# Captcha Solver

reCAPTCHA v2 自动识别服务 (Python 重构版)

## 快速开始

### 安装依赖

```bash
# 创建虚拟环境
python -m venv .venv

# 激活虚拟环境
# Windows:
.venv\Scripts\activate
# Linux/Mac:
source .venv/bin/activate

# 安装依赖
pip install -e ".[dev]"

# 安装 Playwright 浏览器
playwright install chromium
```

### 配置

```bash
# 复制环境变量模板
cp .env.example .env

# 编辑 .env 文件配置你的环境
```

### 运行

```bash
# 开发模式
uvicorn captcha_solver.main:app --reload

# 或
python -m captcha_solver.main
```

服务将在 http://localhost:8000 启动

## 项目结构

```
src/captcha_solver/
├── auth/          # 用户认证 (FastAPI-Users)
├── admin/         # 管理后台 (SQLAdmin)
├── api/           # 业务 API
├── domain/        # 领域模型
├── services/      # 业务服务
├── solver/        # 验证码求解引擎
├── ai/            # AI 集成
├── browser/       # 浏览器管理 (Playwright)
└── queue/         # 任务队列 (arq)
```

## 技术栈

- **Web 框架**: FastAPI
- **用户认证**: FastAPI-Users
- **管理后台**: SQLAdmin
- **数据库**: SQLAlchemy (SQLite/PostgreSQL)
- **任务队列**: arq + Redis
- **浏览器**: Playwright
- **AI**: OpenAI / Claude / SAM2
