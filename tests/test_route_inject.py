# -*- coding: utf-8 -*-
"""
测试在导航过程中直接注入 HTML（使用 page.route）

运行:
    python tests/test_route_inject.py
"""

import asyncio
import sys
sys.path.insert(0, "src")

from loguru import logger
from playwright.async_api import async_playwright

from captcha_solver.config import settings


SITEKEY = "6Le-wvkSAAAAAPBMRTvw0Q4Muexq9bi0DJwx_mJ-"
DOMAIN = "https://www.google.com"


def build_html(sitekey: str) -> str:
    return f'''<!DOCTYPE html>
<html>
<head>
    <title>reCAPTCHA</title>
    <script src="https://www.google.com/recaptcha/api.js" async defer></script>
</head>
<body>
    <div class="g-recaptcha" data-sitekey="{sitekey}"></div>
</body>
</html>'''


async def test_route_inject():
    """测试 route 拦截方式"""
    logger.info("Testing route-based injection...")
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        context = await browser.new_context(
            viewport={"width": 1280, "height": 720},
            ignore_https_errors=True,
        )
        page = await context.new_page()
        
        html = build_html(SITEKEY)
        
        # 方案1: 只拦截主文档请求
        async def handle_route(route):
            req = route.request
            # 只拦截导航到我们测试 URL 的主文档请求
            if req.resource_type == "document" and "/captcha-test" in req.url:
                logger.info(f"Intercepting: {req.url}")
                await route.fulfill(
                    status=200,
                    content_type="text/html; charset=utf-8",
                    body=html,
                )
            else:
                await route.continue_()
        
        await page.route("**/*", handle_route)
        
        # 导航到一个不存在的路径（会被拦截）
        test_url = f"{DOMAIN}/captcha-test"
        logger.info(f"Navigating to {test_url}")
        
        try:
            await page.goto(test_url, wait_until="networkidle", timeout=30000)
        except Exception as e:
            logger.warning(f"Navigation warning: {e}")
        
        # 等待 reCAPTCHA 加载
        await asyncio.sleep(3)
        
        # 检查 checkbox
        checkbox_found = False
        for frame in page.frames:
            if "recaptcha" in frame.url and "anchor" in frame.url:
                checkbox_found = True
                logger.info(f"✅ Checkbox frame found: {frame.url[:80]}...")
                break
        
        if not checkbox_found:
            logger.error("❌ Checkbox frame not found")
            await asyncio.sleep(5)
            await browser.close()
            return False
        
        # 尝试点击 checkbox
        checkbox_frame = page.frame_locator("iframe[src*='anchor']")
        checkbox = checkbox_frame.locator("#recaptcha-anchor")
        
        logger.info("Clicking checkbox...")
        await checkbox.click()
        await asyncio.sleep(2)
        
        # 检查 challenge frame (bframe)
        bframe_found = False
        for frame in page.frames:
            if "recaptcha" in frame.url and "bframe" in frame.url:
                bframe_found = True
                logger.info(f"✅ Challenge frame found: {frame.url[:80]}...")
                break
        
        if not bframe_found:
            logger.error("❌ Challenge frame (bframe) not found!")
            # 保持浏览器打开一会儿以便调试
            await asyncio.sleep(10)
        else:
            logger.info("✅ Route injection works!")
        
        await browser.close()
        return bframe_found


async def main():
    result = await test_route_inject()
    if result:
        logger.info("\n✅ Route injection is viable!")
    else:
        logger.error("\n❌ Route injection failed - must use set_content after navigation")


if __name__ == "__main__":
    asyncio.run(main())
