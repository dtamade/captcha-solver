"""任务队列任务定义"""

from datetime import datetime, timezone
from typing import Any, Optional

from arq import ArqRedis
from loguru import logger
from sqlalchemy import select

from ..config import settings
from ..database import async_session_maker
from ..domain.models import Task, TaskStatus, TaskType, Transaction, TransactionType
from ..auth.users import User  # 必须导入以确保 SQLAlchemy 关系映射正常工作
from ..browser.pool import BrowserPool
from ..solver.strategies.recaptcha_v2 import RecaptchaV2Solver
from ..asr.local_asr import transcribe_whisper_local

# 全局浏览器池
_browser_pool: Optional[BrowserPool] = None


async def solve_captcha_task(
    ctx: dict[str, Any],
    task_id: str,
) -> dict[str, Any]:
    """
    验证码求解任务
    
    由 arq worker 执行，负责实际的验证码识别工作。
    """
    global _browser_pool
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
        task.started_at = datetime.now(timezone.utc).replace(tzinfo=None)
        await session.commit()
        
        try:
            # 获取浏览器页面
            if not _browser_pool:
                raise RuntimeError("Browser pool not initialized")
            
            async with _browser_pool.new_page() as page:
                # 根据任务类型选择 solver
                if task.type in (TaskType.RECAPTCHA_V2, TaskType.RECAPTCHA_V2_INVISIBLE):
                    solver = RecaptchaV2Solver(
                        mode="audio",
                        transcribe=transcribe_whisper_local,
                        language="en",
                    )
                else:
                    raise ValueError(f"Unsupported task type: {task.type}")
                
                # 根据模式选择求解方式
                if task.website_domain:
                    # Sitekey 模式：solver 会自动导航并注入 HTML
                    logger.info(f"Using sitekey mode: domain={task.website_domain}, enterprise={task.is_enterprise}")
                    solve_result = await solver.solve(
                        page=page,
                        website_key=task.website_key,
                        website_domain=task.website_domain,
                        is_enterprise=task.is_enterprise,
                    )
                else:
                    # URL 模式：访问实际网站
                    logger.info(f"Using URL mode: {task.website_url}")
                    await page.goto(task.website_url, wait_until="networkidle", timeout=60000)
                    solve_result = await solver.solve(
                        page=page,
                        website_url=task.website_url,
                        website_key=task.website_key,
                    )
                
                if solve_result.success and solve_result.token:
                    # 成功
                    task.status = TaskStatus.READY
                    task.token = solve_result.token
                    task.cost = settings.price_per_task
                    task.completed_at = datetime.now(timezone.utc).replace(tzinfo=None)
                    
                    # 扣除用户余额
                    user = await session.get(User, task.user_id)
                    if user:
                        user.balance -= task.cost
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
                    return {"status": "success", "token": solve_result.token}
                else:
                    # 失败
                    task.status = TaskStatus.FAILED
                    task.error_code = solve_result.error_code or "CAPTCHA_UNSOLVABLE"
                    task.error_desc = solve_result.error_desc or "Failed to solve captcha"
                    task.completed_at = datetime.now(timezone.utc).replace(tzinfo=None)
                    await session.commit()
                    
                    logger.warning(f"Task {task_id} failed: {task.error_code}")
                    return {"status": "failed", "error": task.error_code}
                    
        except Exception as e:
            logger.exception(f"Task {task_id} failed: {e}")
            
            # 标记任务失败
            task.status = TaskStatus.FAILED
            task.error_code = "CAPTCHA_UNSOLVABLE"
            task.error_desc = str(e)
            task.completed_at = datetime.now(timezone.utc).replace(tzinfo=None)
            await session.commit()
            
            return {"status": "failed", "error": str(e)}


async def startup(ctx: dict[str, Any]) -> None:
    """Worker 启动时执行"""
    global _browser_pool
    logger.info("arq worker starting...")
    
    # 初始化浏览器池（支持代理轮换）
    _browser_pool = BrowserPool(
        pool_size=settings.browser_pool_size,
        headless=settings.browser_headless,
        proxy=settings.browser_proxy,  # 单个代理（兼容）
        proxies=settings.proxy_list,   # 代理列表（优先）
    )
    await _browser_pool.initialize()
    
    proxy_info = f", proxies={len(settings.proxy_list)}" if settings.proxy_list else ""
    logger.info(f"Browser pool initialized (size={settings.browser_pool_size}{proxy_info})")


async def shutdown(ctx: dict[str, Any]) -> None:
    """Worker 关闭时执行"""
    global _browser_pool
    logger.info("arq worker shutting down...")
    
    # 关闭浏览器池
    if _browser_pool:
        await _browser_pool.close()
        _browser_pool = None
        logger.info("Browser pool closed")


# 任务函数列表 (arq 需要)
functions = [
    solve_captcha_task,
]
