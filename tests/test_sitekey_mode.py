# -*- coding: utf-8 -*-
"""
测试 RecaptchaV2Solver 的 sitekey 模式

这个测试验证 solver 可以仅通过 sitekey + domain 求解 reCAPTCHA，
不需要访问实际网站。

运行:
    python tests/test_sitekey_mode.py
"""

import asyncio
import sys
sys.path.insert(0, "src")

from loguru import logger
from playwright.async_api import async_playwright

from captcha_solver.solver.strategies.recaptcha_v2 import RecaptchaV2Solver
from captcha_solver.asr.local_asr import transcribe_pocketsphinx
from captcha_solver.config import settings


# 测试配置
TEST_CONFIGS = [
    {
        "name": "Google Demo (Standard)",
        "sitekey": "6Le-wvkSAAAAAPBMRTvw0Q4Muexq9bi0DJwx_mJ-",
        "domain": "https://www.google.com",
        "is_enterprise": False,
    },
    {
        "name": "Warp.dev (Enterprise)",
        "sitekey": "6LcvTvIrAAAAAHL4wXYzCrswlQl-Fjp9hf1DzuZO",
        "domain": "https://app.warp.dev",
        "is_enterprise": True,
    },
]

TEST_RUNS_PER_CONFIG = 2  # 每个配置测试次数


async def test_sitekey_mode(config: dict, run_number: int) -> bool:
    """测试 sitekey 模式求解"""
    logger.info(f"\n{'='*60}")
    logger.info(f" {config['name']} - Run {run_number}")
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
            # 创建 solver
            solver = RecaptchaV2Solver(
                mode="audio",
                transcribe=transcribe_pocketsphinx,
                language="en",
            )
            
            # 使用 sitekey 模式求解（solver 会自动导航和注入）
            result = await solver.solve(
                page=page,
                website_key=config["sitekey"],
                website_domain=config["domain"],
                is_enterprise=config["is_enterprise"],
            )
            
            if result.success:
                logger.info(f"✅ SUCCESS - Token: {result.token[:50]}...")
                return True
            else:
                logger.error(f"❌ FAILED - {result.error_code}: {result.error_desc}")
                return False
                
        except Exception as e:
            logger.exception(f"❌ ERROR - {e}")
            return False
        finally:
            await browser.close()


async def main():
    """运行所有测试"""
    logger.info("\n" + "=" * 60)
    logger.info(" Sitekey Mode Test")
    logger.info("=" * 60)
    
    all_results = {}
    
    for config in TEST_CONFIGS:
        logger.info(f"\n\n>>> Testing: {config['name']}")
        logger.info(f"    Sitekey: {config['sitekey'][:20]}...")
        logger.info(f"    Domain: {config['domain']}")
        logger.info(f"    Enterprise: {config['is_enterprise']}")
        
        results = []
        for i in range(1, TEST_RUNS_PER_CONFIG + 1):
            success = await test_sitekey_mode(config, i)
            results.append(success)
            
            if i < TEST_RUNS_PER_CONFIG:
                await asyncio.sleep(2)
        
        all_results[config["name"]] = results
    
    # 汇总结果
    logger.info("\n\n" + "=" * 60)
    logger.info(" SUMMARY")
    logger.info("=" * 60)
    
    total_success = 0
    total_runs = 0
    
    for name, results in all_results.items():
        success_count = sum(results)
        total_success += success_count
        total_runs += len(results)
        
        logger.info(f"\n{name}:")
        for i, success in enumerate(results, 1):
            status = "✅" if success else "❌"
            logger.info(f"  Run {i}: {status}")
        logger.info(f"  Subtotal: {success_count}/{len(results)}")
    
    logger.info(f"\n{'='*60}")
    logger.info(f"Total: {total_success}/{total_runs} ({total_success/total_runs*100:.0f}%)")


if __name__ == "__main__":
    asyncio.run(main())
