# Captcha Solver - Python 重构设计方案

## 1. 项目概述

### 1.1 项目目标
基于纯 Python 技术栈重构 reCAPTCHA v2 自动化识别服务，实现：
- 高效的验证码识别流程
- 兼容 2captcha API 格式
- 可扩展的多验证码类型支持
- 简化的单服务部署架构

### 1.2 核心功能
- reCAPTCHA v2 图片挑战自动识别
- 用户认证与 API Key 管理
- 余额管理与计费系统
- 任务队列与异步处理
- 多 AI 后端支持（SAM2、YOLO、OpenAI、Claude）

### 1.3 设计原则
- **简单优先**: 单一服务，减少运维复杂度
- **类型安全**: 使用 Pydantic 进行数据验证
- **可测试性**: 依赖注入，便于单元测试
- **可扩展性**: 策略模式支持多种验证码类型

---

## 2. 技术栈选型

### 2.1 核心框架

| 组件 | 选型 | 版本 | 说明 |
|------|------|------|------|
| **运行时** | Python | 3.11+ | 性能提升，类型注解完善 |
| **Web 框架** | FastAPI | 0.109+ | 异步支持，自动文档 |
| **用户认证** | FastAPI-Users | 13.0+ | 开箱即用的用户系统 |
| **管理后台** | SQLAdmin | 0.16+ | 自动生成 CRUD 管理界面 |
| **ASGI 服务器** | Uvicorn | 0.27+ | 高性能异步服务器 |
| **浏览器自动化** | Playwright | 1.41+ | 反检测能力强 |
| **任务队列** | arq | 0.26+ | 轻量级 Redis 队列 |
| **ORM** | SQLModel | 0.0.14+ | SQLAlchemy + Pydantic |
| **数据库** | SQLite/PostgreSQL | - | 开发用 SQLite，生产用 PG |
| **配置管理** | Pydantic Settings | 2.1+ | 环境变量 + 配置文件 |
| **日志** | Loguru | 0.7+ | 简洁的日志库 |

### 2.2 前端框架

| 组件 | 选型 | 说明 |
|------|------|------|
| **模板框架** | Naive UI Admin | Vue3 + TypeScript + Naive UI |
| **构建工具** | Vite | 极速 HMR |
| **状态管理** | Pinia | Vue3 官方推荐 |
| **HTTP 客户端** | Axios | 请求封装 |
| **图表** | ECharts | 数据可视化 |

> 模板已内置：登录/注册页面、权限管理、路由守卫、布局组件、表格/表单组件

### 2.3 AI/ML 组件

| 组件 | 用途 | 说明 |
|------|------|------|
| **SAM2** | 图像分割 | Meta 最新分割模型 |
| **YOLO v8** | 物体检测 | 快速目标检测 |
| **OpenAI API** | 备选 | GPT-4V 视觉识别 |
| **Anthropic API** | 备选 | Claude Vision |

### 2.4 开发工具

| 工具 | 用途 |
|------|------|
| **Ruff** | 代码检查 + 格式化 |
| **Pyright** | 类型检查 |
| **Pytest** | 单元测试 |
| **Docker** | 容器化部署 |

### 2.5 框架作用说明

