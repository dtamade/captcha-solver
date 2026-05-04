"""简单测试脚本 - 非 headless 模式"""
import asyncio
from captcha_solver.browser.pool import BrowserPool
from captcha_solver.solver.strategies.recaptcha_v2 import RecaptchaV2Solver
from captcha_solver.asr.local_asr import transcribe_whisper_local

async def main():
    # headless 模式 + 代理
    pool = BrowserPool(
        pool_size=1,
        headless=True,
        proxy="http://127.0.0.1:7897",
    )
    await pool.initialize()
    
    solver = RecaptchaV2Solver(
        mode="image",  # 图像模式，使用 SAM3
        transcribe=transcribe_whisper_local,
        language="en",
    )
    
    async with pool.new_page() as page:
        # 测试 Google reCAPTCHA demo
        result = await solver.solve(
            page=page,
            website_key="6Le-wvkSAAAAAPBMRTvw0Q4Muexq9bi0DJwx_mJ-",
            website_domain="https://www.google.com",
            is_enterprise=False,
        )
        
        print(f"\n{'='*50}")
        print(f"Success: {result.success}")
        print(f"Token: {result.token[:50] if result.token else None}...")
        print(f"Error: {result.error_code} - {result.error_desc}")
        print(f"{'='*50}\n")
    
    await pool.close()

if __name__ == "__main__":
    asyncio.run(main())
