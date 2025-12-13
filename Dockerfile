# ============================================
# Captcha Solver Docker 构建
# ============================================

# 多阶段构建 - 后端服务
FROM python:3.11-slim AS backend-base

# 系统依赖 (Playwright + PocketSphinx)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    # PocketSphinx + pydub 依赖
    libpulse-dev \
    swig \
    ffmpeg \
    # Playwright 依赖
    libnss3 \
    libnspr4 \
    libatk1.0-0 \
    libatk-bridge2.0-0 \
    libcups2 \
    libdrm2 \
    libdbus-1-3 \
    libxkbcommon0 \
    libxcomposite1 \
    libxdamage1 \
    libxfixes3 \
    libxrandr2 \
    libgbm1 \
    libasound2 \
    libpango-1.0-0 \
    libcairo2 \
    libatspi2.0-0 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# 复制项目文件
COPY pyproject.toml README.md ./
COPY src/ ./src/
COPY migrations/ ./migrations/
COPY alembic.ini ./
COPY templates/ ./templates/

# 安装 Python 依赖
RUN pip install --no-cache-dir .

# 安装 Playwright 浏览器
RUN playwright install chromium

# 创建数据目录
RUN mkdir -p /app/data

# 环境变量
ENV PYTHONPATH=/app/src
ENV PYTHONUNBUFFERED=1

# 暴露端口
EXPOSE 8000

# 启动命令
CMD ["uvicorn", "captcha_solver.main:app", "--host", "0.0.0.0", "--port", "8000"]


# Worker 镜像
FROM backend-base AS worker

CMD ["python", "-m", "arq", "captcha_solver.queue.worker.WorkerSettings"]
