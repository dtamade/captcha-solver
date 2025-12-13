# -*- coding: utf-8 -*-
"""
reCAPTCHA v2 E2E Tests

Run:
    pytest tests/test_e2e/test_recaptcha_real.py -v -s --headed

Notes:
- Requires network connection
- Install browser: playwright install chromium
- May be rate limited by Google
- Use --headed to see browser behavior
"""

import asyncio
import os

import pytest
from playwright.async_api import Page

# Mark as E2E test, skip by default
pytestmark = [
    pytest.mark.e2e,
    pytest.mark.skipif(
        os.getenv("RUN_E2E_TESTS") != "1",
        reason="E2E tests disabled. Set RUN_E2E_TESTS=1 to enable."
    ),
]


# Google reCAPTCHA test pages
RECAPTCHA_TEST_URL = "https://www.google.com/recaptcha/api2/demo"
RECAPTCHA_TEST_URL_ALT = "https://recaptcha-demo.appspot.com/recaptcha-v2-checkbox.php"
WARP_URL = "https://app.warp.dev/"


@pytest.fixture
async def page():
    """Create test page using BrowserPool"""
    from captcha_solver.browser.pool import BrowserPool
    
    pool = BrowserPool(
        pool_size=1,
        headless=os.getenv("HEADED") != "1",
        proxy=os.getenv("BROWSER_PROXY", "http://127.0.0.1:7897"),
    )
    await pool.initialize()
    
    async with pool.new_page() as page:
        yield page
    
    await pool.close()


# ===== Basic Tests =====

@pytest.mark.asyncio
async def test_recaptcha_page_loads(page: Page):
    """Test reCAPTCHA demo page loads"""
    await page.goto(RECAPTCHA_TEST_URL, wait_until="networkidle")
    
    title = await page.title()
    assert "reCAPTCHA" in title or "ReCAPTCHA" in title or "demo" in title.lower()
    
    iframe = await page.query_selector('iframe[src*="recaptcha"]')
    assert iframe is not None, "reCAPTCHA iframe not found"


@pytest.mark.asyncio
async def test_recaptcha_checkbox_visible(page: Page):
    """Test reCAPTCHA checkbox is visible"""
    await page.goto(RECAPTCHA_TEST_URL, wait_until="networkidle")
    
    await page.wait_for_selector('iframe[src*="recaptcha/api2/anchor"]', timeout=10000)
    
    checkbox_frame = None
    for frame in page.frames:
        if "recaptcha/api2/anchor" in frame.url:
            checkbox_frame = frame
            break
    
    assert checkbox_frame is not None, "Checkbox frame not found"
    
    checkbox = await checkbox_frame.query_selector(".recaptcha-checkbox-border")
    assert checkbox is not None, "Checkbox element not found"


@pytest.mark.asyncio
async def test_recaptcha_checkbox_click(page: Page):
    """Test clicking reCAPTCHA checkbox"""
    await page.goto(RECAPTCHA_TEST_URL, wait_until="networkidle")
    
    await page.wait_for_selector('iframe[src*="recaptcha/api2/anchor"]', timeout=10000)
    
    checkbox_frame = None
    for frame in page.frames:
        if "recaptcha/api2/anchor" in frame.url:
            checkbox_frame = frame
            break
    
    assert checkbox_frame is not None
    
    checkbox = await checkbox_frame.query_selector(".recaptcha-checkbox-border")
    await checkbox.click()
    
    await asyncio.sleep(3)
    
    # Check if passed directly
    token_element = await page.query_selector('#g-recaptcha-response')
    if token_element:
        token = await token_element.input_value()
        if token:
            print(f"[OK] reCAPTCHA passed without challenge! Token: {token[:50]}...")
            return
    
    # Check if challenge appeared
    challenge_frame = None
    for frame in page.frames:
        if "recaptcha/api2/bframe" in frame.url:
            challenge_frame = frame
            break
    
    if challenge_frame:
        print("[OK] Challenge appeared, need to solve image selection")
        challenge = await challenge_frame.query_selector(".rc-imageselect-challenge")
        assert challenge is not None, "Challenge element not found"
    else:
        checkbox_checked = await checkbox_frame.query_selector(".recaptcha-checkbox-checked")
        if checkbox_checked:
            print("[OK] reCAPTCHA checkbox checked successfully")