```
┌─────────────────────────────────────────────────────────────────┐
│                         前端 (Naive UI Admin)                     │
│                                                                 │
│   已提供: 登录/注册、布局、路由、权限、表格/表单组件               │
│   需定制: Dashboard、充值页面、API Key页面                         │
└───────────────────────────────┬─────────────────────────────────┘
                                │ HTTP
┌───────────────────────────────┼─────────────────────────────────┐
│                               │                                 │
│   FastAPI-Users               │   SQLAdmin                      │
│   用户认证系统                  │   管理员后台                      │
│                               │                                 │
│   • 注册/登录 API             │   • 自动生成 CRUD 界面            │
│   • JWT/Cookie 认证          │   • 用户/任务/账单管理            │
│   • 邮箱验证                  │   • 数据导出                      │
│   • 密码重置                  │   • 筛选/搜索/分页              │
│   • OAuth (Google/GitHub)   │                                 │
│                               │                                 │
├───────────────────────────────┴─────────────────────────────────┤
│                                                                 │
│   FastAPI + 业务 API (自己实现)                                  │
│                                                                 │
│   • POST /api/createTask      • POST /api/getTaskResult       │
│   • GET  /api/getBalance      • POST /api/reportIncorrect     │
│   • POST /payment/create      • Webhook 处理                    │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## 3. 项目结构

```
captcha-solver-py/
├── pyproject.toml              # 项目配置 (Poetry/PDM)
├── .env.example                # 环境变量示例
├── alembic.ini                 # 数据库迁移配置
├── Dockerfile
├── docker-compose.yml
│
├── src/
│   └── captcha_solver/         # 后端主包
│       ├── __init__.py
│       ├── main.py             # FastAPI 应用入口
│       ├── config.py           # 配置管理
│       ├── database.py         # 数据库连接
│       │
│       ├── auth/               # FastAPI-Users 配置
│       │   ├── __init__.py
│       │   ├── users.py        # User 模型 + UserManager
│       │   ├── schemas.py      # UserRead, UserCreate, UserUpdate
│       │   ├── backend.py      # JWT 认证后端
│       │   └── oauth.py        # OAuth 配置 (Google/GitHub)
│       │
│       ├── admin/              # SQLAdmin 配置
│       │   ├── __init__.py
│       │   └── views.py        # ModelView 定义
│       │
│       ├── api/                # 业务 API (自己实现)
│       │   ├── __init__.py
│       │   ├── router.py       # 路由注册
│       │   ├── deps.py         # 依赖注入
│       │   └── handlers/
│       │       ├── task.py     # createTask, getTaskResult
│       │       ├── balance.py  # getBalance
│       │       ├── payment.py  # 充值相关
│       │       └── legacy.py   # 2captcha 兼容 API
│       │
│       ├── domain/             # 领域模型
│       │   ├── __init__.py
│       │   ├── models.py       # Task, Transaction, Payment
│       │   ├── schemas.py      # API 请求/响应模式
│       │   └── errors.py       # 业务错误定义
│       │
│       ├── services/           # 业务服务层
│       │   ├── __init__.py
│       │   ├── task_service.py
│       │   ├── payment_service.py
│       │   └── solver_service.py
│       │
│       ├── solver/             # 验证码求解核心 (自己实现)
│       │   ├── __init__.py
│       │   ├── engine.py       # 求解引擎
│       │   ├── base.py         # 策略基类
│       │   └── strategies/
│       │       ├── recaptcha_v2.py
│       │       └── hcaptcha.py     # 未来扩展
│       │
│       ├── ai/                 # AI 推理模块
│       │   ├── __init__.py
│       │   ├── base.py
│       │   ├── manager.py
│       │   └── providers/
│       │       ├── sam2.py
│       │       ├── yolo.py
│       │       ├── openai.py
│       │       └── claude.py
│       │
│       ├── browser/            # 浏览器管理
│       │   ├── __init__.py
│       │   ├── pool.py
│       │   └── stealth.py
│       │
│       └── queue/              # 任务队列
│           ├── __init__.py
│           ├── tasks.py
│           └── worker.py
│
├── web/                        # 前端 (Naive UI Admin 模板)
│   ├── package.json
│   ├── vite.config.ts
│   ├── src/
│   │   ├── main.ts
│   │   ├── App.vue
│   │   ├── api/                # API 调用封装
│   │   │   ├── auth.ts         # 认证 API
│   │   │   ├── task.ts         # 任务 API
│   │   │   └── payment.ts      # 充值 API
│   │   ├── views/              # 页面
│   │   │   ├── login/          # 模板提供
│   │   │   ├── register/       # 模板提供
│   │   │   ├── dashboard/      # 需定制
│   │   │   ├── recharge/       # 需新写
│   │   │   ├── api-keys/       # 需新写
│   │   │   └── settings/       # 模板提供
│   │   ├── stores/             # Pinia 状态
│   │   ├── router/             # 路由
│   │   └── utils/
│   └── public/
│
├── tests/
│   ├── conftest.py
│   ├── test_api/
│   └── test_solver/
│
├── migrations/                 # Alembic 迁移
│   └── versions/
│
└── templates/                  # 邮件模板
    └── email/
        ├── verification.html
        ├── password_reset.html
        └── welcome.html
