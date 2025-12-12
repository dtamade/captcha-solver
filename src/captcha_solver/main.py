"""FastAPI 应用入口"""

from contextlib import asynccontextmanager
from collections.abc import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

from .config import settings
from .database import create_db_and_tables


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """应用生命周期管理"""
    # 启动时
    logger.info("Starting captcha-solver service...")
    await create_db_and_tables()
    logger.info("Database initialized")
    
    yield
    
    # 关闭时
    logger.info("Shutting down captcha-solver service...")


app = FastAPI(
    title="Captcha Solver API",
    description="reCAPTCHA v2 自动识别服务",
    version="2.0.0",
    lifespan=lifespan,
    docs_url="/docs" if settings.debug else None,
    redoc_url="/redoc" if settings.debug else None,
)

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health_check() -> dict:
    """健康检查端点"""
    return {"status": "ok", "version": "2.0.0"}


# TODO: 后续阶段添加路由
# - /api/v1/... (业务 API)
# - /admin/... (管理后台)
# - /auth/... (用户认证)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "captcha_solver.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug,
    )