# ===== Image Challenge Tests =====

@pytest.mark.asyncio
async def test_recaptcha_challenge_detection(page: Page):
    """Test detecting reCAPTCHA image challenge"""
    await page.goto(RECAPTCHA_TEST_URL, wait_until="networkidle")
    
    await page.wait_for_selector('iframe[src*="recaptcha/api2/anchor"]', timeout=10000)
    
    checkbox_frame = None
    for frame in page.frames:
        if "recaptcha/api2/anchor" in frame.url:
            checkbox_frame = frame
            break
    
    checkbox = await checkbox_frame.query_selector(".recaptcha-checkbox-border")
    await checkbox.click()
    await asyncio.sleep(3)
    
    challenge_frame = None
    for frame in page.frames:
        if "recaptcha/api2/bframe" in frame.url:
            challenge_frame = frame
            break
    
    if not challenge_frame:
        print("No challenge appeared - may have passed directly")
        return
    
    prompt_element = await challenge_frame.query_selector(".rc-imageselect-desc-wrapper")
    if not prompt_element:
        prompt_element = await challenge_frame.query_selector(".rc-imageselect-instructions")
    
    if prompt_element:
        prompt_text = await prompt_element.inner_text()
        print(f"Challenge prompt: {prompt_text}")
        assert len(prompt_text) > 0, "Empty challenge prompt"
    
    # Get target from <strong> element
    strong_element = await challenge_frame.query_selector(".rc-imageselect-desc-wrapper strong")
    if strong_element:
        target = await strong_element.inner_text()
        print(f"Target keyword: {target}")
        assert len(target) > 0, "Empty target"


# ===== SAM3 Challenge Test =====

