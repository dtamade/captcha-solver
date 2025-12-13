"""浏览器池管理

支持代理轮换：每个浏览器上下文可以使用不同的代理
"""

import asyncio
import random
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import AsyncGenerator

from loguru import logger
from playwright.async_api import Browser, BrowserContext, Page, async_playwright

from ..config import settings
from .stealth import apply_stealth


@dataclass
class ProxyConfig:
    """代理配置"""
    server: str  # 格式: http://host:port 或 socks5://host:port
    username: str | None = None
    password: str | None = None
    
    def to_playwright(self) -> dict:
        """转换为 Playwright 代理配置格式"""
        config = {"server": self.server}
        if self.username:
            config["username"] = self.username
        if self.password:
            config["password"] = self.password
        return config
    
    @classmethod
    def parse(cls, proxy_str: str) -> "ProxyConfig":
        """
        解析代理字符串
        
        支持格式:
        - http://host:port
        - http://user:pass@host:port
        - socks5://host:port
        - socks5://user:pass@host:port
        """
        # 简单解析：检查是否有认证信息
        if "@" in proxy_str:
            # 有认证: protocol://user:pass@host:port
            protocol_part, rest = proxy_str.split("://", 1)
            auth_part, host_part = rest.rsplit("@", 1)
            if ":" in auth_part:
                username, password = auth_part.split(":", 1)
            else:
                username, password = auth_part, None
            server = f"{protocol_part}://{host_part}"
            return cls(server=server, username=username, password=password)
        else:
            # 无认证
            return cls(server=proxy_str)


class BrowserPool:
    """
    浏览器实例池
    
    支持代理轮换：如果配置了代理列表，每个上下文会随机选择一个代理
    """

    def __init__(
        self,
        pool_size: int = 3,
        headless: bool = True,
        proxy: str | None = None,
        proxies: list[str] | None = None,
    ):
        self.pool_size = pool_size
        self.headless = headless
        
        # 代理配置：支持单个代理或代理列表
        self._proxies: list[ProxyConfig] = []
        if proxies:
            # 代理列表（优先）
            self._proxies = [ProxyConfig.parse(p) for p in proxies]
            logger.info(f"Loaded {len(self._proxies)} proxies for rotation")
        elif proxy:
            # 单个代理（兼容旧配置）
            self._proxies = [ProxyConfig.parse(proxy)]
        
        self._proxy_index = 0  # 轮询索引
        
        self._playwright = None
        self._browser: Browser | None = None
        self._contexts: list[BrowserContext] = []
        self._context_proxies: dict[BrowserContext, ProxyConfig | None] = {}  # 记录每个上下文的代理
        self._available: asyncio.Queue[BrowserContext] = asyncio.Queue()
        self._lock = asyncio.Lock()
        self._initialized = False

    def _get_next_proxy(self) -> ProxyConfig | None:
        """获取下一个代理（轮询方式）"""
        if not self._proxies:
            return None
        proxy = self._proxies[self._proxy_index % len(self._proxies)]
        self._proxy_index += 1
        return proxy
    
    def _get_random_proxy(self) -> ProxyConfig | None:
        """随机获取一个代理"""
        if not self._proxies:
            return None
        return random.choice(self._proxies)

    async def initialize(self) -> None:
        """初始化浏览器池"""
        if self._initialized:
            return
        
        async with self._lock:
            if self._initialized:
                return
            
            proxy_info = f", proxies={len(self._proxies)}" if self._proxies else ""
            logger.info(f"Initializing browser pool (size={self.pool_size}{proxy_info})")
            
            self._playwright = await async_playwright().start()
            
            # 启动参数
            launch_args = [
                "--disable-blink-features=AutomationControlled",
                "--disable-infobars",
                "--no-sandbox",
                "--disable-setuid-sandbox",
            ]
            
            # 注意：不在浏览器级别设置代理，而是在上下文级别设置
            # 这样每个上下文可以使用不同的代理
            self._browser = await self._playwright.chromium.launch(
                headless=self.headless,
                args=launch_args,
            )
            
            # 创建浏览器上下文池，每个上下文分配一个代理
            for i in range(self.pool_size):
                proxy = self._get_next_proxy()
                context = await self._create_context(proxy)
                self._contexts.append(context)
                self._context_proxies[context] = proxy
                await self._available.put(context)
                
                proxy_str = proxy.server if proxy else "direct"
                logger.debug(f"Created browser context {i + 1}/{self.pool_size} (proxy: {proxy_str})")
            
            self._initialized = True
            logger.info("Browser pool initialized")

    async def _create_context(self, proxy: ProxyConfig | None = None) -> BrowserContext:
        """创建新的浏览器上下文"""
        context_options = {
            "viewport": {"width": 1920, "height": 1080},
            "user_agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            ),
            "locale": "en-US",
            "timezone_id": "America/New_York",
            "extra_http_headers": {
                "Accept-Language": "en-US,en;q=0.9",
            },
            "ignore_https_errors": True,  # 忽略 HTTPS 证书错误 (代理可能导致证书问题)
        }
        
        # 添加代理配置
        if proxy:
            context_options["proxy"] = proxy.to_playwright()
        
        context = await self._browser.new_context(**context_options)
        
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
        self._context_proxies.clear()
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
            proxies=settings.proxy_list,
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
