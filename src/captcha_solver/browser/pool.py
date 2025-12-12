"""浏览器池管理"""

import asyncio
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from loguru import logger
from playwright.async_api import Browser, BrowserContext, Page, async_playwright

from ..config import settings
from .stealth import apply_stealth


class BrowserPool:
    """浏览器实例池"""

    def __init__(
        self,
        pool_size: int = 3,
        headless: bool = True,
        proxy: str | None = None,
    ):
        self.pool_size = pool_size
        self.headless = headless
        self.proxy = proxy
        
        self._playwright = None
        self._browser: Browser | None = None
        self._contexts: list[BrowserContext] = []
        self._available: asyncio.Queue[BrowserContext] = asyncio.Queue()
        self._lock = asyncio.Lock()
        self._initialized = False

    async def initialize(self) -> None:
        """初始化浏览器池"""
        if self._initialized:
            return
        
        async with self._lock:
            if self._initialized:
                return
            
            logger.info(f"Initializing browser pool (size={self.pool_size})")
            
            self._playwright = await async_playwright().start()
            
            # 启动参数
            launch_args = [
                "--disable-blink-features=AutomationControlled",
                "--disable-infobars",
                "--no-sandbox",
                "--disable-setuid-sandbox",
            ]
            
            # 代理配置
            proxy_config = None
            if self.proxy:
                proxy_config = {"server": self.proxy}
            
            self._browser = await self._playwright.chromium.launch(
                headless=self.headless,
                args=launch_args,
                proxy=proxy_config,
            )
            
            # 创建浏览器上下文池
            for i in range(self.pool_size):
                context = await self._create_context()
                self._contexts.append(context)
                await self._available.put(context)
                logger.debug(f"Created browser context {i + 1}/{self.pool_size}")
            
            self._initialized = True
            logger.info("Browser pool initialized")

    async def _create_context(self) -> BrowserContext:
        """创建新的浏览器上下文"""
        context = await self._browser.new_context(
            viewport={"width": 1920, "height": 1080},
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            ),
            locale="en-US",
            timezone_id="America/New_York",
        )
        
        # 应用隐身脚本
        await apply_stealth(context)
        
        return context

    @asynccontextmanager
    async def acquire(self) -> AsyncGenerator[BrowserContext, None]:
        """获取一个浏览器上下文"""
        if not self._initialized:
            await self.initialize()
        
        context = await self._available.get()
        try:
            yield context
        finally:
            # 清理上下文中的页面
            for page in context.pages:
                try:
                    await page.close()
                except Exception:
                    pass
            
            # 归还上下文
            await self._available.put(context)

    @asynccontextmanager
    async def new_page(self) -> AsyncGenerator[Page, None]:
        """获取一个新页面"""
        async with self.acquire() as context:
            page = await context.new_page()
            try:
                yield page
            finally:
                try:
                    await page.close()
                except Exception:
                    pass

    async def close(self) -> None:
        """关闭浏览器池"""
        if not self._initialized:
            return
        
        logger.info("Closing browser pool")
        
        # 关闭所有上下文
        for context in self._contexts:
            try:
                await context.close()
            except Exception:
                pass
        
        # 关闭浏览器
        if self._browser:
            await self._browser.close()
        
        # 停止 Playwright
        if self._playwright:
            await self._playwright.stop()
        
        self._contexts.clear()
        self._initialized = False
        logger.info("Browser pool closed")


# 全局浏览器池实例
_browser_pool: BrowserPool | None = None


async def get_browser_pool() -> BrowserPool:
    """获取全局浏览器池"""
    global _browser_pool
    
    if _browser_pool is None:
        _browser_pool = BrowserPool(
            pool_size=settings.browser_pool_size,
            headless=settings.browser_headless,
            proxy=settings.browser_proxy,
        )
    
    if not _browser_pool._initialized:
        await _browser_pool.initialize()
    
    return _browser_pool


async def close_browser_pool() -> None:
    """关闭全局浏览器池"""
    global _browser_pool
    
    if _browser_pool is not None:
        await _browser_pool.close()
        _browser_pool = None
