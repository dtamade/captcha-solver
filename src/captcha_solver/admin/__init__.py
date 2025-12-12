"""管理后台模块 - SQLAdmin 集成"""

from sqladmin import Admin
from sqlalchemy.ext.asyncio import AsyncEngine
from starlette.applications import Starlette

from .views import PaymentAdmin, TaskAdmin, TransactionAdmin, UserAdmin


def setup_admin(app: Starlette, engine: AsyncEngine) -> Admin:
    """初始化 SQLAdmin 并注册视图"""
    admin = Admin(
        app,
        engine,
        title="Captcha Solver Admin",
        base_url="/admin",
    )

    # 注册管理视图
    admin.add_view(UserAdmin)
    admin.add_view(TaskAdmin)
    admin.add_view(TransactionAdmin)
    admin.add_view(PaymentAdmin)

    return admin


__all__ = [
    "setup_admin",
    "UserAdmin",
    "TaskAdmin",
    "TransactionAdmin",
    "PaymentAdmin",
]