```

---

## 4. 核心模块设计

### 4.1 配置管理

**配置项说明：**

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| `secret_key` | JWT 签名密钥 | 需更改 |
| `database_url` | 数据库连接 URL | sqlite:///./data/captcha.db |
| `redis_url` | Redis 连接 URL | redis://localhost:6379/0 |
| `browser_pool_size` | 浏览器池大小 | 3 |
| `browser_headless` | 无头模式 | true |
| `browser_proxy` | 代理地址 | null |
| `sam2_enabled` | 启用 SAM2 | true |
| `sam2_api_url` | SAM2 API 地址 | https://aidemos.meta.com |
| `openai_api_key` | OpenAI Key | null |
| `claude_api_key` | Claude Key | null |
| `price_per_1000` | 每千次价格 | 2.99 |
| `task_timeout` | 任务超时(秒) | 120 |
| `smtp_*` | 邮件服务配置 | - |
| `stripe_*` | 支付服务配置 | - |

### 4.2 FastAPI-Users 配置

FastAPI-Users 自动提供以下功能：
- 用户模型 (id, email, hashed_password, is_active, is_superuser, is_verified)
- JWT 认证后端
- 注册/登录/登出 API
- 密码重置流程
- 邮箱验证流程
- OAuth 支持

**自定义扩展字段：**

| 字段 | 类型 | 说明 |
|------|------|------|
| `api_key` | String(100) | API 访问密钥，唯一索引 |
| `balance` | Float | 账户余额，默认 0.0 |
| `referral_code` | String(20) | 推荐码，唯一 |
| `referred_by` | Integer | 推荐人 ID |
| `created_at` | DateTime | 创建时间 |
| `last_login_at` | DateTime | 最后登录时间 |

**UserManager 回调：**
- `on_after_register`: 生成 API Key 和推荐码，发送验证邮件
- `on_after_forgot_password`: 发送密码重置邮件
- `on_after_request_verify`: 发送验证邮件
- `on_after_login`: 更新最后登录时间

### 4.3 SQLAdmin 配置

SQLAdmin 自动生成以下管理界面：

| 视图 | 功能 | 权限 |
|------|------|------|
| UserAdmin | 用户管理 (搜索、编辑、禁用) | 可创建、可编辑、不可删除 |
| TaskAdmin | 任务管理 (查看、筛选、导出) | 只读 |
| TransactionAdmin | 交易记录 (查看、筛选) | 只读 |
| PaymentAdmin | 充值记录 (查看、修改状态) | 可编辑 |

### 4.4 领域模型

**Task 任务模型：**

| 字段 | 类型 | 说明 |
|------|------|------|
| id | UUID | 主键 |
| user_id | Integer | 用户 ID |
| type | Enum | 任务类型 (RecaptchaV2Task, HCaptchaTask 等) |
| website_url | String(500) | 目标网站 URL |
| website_key | String(100) | 网站 Site Key |
| is_invisible | Boolean | 是否隐形验证码 |
| status | Enum | 状态 (pending, processing, ready, failed) |
| token | String(2000) | 验证码结果 |
| cost | Float | 消费金额 |
| error_code | String(50) | 错误码 |
| error_desc | String(500) | 错误描述 |
| retry_count | Integer | 重试次数 |
| created_at | DateTime | 创建时间 |
| started_at | DateTime | 开始时间 |
| completed_at | DateTime | 完成时间 |

**Transaction 交易模型：**

| 字段 | 类型 | 说明 |
|------|------|------|
| id | Integer | 主键 |
| user_id | Integer | 用户 ID |
| type | Enum | 类型 (deposit, deduct, refund) |
| amount | Float | 金额 |
| balance_after | Float | 交易后余额 |
| task_id | String(36) | 关联任务 ID |
| description | String(500) | 描述 |
| created_at | DateTime | 创建时间 |

**Payment 充值模型：**

| 字段 | 类型 | 说明 |
|------|------|------|
| id | UUID | 主键 |
| user_id | Integer | 用户 ID |
| amount | Float | 充值金额 |
| bonus_amount | Float | 赠送金额 |
| payment_method | String(50) | 支付方式 |
| status | Enum | 状态 (pending, completed, failed, cancelled) |
| external_payment_id | String(255) | 第三方支付 ID |
| payment_url | String(500) | 支付链接 |
| created_at | DateTime | 创建时间 |
| completed_at | DateTime | 完成时间 |
| expires_at | DateTime | 过期时间 |

### 4.5 错误码定义

| 错误码 | 名称 | 说明 |
|--------|------|------|
| 0 | SUCCESS | 成功 |
| 1 | MISSING_PARAM | 缺少必要参数 |
| 2 | KEY_NOT_EXIST | API Key 无效 |
| 3 | INVALID_TASK_TYPE | 不支持的任务类型 |
| 10 | ZERO_BALANCE | 余额不足 |
| 12 | NO_SUCH_TASK | 任务不存在 |
| 21 | TASK_UNSOLVABLE | 验证码无法识别 |
| 30 | INVALID_URL | 无效的网站 URL |
| 31 | INVALID_KEY | 无效的 site key |
| 99 | INTERNAL_ERROR | 内部错误 |

---

## 5. API 设计

### 5.1 业务 API 端点

| 端点 | 方法 | 说明 | 认证 |
|------|------|------|------|
| `/api/createTask` | POST | 创建验证码识别任务 | API Key |
| `/api/getTaskResult` | POST | 获取任务结果 | API Key |
| `/api/getBalance` | POST | 获取账户余额 | API Key |
| `/api/reportIncorrect` | POST | 报告错误结果 | API Key |
| `/in.php` | GET/POST | 2captcha 兼容 - 提交任务 | API Key |
| `/res.php` | GET | 2captcha 兼容 - 获取结果 | API Key |

### 5.2 认证 API 端点 (FastAPI-Users 提供)

| 端点 | 方法 | 说明 | 认证 |
|------|------|------|------|
| `/auth/jwt/login` | POST | JWT 登录 | 无 |
| `/auth/jwt/logout` | POST | 登出 | JWT |
| `/auth/register` | POST | 用户注册 | 无 |
| `/auth/forgot-password` | POST | 忘记密码 | 无 |
| `/auth/reset-password` | POST | 重置密码 | Token |
| `/auth/request-verify-token` | POST | 请求验证邮件 | 无 |
| `/auth/verify` | POST | 邮箱验证 | Token |
| `/users/me` | GET | 获取当前用户 | JWT |
| `/users/me` | PATCH | 更新用户信息 | JWT |

### 5.3 充值 API 端点

| 端点 | 方法 | 说明 | 认证 |
|------|------|------|------|
| `/payment/create` | POST | 创建充值订单 | JWT |
| `/payment/status/{id}` | GET | 查询充值状态 | JWT |
| `/payment/history` | GET | 充值历史记录 | JWT |
| `/payment/methods` | GET | 获取支付方式 | 无 |
| `/payment/webhook/stripe` | POST | Stripe 回调 | 签名验证 |
| `/payment/webhook/paypal` | POST | PayPal 回调 | 签名验证 |

### 5.4 用户业务 API 端点

| 端点 | 方法 | 说明 | 认证 |
|------|------|------|------|
| `/user/api-key` | GET | 获取 API Key | JWT |
| `/user/api-key/regenerate` | POST | 重新生成 API Key | JWT |
| `/user/stats` | GET | 获取用户统计 | JWT |
| `/user/transactions` | GET | 获取交易记录 | JWT |

---

## 6. 验证码求解流程

### 6.1 整体流程

```
用户请求 → 创建任务 → 加入队列 → Worker 处理 → AI 识别 → 返回结果
```

### 6.2 详细步骤

1. **接收请求**: 验证 API Key，检查余额
2. **创建任务**: 存入数据库，状态设为 pending
3. **加入队列**: 推送到 Redis arq 队列
4. **Worker 处理**:
   - 从浏览器池获取实例
   - 访问目标页面，触发验证码
   - 截取验证码图片
   - 调用 AI 识别
   - 点击正确答案
   - 获取 g-recaptcha-response
5. **返回结果**: 更新任务状态，扣除余额

### 6.3 reCAPTCHA v2 求解策略

```
开始
  │
  ▼
