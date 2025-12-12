"""浏览器隐身配置 - 绕过自动化检测"""

from playwright.async_api import BrowserContext


# 隐身 JavaScript 脚本
STEALTH_SCRIPT = """
// 隐藏 webdriver 标志
Object.defineProperty(navigator, 'webdriver', {
    get: () => undefined,
});

// 修复 Chrome 特征
window.chrome = {
    runtime: {},
    loadTimes: function() {},
    csi: function() {},
    app: {},
};

// 修复 Permissions API
const originalQuery = window.navigator.permissions.query;
window.navigator.permissions.query = (parameters) => (
    parameters.name === 'notifications' ?
        Promise.resolve({ state: Notification.permission }) :
        originalQuery(parameters)
);

// 修复 plugins
Object.defineProperty(navigator, 'plugins', {
    get: () => [
        {
            0: {type: "application/x-google-chrome-pdf", suffixes: "pdf", description: "Portable Document Format"},
            description: "Portable Document Format",
            filename: "internal-pdf-viewer",
            length: 1,
            name: "Chrome PDF Plugin"
        },
        {
            0: {type: "application/pdf", suffixes: "pdf", description: "Portable Document Format"},
            description: "Portable Document Format",
            filename: "mhjfbmdgcfjbbpaeojofohoefgiehjai",
            length: 1,
            name: "Chrome PDF Viewer"
        },
        {
            0: {type: "application/x-nacl", suffixes: "", description: "Native Client Executable"},
            1: {type: "application/x-pnacl", suffixes: "", description: "Portable Native Client Executable"},
            description: "",
            filename: "internal-nacl-plugin",
            length: 2,
            name: "Native Client"
        }
    ],
});

// 修复 languages
Object.defineProperty(navigator, 'languages', {
    get: () => ['en-US', 'en'],
});

// 修复 platform
Object.defineProperty(navigator, 'platform', {
    get: () => 'Win32',
});

// 修复 hardwareConcurrency
Object.defineProperty(navigator, 'hardwareConcurrency', {
    get: () => 8,
});

// 修复 deviceMemory
Object.defineProperty(navigator, 'deviceMemory', {
    get: () => 8,
});

// 修复 WebGL 渲染器
const getParameterProxyHandler = {
    apply: function(target, thisArg, argumentsList) {
        const param = argumentsList[0];
        const gl = thisArg;
        
        // UNMASKED_VENDOR_WEBGL
        if (param === 37445) {
            return 'Google Inc. (NVIDIA)';
        }
        // UNMASKED_RENDERER_WEBGL
        if (param === 37446) {
            return 'ANGLE (NVIDIA, NVIDIA GeForce GTX 1080 Direct3D11 vs_5_0 ps_5_0, D3D11)';
        }
        
        return target.apply(thisArg, argumentsList);
    }
};

// 应用 WebGL 代理
const canvas = document.createElement('canvas');
const gl = canvas.getContext('webgl') || canvas.getContext('experimental-webgl');
if (gl) {
    const getParameter = gl.getParameter.bind(gl);
    gl.getParameter = new Proxy(getParameter, getParameterProxyHandler);
}

const gl2 = canvas.getContext('webgl2');
if (gl2) {
    const getParameter = gl2.getParameter.bind(gl2);
    gl2.getParameter = new Proxy(getParameter, getParameterProxyHandler);
}

// 修复 toString 检测
const oldToString = Function.prototype.toString;
Function.prototype.toString = function() {
    if (this === navigator.permissions.query) {
        return 'function query() { [native code] }';
    }
    return oldToString.call(this);
};
"""


async def apply_stealth(context: BrowserContext) -> None:
    """应用隐身脚本到浏览器上下文"""
    await context.add_init_script(STEALTH_SCRIPT)


async def apply_stealth_to_page(page) -> None:
    """应用隐身脚本到特定页面 (用于已存在的页面)"""
    await page.add_init_script(STEALTH_SCRIPT)
