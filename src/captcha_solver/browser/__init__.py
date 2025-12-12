"""浏览器管理模块 - Playwright 集成"""

from .pool import BrowserPool, close_browser_pool, get_browser_pool
from .stealth import apply_stealth, apply_stealth_to_page

__all__ = [
    "BrowserPool",
    "get_browser_pool",
    "close_browser_pool",
    "apply_stealth",
    "apply_stealth_to_page",
]