访问页面，触发 reCAPTCHA
  │
  ▼
等待验证码加载
  │
  ▼
检测挑战类型 ──────┬─────────────────┐
  │                │                 │
  ▼                ▼                 ▼
3x3 图片选择    4x4 图片选择     动态消失图片
  │                │                 │
  ▼                ▼                 ▼
SAM2 分割      SAM2 分割        循环处理
  │                │                 │
  ▼                ▼                 ▼
点击匹配区块    点击匹配区块     等待新图
  │                │                 │
  └────────────────┴─────────────────┘
                   │
                   ▼
              提交验证
                   │
                   ▼
获取 g-recaptcha-response
                   │
                   ▼
                 完成
```

---

## 7. AI 模块设计

### 7.1 AI Provider 架构

```
AIManager
    │
    ├── SAM2Provider (主力)
    │     └── 图像分割，精确识别物体轮廓
    │
    ├── YOLOProvider (备选)
    │     └── 快速物体检测
    │
    ├── OpenAIProvider (备选)
    │     └── GPT-4V 视觉理解
    │
    └── ClaudeProvider (备选)
          └── Claude Vision 理解
```

### 7.2 SAM2 集成

**功能**：利用 Meta SAM2 模型进行图像分割
- 输入：验证码图片 + 目标描述
- 输出：目标物体的 mask 区域
- 用途：确定哪些格子包含目标物体

### 7.3 备选方案

当 SAM2 不可用或识别失败时：
1. 尝试 YOLO 物体检测
2. 尝试 OpenAI GPT-4V
3. 尝试 Claude Vision
4. 标记任务失败

---

## 8. 浏览器管理

### 8.1 浏览器池设计

```
BrowserPool
    │
    ├── browser_1 (空闲)
    ├── browser_2 (使用中)
    └── browser_3 (空闲)
