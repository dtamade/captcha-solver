"""应用配置模块 - 使用 Pydantic Settings 管理配置"""

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """应用配置 - 从环境变量或 .env 文件加载"""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # 应用配置
    secret_key: str = "change-me-in-production"
    debug: bool = False

    # 数据库配置
    database_url: str = "sqlite+aiosqlite:///./data/captcha_solver.db"

    # Redis 配置
    redis_url: str = "redis://localhost:6379"

    # 浏览器配置
    browser_pool_size: int = 10  # 与 worker max_jobs 保持一致
    browser_headless: bool = True
    browser_proxy: str | None = None  # 单个代理（兼容旧配置）
    browser_proxies: str | None = None  # 代理列表，用逗号分隔，如: http://p1:8080,http://p2:8080
    
    @property
    def proxy_list(self) -> list[str] | None:
        """获取代理列表"""
        if self.browser_proxies:
            return [p.strip() for p in self.browser_proxies.split(",") if p.strip()]
        return None

    # AI 配置
    sam3_enabled: bool = True  # SAM3 默认启用（使用 Meta 在线 API）
    sam3_verify_ssl: bool = True
    sam3_proxy: str | None = None
    openai_api_key: str | None = None
    claude_api_key: str | None = None

    # 定价配置
    price_per_1000: float = 2.99

    # 任务配置
    task_timeout: int = 120

    # 邮件配置
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_user: str | None = None
    smtp_password: str | None = None
    smtp_from: str = "noreply@example.com"

    # 支付配置
    stripe_api_key: str | None = None
    stripe_webhook_secret: str | None = None

    @property
    def is_sqlite(self) -> bool:
        """判断是否使用 SQLite"""
        return self.database_url.startswith("sqlite")

    @property
    def price_per_task(self) -> float:
        """每个任务的价格"""
        return self.price_per_1000 / 1000


@lru_cache
def get_settings() -> Settings:
    """获取配置单例"""
    return Settings()


# 便捷访问
settings = get_settings()
