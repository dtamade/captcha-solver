"""验证码求解引擎"""

from loguru import logger
from playwright.async_api import Page

from ..ai.base import AIProviderType
from ..browser import get_browser_pool
from ..config import settings
from .base import CaptchaSolver, CaptchaType, SolveResult


class SolverEngine:
    """求解引擎 - 协调浏览器和策略"""

    def __init__(self):
        self._strategies: dict[CaptchaType, CaptchaSolver] = {}

    def register_strategy(self, strategy: CaptchaSolver) -> None:
        """注册求解策略"""
        self._strategies[strategy.captcha_type] = strategy
        logger.info(f"Registered solver strategy: {strategy.captcha_type.value}")

    def get_strategy(self, captcha_type: CaptchaType) -> CaptchaSolver | None:
        """获取指定类型的策略"""
        return self._strategies.get(captcha_type)

    async def solve(
        self,
        captcha_type: CaptchaType,
        website_url: str,
        website_key: str,
        is_invisible: bool = False,
        preferred_ai_provider: AIProviderType | None = None,
    ) -> SolveResult:
        """
        求解验证码
        
        Args:
            captcha_type: 验证码类型
            website_url: 目标网站 URL
            website_key: 网站 site key
            is_invisible: 是否为隐形验证码
            preferred_ai_provider: 首选 AI 提供者
            
        Returns:
            SolveResult: 求解结果
        """
        # 获取策略
        actual_type = captcha_type
        if captcha_type == CaptchaType.RECAPTCHA_V2 and is_invisible:
            actual_type = CaptchaType.RECAPTCHA_V2_INVISIBLE
        
        strategy = self.get_strategy(actual_type)
        if not strategy:
            # 回退到基础类型
            strategy = self.get_strategy(captcha_type)
        
        if not strategy:
            return SolveResult(
                success=False,
                error_code="UNSUPPORTED_TYPE",
                error_desc=f"No strategy for captcha type: {captcha_type.value}",
            )
        
        # 获取浏览器页面
        browser_pool = await get_browser_pool()
        
        async with browser_pool.new_page() as page:
            try:
                # 设置超时
                page.set_default_timeout(settings.task_timeout * 1000)
                
                # 访问目标页面
                logger.info(f"Navigating to {website_url}")
                await page.goto(website_url, wait_until="networkidle")
                
                # 执行求解
                logger.info(f"Starting captcha solve with {strategy.captcha_type.value}")
                result = await strategy.solve(
                    page, website_url, website_key,
                    preferred_ai_provider=preferred_ai_provider,
                )
                
                return result
                
            except Exception as e:
                logger.exception(f"Solver engine error: {e}")
                return SolveResult(
                    success=False,
                    error_code="SOLVER_ERROR",
                    error_desc=str(e),
                )


# 全局引擎实例
_solver_engine: SolverEngine | None = None


async def get_solver_engine() -> SolverEngine:
    """获取全局求解引擎"""
    global _solver_engine
    
    if _solver_engine is None:
        _solver_engine = SolverEngine()
        
        # 注册默认策略
        from .strategies.recaptcha_v2 import RecaptchaV2Solver
        _solver_engine.register_strategy(RecaptchaV2Solver())
    
    return _solver_engine