```

**特性**：
- 预创建浏览器实例池
- 使用时获取，完成后归还
- 自动重启崩溃的实例
- 支持代理配置

### 8.2 反检测措施

- 使用 playwright-stealth 插件
- 随机化 User-Agent
- 模拟人类鼠标移动
- 随机延迟点击
- 隐藏 WebDriver 特征

---

## 9. 任务队列设计

### 9.1 arq 队列架构

```
FastAPI (生产者)
      │
      ▼
   Redis
      │
      ▼
arq Worker (消费者)
      │
      ▼
  任务处理
```

### 9.2 任务优先级

- 高优先级：付费用户任务
- 普通优先级：免费试用任务

### 9.3 重试机制

- 最大重试次数：3
- 重试间隔：指数退避
- 超时处理：120秒后标记失败

---

## 10. Web 管理后台设计

### 10.1 页面列表

| 页面 | 来源 | 说明 |
|------|------|------|
| 登录/注册 | 模板提供 | 需对接 FastAPI-Users API |
| Dashboard | 需定制 | 统计图表、快速操作 |
| 任务列表 | 需定制 | 查看任务历史 |
| API Key | 需新写 | 查看/重置 API Key |
| 充值中心 | 需新写 | 选择金额、支付方式 |
| 充值历史 | 需定制 | 充值记录列表 |
| 个人设置 | 模板提供 | 修改密码等 |

### 10.2 Dashboard 设计

```
┌─────────────────────────────────────────────────────────────────┐
│  Dashboard                                   👤 user@email.com  │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐            │
│  │   💰 余额     │ │   📊 今日任务 │ │   ✅ 成功率   │            │
│  │   $10.50    │ │    1,234     │ │    98.5%    │            │
│  └──────────────┘ └──────────────┘ └──────────────┘            │
│                                                                 │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │                     使用量趋势图                          │   │
│  │     📈 [=========================================]       │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                 │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │  最近任务                                                  │   │
│  │  ID          类型         状态      耗时     创建时间       │   │
│  │  abc123     RecaptchaV2   ✅ 完成   3.2s    10:30:45      │   │
│  │  def456     RecaptchaV2   ✅ 完成   2.8s    10:30:40      │   │
│  │  ghi789     RecaptchaV2   ❌ 失败   -       10:30:35      │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### 10.3 充值页面设计

```
┌─────────────────────────────────────────────────────────────────┐
│  我的账户                                                        │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  当前余额: 💰 $10.50 USD                                        │
│  预计可完成约 3,515 次验证码识别                                  │
│                                                                 │
│  快速充值:                                                       │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐          │
│  │  $10.00  │ │  $20.00  │ │  $50.00  │ │ $100.00  │          │
│  │          │ │  🔥热门  │ │          │ │  💎推荐  │          │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘          │
│                                                                 │
│  自定义金额: [$        ] USD  (最低 $5)                         │
│                                                                 │
│  支付方式:                                                       │
│  (•) 💳 信用卡/借记卡                                           │
│  ( ) 🅿️  PayPal                                                 │
│  ( ) ₿  加密货币                                                │
│                                                                 │
│  优惠信息:                                                       │
│  🎁 首次充值赠送 10%                                             │
│  🎉 单次充值 ≥ $50 赠送 5%                                      │
│  💎 单次充值 ≥ $100 赠送 10%                                    │
│                                                                 │
│                                         [立即充值 →]            │
└─────────────────────────────────────────────────────────────────┘
```

### 10.4 用户认证系统

基于 FastAPI-Users 框架实现，自动提供：

