"""FastAPI 应用入口"""

from contextlib import asynccontextmanager
from collections.abc import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

from .config import settings
from .database import create_db_and_tables, engine
from .admin import setup_admin
from .auth import (
    UserCreate,
    UserRead,
    UserUpdate,
    auth_backend,
    fastapi_users,
)
from .api.router import api_router, legacy_router, payment_router, user_router
from .api.deps import close_arq_redis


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
    await close_arq_redis()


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


# ===== 认证路由 (FastAPI-Users 提供) =====

# JWT 登录/登出
app.include_router(
    fastapi_users.get_auth_router(auth_backend),
    prefix="/auth/jwt",
    tags=["auth"],
)

# 注册
app.include_router(
    fastapi_users.get_register_router(UserRead, UserCreate),
    prefix="/auth",
    tags=["auth"],
)

# 密码重置
app.include_router(
    fastapi_users.get_reset_password_router(),
    prefix="/auth",
    tags=["auth"],
)

# 邮箱验证
app.include_router(
    fastapi_users.get_verify_router(UserRead),
    prefix="/auth",
    tags=["auth"],
)

# 用户信息 (/users/me)
app.include_router(
    fastapi_users.get_users_router(UserRead, UserUpdate),
    prefix="/users",
    tags=["users"],
)


# ===== 管理后台 (SQLAdmin) =====
setup_admin(app, engine)


# ===== 业务 API =====

# 主 API (createTask, getTaskResult, getBalance, reportIncorrect)
app.include_router(api_router, prefix="/api", tags=["api"])

# 用户业务 API (api-key, stats, transactions)
app.include_router(user_router, prefix="/user", tags=["user"])

# 充值 API
app.include_router(payment_router, prefix="/payment", tags=["payment"])

# 2captcha 兼容 API (in.php, res.php)
app.include_router(legacy_router, tags=["legacy"])


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "captcha_solver.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug,
    )
