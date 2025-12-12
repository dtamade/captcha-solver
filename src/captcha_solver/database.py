"""数据库连接模块 - 异步 SQLAlchemy 配置"""

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from .config import settings


class Base(DeclarativeBase):
    """SQLAlchemy 声明式基类"""

    pass


# 创建异步引擎
engine = create_async_engine(
    settings.database_url,
    echo=settings.debug,
    # SQLite 特殊配置
    connect_args={"check_same_thread": False} if settings.is_sqlite else {},
)

# 创建异步会话工厂
async_session_maker = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def create_db_and_tables() -> None:
    """创建数据库表"""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def get_async_session() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI 依赖注入 - 获取数据库会话"""
    async with async_session_maker() as session:
        try:
            yield session
        finally:
            await session.close()


# 导入所有模型以便 Alembic 能够检测到
def import_models() -> None:
    """Import all models for Alembic autogenerate."""
    from .auth.users import User  # noqa: F401
    from .domain.models import Task, Transaction, Payment  # noqa: F401
