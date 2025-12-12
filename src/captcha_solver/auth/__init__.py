"""用户认证模块 - FastAPI-Users 集成"""

import uuid

from fastapi_users import FastAPIUsers

from .backend import auth_backend
from .schemas import UserCreate, UserRead, UserUpdate
from .users import User, get_user_manager

# FastAPIUsers 实例
fastapi_users = FastAPIUsers[User, uuid.UUID](
    get_user_manager,
    [auth_backend],
)

# 便捷依赖注入
current_active_user = fastapi_users.current_user(active=True)
current_superuser = fastapi_users.current_user(active=True, superuser=True)

__all__ = [
    "User",
    "UserCreate",
    "UserRead",
    "UserUpdate",
    "fastapi_users",
    "auth_backend",
    "current_active_user",
    "current_superuser",
    "get_user_manager",
]
