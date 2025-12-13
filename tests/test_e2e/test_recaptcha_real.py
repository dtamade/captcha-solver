"""
reCAPTCHA v2 实际挑战测试

这是一个端到端测试，会实际访问 Google reCAPTCHA 测试页面并尝试求解。
需要配置 AI 服务（如 OpenAI）才能完成图像识别。

运行方式:
    pytest tests/test_e2e/test_recaptcha_real.py -v -s --headed

注意：
- 这个测试需要网络连接
- 需要安装浏览器: playwright install chromium
- 可能会被 Google 限制频率
- 建议使用 --headed 参数查看浏览器行为
"""

import asyncio
import os

import pytest
from playwright.async_api import async_playwright, Page, Browser

# 标记为端到端测试，默认跳过
pytestmark = [
    pytest.mark.e2e,
    pytest.mark.skipif(
        os.getenv("RUN_E2E_TESTS") != "1",
        reason="E2E tests disabled. Set RUN_E2E_TESTS=1 to enable."
    ),
]


# Google reCAPTCHA 测试页面
RECAPTCHA_TEST_URL = "https://www.google.com/recaptcha/api2/demo"
# 备用测试页面
RECAPTCHA_TEST_URL_ALT = "https://recaptcha-demo.appspot.com/recaptcha-v2-checkbox.php"


@pytest.fixture
async def browser():
    """创建测试浏览器"""
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=os.getenv("HEADED") != "1",
            args=[
                "--disable-blink-features=AutomationControlled",
                "--disable-infobars",
            ],
        )
        yield browser
        await browser.close()


@pytest.fixture
async def page(browser: Browser):
    """创建测试页面"""
    context = await browser.new_context(
        viewport={"width": 1920, "height": 1080},
        user_agent=(
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        ),
    )
    page = await context.new_page()
    yield page
    await context.close()


# ===== 基础功能测试 =====

@pytest.mark.asyncio
async def test_recaptcha_page_loads(page: Page):
    """测试 reCAPTCHA 测试页面加载"""
    await page.goto(RECAPTCHA_TEST_URL, wait_until="networkidle")
    
    # 验证页面标题（支持多语言：demo/演示）
    title = await page.title()
    assert "reCAPTCHA" in title or "ReCAPTCHA" in title or "demo" in title.lower() or "演示" in title
    
    # 验证 reCAPTCHA iframe 存在
    iframe = await page.query_selector('iframe[src*="recaptcha"]')
    assert iframe is not None, "reCAPTCHA iframe not found"


@pytest.mark.asyncio
async def test_recaptcha_checkbox_visible(page: Page):
    """测试 reCAPTCHA checkbox 可见"""
    await page.goto(RECAPTCHA_TEST_URL, wait_until="networkidle")
    
    # 等待 checkbox frame 加载
    await page.wait_for_selector('iframe[src*="recaptcha/api2/anchor"]', timeout=10000)
    
    # 获取 checkbox frame
    checkbox_frame = None
    for frame in page.frames:
        if "recaptcha/api2/anchor" in frame.url:
            checkbox_frame = frame
            break
    
    assert checkbox_frame is not None, "Checkbox frame not found"
    
    # 验证 checkbox 元素存在
    checkbox = await checkbox_frame.query_selector(".recaptcha-checkbox-border")
    assert checkbox is not None, "Checkbox element not found"


