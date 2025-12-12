"""用户 Schema - 请求与响应模式"""

import uuid
from datetime import datetime

from fastapi_users import schemas
from pydantic import EmailStr


class UserRead(schemas.BaseUser[uuid.UUID]):
    """用户读取 Schema - 包含自定义字段"""

    api_key: str | None = None
    balance: float = 0.0
    referral_code: str | None = None
    referred_by: int | None = None
    created_at: datetime | None = None
    last_login_at: datetime | None = None


class UserCreate(schemas.BaseUserCreate):
    """用户创建 Schema"""

    pass  # 只需 email 和 password


class UserUpdate(schemas.BaseUserUpdate):
    """用户更新 Schema"""

    pass  # 继承基础更新字段
