# -*- coding: utf-8 -*-
"""
测试通过 sitekey 直接求解 reCAPTCHA（不访问用户网站）

原理：
1. 先导航到 sitekey 对应的域名（建立 origin）
2. 用 page.set_content() 注入包含 reCAPTCHA 的 HTML
3. 正常求解获取 token

运行:
    python tests/test_sitekey_solve.py
"""

import asyncio
import sys
sys.path.insert(0, "src")

from loguru import logger
from playwright.async_api import async_playwright

from captcha_solver.solver.strategies.recaptcha_v2 import RecaptchaV2Solver
from captcha_solver.asr.local_asr import transcribe_pocketsphinx
from captcha_solver.config import settings


# Warp.dev reCAPTCHA Enterprise sitekey
DEMO_SITEKEY = "6LcvTvIrAAAAAHL4wXYzCrswlQl-Fjp9hf1DzuZO"
DEMO_DOMAIN = "https://app.warp.dev"
TEST_RUNS = 3  # 连续测试次数


def build_recaptcha_html(sitekey: str, enterprise: bool = False) -> str:
    """构造包含 reCAPTCHA 的最小 HTML"""
    # Enterprise 版本使用 recaptcha.net
    if enterprise:
        script_url = "https://www.recaptcha.net/recaptcha/enterprise.js"
    else:
        script_url = "https://www.google.com/recaptcha/api.js"
    
    return f'''<!DOCTYPE html>
<html>
<head>
    <title>reCAPTCHA Test</title>
    <script src="{script_url}" async defer></script>
</head>
<body>
    <h1>reCAPTCHA Sitekey Test</h1>
    <form id="test-form">
        <div class="g-recaptcha" data-sitekey="{sitekey}"></div>
        <br>
        <button type="submit">Submit</button>
    </form>
</body>
</html>'''


async def test_sitekey_solve(run_number: int) -> bool:
    """
    使用 sitekey 求解 reCAPTCHA
    
    方法: 先导航到域名建立 origin，然后注入 HTML
    """
    logger.info(f"\n{'='*60}")
    logger.info(f" Run {run_number}/{TEST_RUNS}")
    logger.info(f"{'='*60}")
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=settings.browser_headless,
            args=["--disable-blink-features=AutomationControlled"],
        )
        
        context = await browser.new_context(
            viewport={"width": 1280, "height": 720},
            ignore_https_errors=True,
        )
        
        page = await context.new_page()
        
        try:
            # Step 1: 导航到目标域名（设置 origin）
            logger.info(f"Navigating to {DEMO_DOMAIN}")
            await page.goto(DEMO_DOMAIN, wait_until="domcontentloaded", timeout=30000)
            
            # Step 2: 注入我们的 HTML (Warp 使用 Enterprise 版本)
            html = build_recaptcha_html(DEMO_SITEKEY, enterprise=True)
            logger.info("Setting custom HTML content...")
            await page.set_content(html, wait_until="networkidle")
            
            # Step 3: 等待 reCAPTCHA 加载
            await asyncio.sleep(2)
            
            # 检查 reCAPTCHA 是否出现
            checkbox_frame = None
            for frame in page.frames:
                if "recaptcha" in frame.url and "anchor" in frame.url:
                    checkbox_frame = frame
                    break
            
            if not checkbox_frame:
                logger.error(f"❌ Run {run_number}: reCAPTCHA checkbox not found")
                return False
            
            logger.info("✅ reCAPTCHA checkbox found!")
            
            # Step 4: 尝试求解（使用新的 sitekey 模式 API）
            solver = RecaptchaV2Solver(
                mode="audio",
                transcribe=transcribe_pocketsphinx,
                language="en",
            )
            
            result = await solver.solve(
                page=page,
                website_key=DEMO_SITEKEY,
                website_domain=DEMO_DOMAIN,
                is_enterprise=True,  # Warp 使用 Enterprise 版本
            )
            
            if result.success:
                logger.info(f"✅ Run {run_number}: SUCCESS - Token: {result.token[:50]}...")
                return True
            else:
                logger.error(f"❌ Run {run_number}: FAILED - {result.error_code}")
                return False
                
        except Exception as e:
            logger.exception(f"❌ Run {run_number}: ERROR - {e}")
            return False
        finally:
            await browser.close()


async def main():
    """运行多次连续测试"""
    logger.info("\n" + "=" * 60)
    logger.info(" Sitekey-based reCAPTCHA Solving Test")
    logger.info(f" Sitekey: {DEMO_SITEKEY}")
    logger.info(f" Domain: {DEMO_DOMAIN}")
    logger.info(f" Runs: {TEST_RUNS}")
    logger.info("=" * 60)
    
    results = []
    
    for i in range(1, TEST_RUNS + 1):
        success = await test_sitekey_solve(i)
        results.append(success)
        
        # 运行间短暂暂停
        if i < TEST_RUNS:
            await asyncio.sleep(2)
    
    # 汇总结果
    success_count = sum(results)
    logger.info("\n" + "=" * 60)
    logger.info(" SUMMARY")
    logger.info("=" * 60)
    for i, success in enumerate(results, 1):
        status = "✅ SUCCESS" if success else "❌ FAILED"
        logger.info(f"Run {i}: {status}")
    
    logger.info(f"\nTotal: {success_count}/{TEST_RUNS} ({success_count/TEST_RUNS*100:.0f}%)")


if __name__ == "__main__":
    asyncio.run(main())
