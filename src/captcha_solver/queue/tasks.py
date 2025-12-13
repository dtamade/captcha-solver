"""任务队列任务定义"""

from datetime import datetime, UTC
from typing import Any

from arq import ArqRedis
from loguru import logger
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import settings
from ..database import async_session_maker
from ..domain.models import Task, TaskStatus


async def solve_captcha_task(
    ctx: dict[str, Any],
    task_id: str,
) -> dict[str, Any]:
    """
    验证码求解任务
    
    由 arq worker 执行，负责实际的验证码识别工作。
    """
    logger.info(f"Processing task {task_id}")
    
    async with async_session_maker() as session:
        # 获取任务
        result = await session.execute(
            select(Task).where(Task.id == task_id)
        )
        task = result.scalar_one_or_none()
        
        if not task:
            logger.error(f"Task {task_id} not found")
            return {"error": "task_not_found"}
        
        # 更新状态为处理中
        task.status = TaskStatus.PROCESSING
        task.started_at = datetime.now(UTC)
        await session.commit()
        
        try:
            # TODO: 实际的验证码求解逻辑
            # 1. 从浏览器池获取浏览器实例
            # 2. 访问目标网页
            # 3. 触发验证码
            # 4. 截取图片并调用 AI 识别
            # 5. 点击正确答案
            # 6. 获取 g-recaptcha-response token
            
            # 临时: 模拟求解过程
            import asyncio
            await asyncio.sleep(2)  # 模拟处理时间
            
            # 模拟成功
            token = f"mock-token-{task_id[:8]}"
            
            # 更新任务结果
            task.status = TaskStatus.READY
            task.token = token
            task.cost = settings.price_per_task
            task.completed_at = datetime.now(UTC)
            
            # 扣除用户余额
            from ..auth.users import User
            user = await session.get(User, task.user_id)
            if user:
                user.balance -= task.cost
                
                # 记录交易
                from ..domain.models import Transaction, TransactionType
                transaction = Transaction(
                    user_id=user.id,
                    type=TransactionType.DEDUCT,
                    amount=-task.cost,
                    balance_after=user.balance,
                    task_id=task.id,
                    description=f"Task {task.id[:8]}...",
                )
                session.add(transaction)
            
            await session.commit()
            
            logger.info(f"Task {task_id} completed successfully")
            return {"status": "success", "token": token}
            
        except Exception as e:
            logger.exception(f"Task {task_id} failed: {e}")
            
            # 标记任务失败
            task.status = TaskStatus.FAILED
            task.error_code = "CAPTCHA_UNSOLVABLE"
            task.error_desc = str(e)
            task.completed_at = datetime.now(UTC)
            await session.commit()
            
            return {"status": "failed", "error": str(e)}


async def startup(ctx: dict[str, Any]) -> None:
    """Worker 启动时执行"""
    logger.info("arq worker starting...")
    # 可以在这里初始化浏览器池等资源


async def shutdown(ctx: dict[str, Any]) -> None:
    """Worker 关闭时执行"""
    logger.info("arq worker shutting down...")
    # 可以在这里清理资源


# 任务函数列表 (arq 需要)
functions = [
    solve_captcha_task,
]