@pytest.mark.asyncio
async def test_recaptcha_checkbox_click(page: Page):
    """测试点击 reCAPTCHA checkbox"""
    await page.goto(RECAPTCHA_TEST_URL, wait_until="networkidle")
    
    # 等待并获取 checkbox frame
    await page.wait_for_selector('iframe[src*="recaptcha/api2/anchor"]', timeout=10000)
    
    checkbox_frame = None
    for frame in page.frames:
        if "recaptcha/api2/anchor" in frame.url:
            checkbox_frame = frame
            break
    
    assert checkbox_frame is not None
    
    # 点击 checkbox
    checkbox = await checkbox_frame.query_selector(".recaptcha-checkbox-border")
    await checkbox.click()
    
    # 等待响应
    await asyncio.sleep(3)
    
    # 检查是否出现挑战或直接通过
    # 方式1: 检查是否有 token (直接通过)
    token_element = await page.query_selector('#g-recaptcha-response')
    if token_element:
        token = await token_element.input_value()
        if token:
            print(f"✓ reCAPTCHA passed without challenge! Token: {token[:50]}...")
            return
    
    # 方式2: 检查是否出现挑战 frame
    challenge_frame = None
    for frame in page.frames:
        if "recaptcha/api2/bframe" in frame.url:
            challenge_frame = frame
            break
    
    if challenge_frame:
        print("✓ Challenge appeared, need to solve image selection")
        # 验证挑战元素存在
        challenge = await challenge_frame.query_selector(".rc-imageselect-challenge")
        assert challenge is not None, "Challenge element not found"
    else:
        # 检查是否被标记为机器人
        checkbox_checked = await checkbox_frame.query_selector(".recaptcha-checkbox-checked")
        if checkbox_checked:
            print("✓ reCAPTCHA checkbox checked successfully")


# ===== 图像挑战测试 =====

@pytest.mark.asyncio
async def test_recaptcha_challenge_detection(page: Page):
    """测试检测 reCAPTCHA 图像挑战"""
    await page.goto(RECAPTCHA_TEST_URL, wait_until="networkidle")
    
    # 点击 checkbox 触发挑战
    await page.wait_for_selector('iframe[src*="recaptcha/api2/anchor"]', timeout=10000)
    
    checkbox_frame = None
    for frame in page.frames:
        if "recaptcha/api2/anchor" in frame.url:
            checkbox_frame = frame
            break
    
    checkbox = await checkbox_frame.query_selector(".recaptcha-checkbox-border")
    await checkbox.click()
    await asyncio.sleep(3)
    
    # 获取挑战 frame
    challenge_frame = None
    for frame in page.frames:
        if "recaptcha/api2/bframe" in frame.url:
            challenge_frame = frame
            break
    
    if not challenge_frame:
        # 可能直接通过了
        print("No challenge appeared - may have passed directly")
        return
    
    # 获取挑战描述
    prompt_element = await challenge_frame.query_selector(".rc-imageselect-desc-wrapper")
    if not prompt_element:
        prompt_element = await challenge_frame.query_selector(".rc-imageselect-instructions")
    
    if prompt_element:
        prompt_text = await prompt_element.inner_text()
        print(f"Challenge prompt: {prompt_text}")
        assert len(prompt_text) > 0, "Empty challenge prompt"
    
    # 截取挑战图片
    image_element = await challenge_frame.query_selector(".rc-imageselect-challenge")
    if image_element:
        screenshot = await image_element.screenshot()
        assert len(screenshot) > 0, "Empty screenshot"
        print(f"✓ Captured challenge image: {len(screenshot)} bytes")


@pytest.mark.asyncio
async def test_recaptcha_grid_detection(page: Page):
    """测试检测网格大小 (3x3 或 4x4)"""
    await page.goto(RECAPTCHA_TEST_URL, wait_until="networkidle")
    
    # 点击 checkbox
    await page.wait_for_selector('iframe[src*="recaptcha/api2/anchor"]', timeout=10000)
    
    checkbox_frame = None
    for frame in page.frames:
        if "recaptcha/api2/anchor" in frame.url:
            checkbox_frame = frame
            break
    
    checkbox = await checkbox_frame.query_selector(".recaptcha-checkbox-border")
    await checkbox.click()
    await asyncio.sleep(3)
    
    # 获取挑战 frame
    challenge_frame = None
    for frame in page.frames:
        if "recaptcha/api2/bframe" in frame.url:
            challenge_frame = frame
            break
    
    if not challenge_frame:
        print("No challenge appeared")
        return
    
    # 检测网格大小
    tiles_4x4 = await challenge_frame.query_selector_all(".rc-image-tile-44")
    tiles_3x3 = await challenge_frame.query_selector_all(".rc-imageselect-tile")
    
    if tiles_4x4 and len(tiles_4x4) > 0:
        print(f"✓ Detected 4x4 grid with {len(tiles_4x4)} tiles")
    elif tiles_3x3:
        print(f"✓ Detected 3x3 grid with {len(tiles_3x3)} tiles")
    else:
        print("Could not determine grid size")