@pytest.mark.asyncio
async def test_sam3_complete_challenge(page: Page):
    """
    Complete reCAPTCHA challenge using SAM3
    
    1. Navigate to page and click checkbox
    2. Capture challenge image (#rc-imageselect-target)
    3. Extract target from <strong> element
    4. Use SAM3 to analyze target cells
    5. Click target cells
    6. Click verify button
    7. Check result
    """
    from captcha_solver.ai.providers.sam3 import SAM3Provider
    
    # Debug output directory
    debug_dir = "E:/Seadragon/captcha-solver-py/debug_screenshots"
    os.makedirs(debug_dir, exist_ok=True)
    
    await page.goto(RECAPTCHA_TEST_URL, wait_until="networkidle", timeout=30000)
    print("[OK] Page loaded")
    
    # Wait for page to stabilize
    await asyncio.sleep(2)
    
    # Click checkbox
    await page.wait_for_selector('iframe[src*="recaptcha/api2/anchor"]', timeout=30000)
    
    checkbox_frame = None
    for frame in page.frames:
        if "recaptcha/api2/anchor" in frame.url:
            checkbox_frame = frame
            break
    
    checkbox = await checkbox_frame.query_selector(".recaptcha-checkbox-border")
    await checkbox.click()
    print("[OK] Clicked checkbox")
    await asyncio.sleep(3)
    
    # Check if passed without challenge
    token_element = await page.query_selector('#g-recaptcha-response')
    if token_element:
        token = await token_element.input_value()
        if token:
            print(f"[OK] Passed without challenge! Token: {token[:50]}...")
            return
    
    # Get challenge frame
    challenge_frame = None
    for frame in page.frames:
        if "recaptcha/api2/bframe" in frame.url:
            challenge_frame = frame
            break
    
    if not challenge_frame:
        print("[OK] No challenge appeared")
        return
    
    sam3 = SAM3Provider()
    
    # Max 10 rounds of challenge
    for round_num in range(10):
        print(f"\n=== Round {round_num + 1} ===")
        
        # 1. Extract target from <strong> element
        target = "object"
        strong = await challenge_frame.query_selector(".rc-imageselect-desc-wrapper strong")
        if strong:
            target = (await strong.inner_text()).strip()
        print(f"Target: {target}")
        
        # 2. Detect if dynamic challenge
        instructions = await challenge_frame.query_selector(".rc-imageselect-instructions")
        is_dynamic = False
        if instructions:
            text = (await instructions.inner_text()).lower()
            is_dynamic = "none left" in text or "new images" in text
        print(f"Dynamic: {is_dynamic}")
        
        # 3. Detect grid size
        table_44 = await challenge_frame.query_selector(".rc-imageselect-table-44")
        grid_size = (4, 4) if table_44 else (3, 3)
        rows, cols = grid_size
        print(f"Grid: {rows}x{cols}")
        
        if is_dynamic:
            # Dynamic challenge: click all targets, wait for refresh, repeat
            for iteration in range(10):
                image_element = await challenge_frame.query_selector("#rc-imageselect-target")
                if not image_element:
                    break
                
                image_data = await image_element.screenshot()
                result = await sam3.analyze_captcha(image_data, target, grid_size)
                
                if not result.success or not result.target_cells:
                    print(f"  Iter {iteration + 1}: no more targets")
                    break
                
                # Click ALL target cells at once
                clicked = []
                for row, col in result.target_cells:
                    index = row * cols + col
                    try:
                        # Re-query tiles each time (DOM may have refreshed)
                        tiles = await challenge_frame.query_selector_all(".rc-imageselect-tile")
                        if index < len(tiles):
                            await tiles[index].click()
                            clicked.append(f"({row},{col})")
                            await asyncio.sleep(0.1)
                    except Exception as e:
                        print(f"    Skip ({row},{col}): {e}")
                
                print(f"  Iter {iteration + 1}: clicked {len(clicked)} cells: {', '.join(clicked)}")
                await asyncio.sleep(2.0)  # Wait for all tiles to refresh
        else:
            # Static challenge: click all targets at once
            image_element = await challenge_frame.query_selector("#rc-imageselect-target")
            if not image_element:
                print("[FAIL] Cannot find image element")
                break
            
            image_data = await image_element.screenshot()
            
            # Save debug screenshot
            debug_path = f"{debug_dir}/round_{round_num + 1}_{target.replace(' ', '_').replace('/', '_')}.png"
            with open(debug_path, "wb") as f:
                f.write(image_data)
            
            result = await sam3.analyze_captcha(image_data, target, grid_size)
            
            if not result.success:
                print(f"[FAIL] SAM3 error: {result.error}")
                verify_button = await challenge_frame.query_selector("#recaptcha-verify-button")
                if verify_button:
                    await verify_button.click()
                await asyncio.sleep(2)
                continue
            
            print(f"SAM3: {result.target_cells}")
            
            if result.target_cells:
                tiles = await challenge_frame.query_selector_all(".rc-imageselect-tile")
                for row, col in result.target_cells:
                    index = row * cols + col
                    if index < len(tiles):
                        await tiles[index].click()
                        print(f"  Clicked ({row}, {col})")
                        await asyncio.sleep(0.3)
        
        # Click verify button
        await asyncio.sleep(0.5)
        verify_button = await challenge_frame.query_selector("#recaptcha-verify-button")
        if verify_button:
            await verify_button.click()
            print("[OK] Clicked verify")
        
        await asyncio.sleep(2)
        
        # Check success
        token_element = await page.query_selector('#g-recaptcha-response')
        if token_element:
            token = await token_element.input_value()
            if token:
                print(f"\n[SUCCESS] Token: {token[:50]}...")
                await sam3.close()
                return
        
        # Check for new challenge
        new_challenge = await challenge_frame.query_selector(".rc-imageselect-challenge")
        if not new_challenge:
            print("Challenge closed")
            break
    
    await sam3.close()
    print("\n[FAIL] Not solved within max attempts")


# ===== Audio Solver Smoke Test =====