| 功能 | API 端点 | 说明 |
|------|----------|------|
| JWT 登录 | POST /auth/jwt/login | 返回 access_token |
| 登出 | POST /auth/jwt/logout | 需认证 |
| 用户注册 | POST /auth/register | 自动发送验证邮件 |
| 忘记密码 | POST /auth/forgot-password | 发送重置邮件 |
| 重置密码 | POST /auth/reset-password | 使用 token 验证 |
| 请求验证邮件 | POST /auth/request-verify-token | 重新发送验证 |
| 邮箱验证 | POST /auth/verify | 使用 token 验证 |
| 获取当前用户 | GET /users/me | 需认证 |
| 更新用户信息 | PATCH /users/me | 需认证 |

**OAuth 支持**（可选）：
- Google OAuth
- GitHub OAuth

---

## 11. 部署方案

### 11.1 Docker Compose 架构

```
┌─────────────────────────────────────────────────────────┐
│                    docker-compose                        │
│                                                         │
│  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐   │
│  │   API   │  │ Worker  │  │  Redis  │  │   PG    │   │
│  │ :3000   │  │         │  │  :6379  │  │  :5432  │   │
│  └─────────┘  └─────────┘  └─────────┘  └─────────┘   │
│                                                         │
│  ┌─────────────────────────────────────────────────┐   │
│  │                  Nginx (:80/:443)                │   │
│  └─────────────────────────────────────────────────┘   │
│                                                         │
└─────────────────────────────────────────────────────────┘
```

### 11.2 环境变量

| 变量 | 说明 | 示例 |
|------|------|------|
| SECRET_KEY | JWT 密钥 | 随机生成 |
| DATABASE_URL | 数据库连接 | postgresql+asyncpg://... |
| REDIS_URL | Redis 连接 | redis://redis:6379/0 |
| SMTP_* | 邮件配置 | - |
| STRIPE_* | 支付配置 | - |
| SAM2_* | AI 服务配置 | - |

### 11.3 扩展方案

- **水平扩展**: 增加 API 和 Worker 实例
- **浏览器集群**: 独立部署浏览器池服务
- **数据库读写分离**: 主从架构

---

## 12. 开发工期估算

基于使用 FastAPI-Users + SQLAdmin + Naive UI Admin 框架：

| 模块 | 原始估算 | 框架节省 | 实际估算 |
|------|---------|---------|---------|
| 用户认证系统 | 3-5 天 | 90% | 0.5 天 |
| 管理后台 | 5-7 天 | 80% | 1 天 |
| 前端脚手架 | 3-5 天 | 80% | 1 天 |
| 业务 API | 3-4 天 | - | 3-4 天 |
| 验证码求解核心 | 7-10 天 | - | 7-10 天 |
| AI 集成 | 3-5 天 | - | 3-5 天 |
| 支付集成 | 2-3 天 | - | 2-3 天 |
| 前端定制页面 | 3-4 天 | - | 3-4 天 |
| 测试和调试 | 3-5 天 | - | 3-5 天 |
| **总计** | **32-48 天** | - | **24-34 天** |

---

## 13. 后续扩展

### 13.1 验证码类型扩展
- hCaptcha 支持
- FunCaptcha 支持
- 图片验证码 OCR

### 13.2 功能扩展
- 批量任务 API
- 回调通知 (Webhook)
- 子账户管理
- API 使用分析

### 13.3 性能优化
- 浏览器集群
- AI 模型本地部署
- 结果缓存

---

## 附录 A: 2captcha API 兼容说明

本系统兼容 2captcha API 格式，方便现有用户迁移：

**提交任务 (in.php)**:
```
GET /in.php?key=API_KEY&method=userrecaptcha&googlekey=SITE_KEY&pageurl=URL
返回: OK|TASK_ID 或 ERROR_CODE
```

**获取结果 (res.php)**:
```
GET /res.php?key=API_KEY&action=get&id=TASK_ID
返回: OK|TOKEN 或 CAPCHA_NOT_READY 或 ERROR_CODE
```

---

## 附录 B: 参考资源

- [FastAPI 文档](https://fastapi.tiangolo.com/)
- [FastAPI-Users 文档](https://fastapi-users.github.io/fastapi-users/)
- [SQLAdmin 文档](https://aminalaee.dev/sqladmin/)
- [Naive UI Admin 模板](https://github.com/jekip/naive-ui-admin)
- [Playwright 文档](https://playwright.dev/python/)
- [arq 文档](https://arq-docs.helpmanual.io/)
- [SAM2 模型](https://segment-anything.com/)