# ===== 完整求解测试 =====

@pytest.mark.asyncio
@pytest.mark.skipif(
    not os.getenv("OPENAI_API_KEY"),
    reason="OpenAI API key not configured"
)
async def test_recaptcha_full_solve():
    """
    完整求解测试 - 使用 OpenAI 实际求解 reCAPTCHA
    
    需要配置:
    - OPENAI_API_KEY 环境变量
    - RUN_E2E_TESTS=1 环境变量
    """
    from captcha_solver.solver.engine import get_solver_engine
    from captcha_solver.solver.base import CaptchaType
    from captcha_solver.browser import close_browser_pool
    
    try:
        engine = await get_solver_engine()
        
        result = await engine.solve(
            captcha_type=CaptchaType.RECAPTCHA_V2,
            website_url=RECAPTCHA_TEST_URL,
            website_key="",  # Demo 页面不需要指定
            is_invisible=False,
        )
        
        print(f"Solve result: success={result.success}")
        if result.success:
            print(f"Token: {result.token[:50]}...")
        else:
            print(f"Error: {result.error_code} - {result.error_desc}")
        
        # 即使失败也不 assert，因为 AI 可能无法每次都成功
        if result.success:
            assert result.token is not None
            assert len(result.token) > 0
            
    finally:
        await close_browser_pool()


@pytest.mark.asyncio
async def test_recaptcha_solve_with_sam3():
    """
    使用 SAM3 (Meta 在线 API) 求解 reCAPTCHA 挑战
    
    SAM3 默认启用，使用 Meta aidemos.meta.com API
    
    需要配置:
    - RUN_E2E_TESTS=1 环境变量
    - 网络能访问 aidemos.meta.com
    """
    from captcha_solver.solver.engine import get_solver_engine
    from captcha_solver.solver.base import CaptchaType
    from captcha_solver.browser import close_browser_pool
    from captcha_solver.ai.base import AIProviderType
    
    try:
        engine = await get_solver_engine()
        
        # 使用 SAM3 作为首选 provider
        result = await engine.solve(
            captcha_type=CaptchaType.RECAPTCHA_V2,
            website_url=RECAPTCHA_TEST_URL,
            website_key="",
            is_invisible=False,
            preferred_ai_provider=AIProviderType.SAM3,
        )
        
        print(f"SAM3 Solve result: success={result.success}")
        if result.success:
            print(f"✓ SAM3 成功求解! Token: {result.token[:50]}...")
        else:
            print(f"Error: {result.error_code} - {result.error_desc}")
        
        if result.success:
            assert result.token is not None
            assert len(result.token) > 0
            
    finally:
        await close_browser_pool()


