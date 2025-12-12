"""任务队列模块 - arq 集成"""

from arq import create_pool
from arq.connections import ArqRedis

from .worker import redis_settings
from .tasks import solve_captcha_task


async def get_redis_pool() -> ArqRedis:
    """获取 Redis 连接池"""
    return await create_pool(redis_settings)


async def enqueue_task(task_id: str) -> None:
    """将任务加入队列"""
    pool = await get_redis_pool()
    await pool.enqueue_job("solve_captcha_task", task_id)
    await pool.close()


__all__ = [
    "get_redis_pool",
    "enqueue_task",
    "solve_captcha_task",
    "redis_settings",
]
