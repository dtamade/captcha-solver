"""API 路由注册"""

from fastapi import APIRouter

from .handlers import balance, legacy, payment, task, user

# 主 API 路由 (JSON 格式)
api_router = APIRouter()

# 任务相关
api_router.include_router(task.router, tags=["task"])

# 余额相关
api_router.include_router(balance.router, tags=["balance"])

# 用户业务 API
user_router = APIRouter()
user_router.include_router(user.router, tags=["user"])

# 充值 API
payment_router = APIRouter()
payment_router.include_router(payment.router, tags=["payment"])

# 2captcha 兼容 API
legacy_router = APIRouter()
legacy_router.include_router(legacy.router, tags=["legacy"])
