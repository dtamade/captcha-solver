"""arq Worker 配置"""

from arq.connections import RedisSettings

from ..config import settings
from .tasks import functions, shutdown, startup


def get_redis_settings() -> RedisSettings:
    """从配置获取 Redis 连接设置"""
    # 解析 redis://localhost:6379 格式
    url = settings.redis_url
    
    # 简单解析 (生产环境应使用更完善的解析)
    if url.startswith("redis://"):
        url = url[8:]  # 移除 redis://
    
    host = "localhost"
    port = 6379
    database = 0
    
    if "/" in url:
        url, db_str = url.rsplit("/", 1)
        database = int(db_str) if db_str else 0
    
    if ":" in url:
        host, port_str = url.rsplit(":", 1)
        port = int(port_str)
    else:
        host = url
    
    return RedisSettings(
        host=host,
        port=port,
        database=database,
        conn_timeout=30,
        conn_retries=5,
        conn_retry_delay=1,
    )


class WorkerSettings:
    """arq Worker 设置类"""
    
    # 任务函数
    functions = functions
    
    # 启动/关闭钩子
    on_startup = startup
    on_shutdown = shutdown
    
    # Redis 设置
    redis_settings = get_redis_settings()
    
    # Worker 配置
    max_jobs = 10  # 最大并发任务数
    job_timeout = 300  # 任务超时时间 (秒)
    keep_result = 3600  # 结果保留时间 (秒)
    poll_delay = 0.5  # 轮询间隔 (秒)


# 便捷访问
redis_settings = get_redis_settings()