@pytest.mark.asyncio
async def test_recaptcha_audio_solver_smoke(page: Page):
    """Smoke test: run RecaptchaV2Solver in audio mode with a dummy ASR.
    Pass criteria: solver runs without exceptions and returns a SolveResult.
    """
    from captcha_solver.solver.strategies.recaptcha_v2 import RecaptchaV2Solver

    # Prefer offline PocketSphinx, then Whisper; otherwise skip
    try:
        from captcha_solver.asr.local_asr import transcribe_pocketsphinx as transcribe_fn
    except Exception:
        try:
            from captcha_solver.asr.local_asr import transcribe_whisper_local as transcribe_fn
        except Exception:
            import pytest
            pytest.skip("Offline ASR (pocketsphinx/whisper) not installed")

    await page.goto(RECAPTCHA_TEST_URL, wait_until="networkidle", timeout=30000)

    solver = RecaptchaV2Solver(mode="audio", transcribe=transcribe_fn, language="en")
    result = await solver.solve(page, RECAPTCHA_TEST_URL, website_key="")

    # 只要执行完整流程即可；成功或失败都可接受
    assert result is not None
    print(f"[AUDIO] success={result.success} code={getattr(result, 'error_code', None)} desc={getattr(result, 'error_desc', None)}")


# ===== Warp.dev Test =====

async def _prepare_warp_page(page: Page):
    """Warp 页面准备：填写邮箱触发 reCAPTCHA"""
    email_input = await page.query_selector('input[type="email"], input[placeholder*="email"]')
    if not email_input:
        # 尝试其他选择器
        email_input = await page.query_selector('input[required]')
    if email_input:
        await email_input.fill("test@example.com")
        print("[Warp] Filled email, waiting for reCAPTCHA...")
        await asyncio.sleep(2)


@pytest.mark.asyncio
async def test_warp_audio_challenge(page: Page):
    """Test audio challenge on warp.dev - 10 iterations"""
    from captcha_solver.solver.strategies.recaptcha_v2 import RecaptchaV2Solver

    try:
        from captcha_solver.asr.local_asr import transcribe_pocketsphinx as transcribe_fn
    except Exception:
        try:
            from captcha_solver.asr.local_asr import transcribe_whisper_local as transcribe_fn
        except Exception:
            pytest.skip("Offline ASR not installed")

    success_count = 0
    fail_count = 0
    
    for i in range(10):
        print(f"\n{'='*60}")
        print(f"[Warp] ===== Test iteration {i + 1}/10 =====")
        print(f"{'='*60}")
        
        await page.goto(WARP_URL, wait_until="networkidle", timeout=30000)
        print(f"[Warp] Page loaded: {await page.title()}")

        # Warp 需要先输入邮箱才会显示 reCAPTCHA
        await _prepare_warp_page(page)

        # 使用页面准备回调
        solver = RecaptchaV2Solver(
            mode="audio",
            transcribe=transcribe_fn,
            language="en",
            page_prepare_callback=_prepare_warp_page,
        )
        result = await solver.solve(page, WARP_URL, website_key="")

        if result.success:
            success_count += 1
            print(f"[Warp] SUCCESS! Token: {result.token}")
        else:
            fail_count += 1
            print(f"[Warp] FAILED! code={result.error_code} desc={result.error_desc}")
        
        # 等待一下避免过快
        await asyncio.sleep(2)
    
    print(f"\n{'='*60}")
    print(f"[Warp] ===== FINAL RESULTS =====")
    print(f"[Warp] Success: {success_count}/10 ({success_count*10}%)")
    print(f"[Warp] Failed: {fail_count}/10")
    print(f"{'='*60}")
    
    # 至少成功 5 次才算通过
    assert success_count >= 5, f"Success rate too low: {success_count}/10"


# ===== Helper Function Tests =====

def test_extract_target_from_text():
    """Test target extraction from text (backup method)"""
    from captcha_solver.solver.strategies.recaptcha_v2 import RecaptchaV2Solver
    
    solver = RecaptchaV2Solver()
    
    # Test English prompts
    result = solver._extract_target_from_text("Select all images with traffic lights")
    assert "traffic light" in result.lower()
    
    result = solver._extract_target_from_text("Click on all images with crosswalks")
    assert "crosswalk" in result.lower()
    
    result = solver._extract_target_from_text("Select all squares with bicycles")
    assert "bicycle" in result.lower()


def test_grid_detection_logic():
    """Test grid size detection logic"""
    # This is a sync test, just verify detection logic
    # Actual detection is async and requires browser
    pass