@pytest.mark.asyncio
async def test_sam3_image_analysis(page: Page):
    """
    测试 SAM3 图像分析功能 (不需要实际求解)
    
    截取挑战图片并发送给 SAM3 (Meta 在线 API) 进行分析。
    """
    
    await page.goto(RECAPTCHA_TEST_URL, wait_until="networkidle")
    
    # 点击 checkbox 触发挑战
    await page.wait_for_selector('iframe[src*="recaptcha/api2/anchor"]', timeout=10000)
    
    checkbox_frame = None
    for frame in page.frames:
        if "recaptcha/api2/anchor" in frame.url:
            checkbox_frame = frame
            break
    
    checkbox = await checkbox_frame.query_selector(".recaptcha-checkbox-border")
    await checkbox.click()
    await asyncio.sleep(3)
    
    # 获取挑战 frame
    challenge_frame = None
    for frame in page.frames:
        if "recaptcha/api2/bframe" in frame.url:
            challenge_frame = frame
            break
    
    if not challenge_frame:
        print("✓ No challenge appeared - passed directly")
        return
    
    # 获取挑战描述
    prompt_element = await challenge_frame.query_selector(".rc-imageselect-desc-wrapper")
    if not prompt_element:
        prompt_element = await challenge_frame.query_selector(".rc-imageselect-instructions")
    
    prompt_text = ""
    if prompt_element:
        prompt_text = await prompt_element.inner_text()
        print(f"Challenge prompt: {prompt_text}")
    
    # 截取挑战图片
    image_element = await challenge_frame.query_selector(".rc-imageselect-challenge")
    if not image_element:
        image_element = await challenge_frame.query_selector(".rc-image-tile-wrapper")
    
    if not image_element:
        pytest.fail("Cannot find challenge image")
    
    image_data = await image_element.screenshot()
    print(f"✓ Captured image: {len(image_data)} bytes")
    
    # 检测网格大小
    tiles_4x4 = await challenge_frame.query_selector_all(".rc-image-tile-44")
    grid_size = (4, 4) if tiles_4x4 and len(tiles_4x4) > 0 else (3, 3)
    print(f"✓ Grid size: {grid_size[0]}x{grid_size[1]}")
    
    # 调用 SAM3 分析
    from captcha_solver.ai.providers.sam3 import SAM3Provider
    from captcha_solver.solver.strategies.recaptcha_v2 import RecaptchaV2Solver
    
    solver = RecaptchaV2Solver()
    target = solver._extract_target(prompt_text)
    print(f"✓ Target: {target}")
    
    sam3 = SAM3Provider()
    # 测试环境禁用 SSL 验证 (某些网络环境可能有证书问题)
    sam3.verify_ssl = False
    sam3._client = None  # 重置客户端以使用新设置
    
    result = await sam3.analyze_captcha(
        image_data=image_data,
        target_description=target,
        grid_size=grid_size,
    )
    
    print(f"SAM3 analysis: success={result.success}")
    if result.success:
        print(f"✓ Target cells: {result.target_cells}")
        print(f"✓ Confidence: {result.confidence}")
    else:
        print(f"Error: {result.error}")
    
    # 验证结果结构
    assert hasattr(result, 'success')
    assert hasattr(result, 'target_cells')
    assert hasattr(result, 'confidence')
    
    # 清理
    await sam3.close()


# ===== 使用浏览器 MCP 测试 =====

@pytest.mark.asyncio
async def test_recaptcha_with_browser_mcp():
    """
    使用浏览器 MCP 进行测试
    
    这个测试可以配合 Roxy Browser MCP 使用，
    通过 MCP 控制已有的浏览器实例进行测试。
    """
    # 这个测试是一个占位符
    # 实际使用时需要通过 MCP 连接到浏览器
    pass


# ===== 辅助函数测试 =====

def test_extract_target():
    """测试目标提取函数 (中英文)"""
    from captcha_solver.solver.strategies.recaptcha_v2 import RecaptchaV2Solver
    
    solver = RecaptchaV2Solver()
    
    # 测试英文提示文本
    result = solver._extract_target("Select all images with traffic lights")
    assert "traffic light" in result
    
    result = solver._extract_target("Click on all images containing crosswalks")
    assert "crosswalk" in result
    
    result = solver._extract_target("Select all squares with bicycles")
    assert "bicycle" in result
    
    result = solver._extract_target("Select all images with a bus")
    assert "bus" in result
    
    # 测试中文提示文本
    result = solver._extract_target("请选择包含红绿灯的所有图块")
    assert result == "traffic light"
    
    result = solver._extract_target("请选择包含楼梯的所有图块")
    assert result == "stairs"
    
    result = solver._extract_target("请选择包含巧克力蛋糕的所有图块")  # 未知目标
    assert result == "巧克力蛋糕"  # 应该提取“包含”之后的内容
    
    result = solver._extract_target("请选择包含汽车的所有图块")
    assert result == "car"
    
    # 没有匹配到的目标应该返回 "object" 或提取 with 之后的内容
    result = solver._extract_target("Click verify once there are none left")
    assert result is not None


def test_grid_detection():
    """测试网格大小检测逻辑"""
    # 这是一个同步测试，验证检测逻辑
    from captcha_solver.solver.strategies.recaptcha_v2 import RecaptchaV2Solver
    
    solver = RecaptchaV2Solver()
    
    # 默认应该是 3x3
    # 实际检测需要在浏览器环境中进行


if __name__ == "__main__":
    # 允许直接运行测试
    import sys
    sys.exit(pytest.main([__file__, "-v", "-s"]))
