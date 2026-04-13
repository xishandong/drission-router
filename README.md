# DrissionRouter

基于 DrissionPage 的浏览器请求拦截与路由库。

## 功能特性

- 🎯 **请求拦截** - 拦截浏览器发出的网络请求
- ✏️ **修改请求** - 修改 URL、方法、请求头、请求体
- 📝 **修改响应** - 修改响应状态码和响应体
- 🚫 **抛弃请求** - 阻止特定请求发送
- 🔀 **请求路由** - 根据 URL 模式路由到不同处理函数

## 安装

```bash
pip install DrissionPage loguru
```

## 快速开始

```python
from DrissionPage import ChromiumPage
from drission_router import DrissionRouter

# 创建浏览器页面
page = ChromiumPage()

# 创建路由器
router = DrissionRouter(page)

# 定义拦截回调函数
def handle_api_request(request):
    """处理 API 请求"""
    print(f"拦截到请求：{request.url}")
    print(f"请求方法：{request.method}")
    print(f"请求头：{request.headers}")
    
    # 获取响应
    response = request.get_response()
    print(f"响应内容：{response}")
    
    # 继续请求
    request.continue_()

# 注册拦截规则
router.intercept("*api.example.com/*", handle_api_request)

# 启动拦截
router.start_intercept()

# 访问网页
page.get("https://example.com")

# 停止拦截
router.end_intercept()
```

## 高级用法

### 修改请求

```python
def modify_request(request):
    # 修改请求 URL
    request.continue_(url="https://new-url.com/api")
    
    # 修改请求方法
    request.continue_(method="POST")
    
    # 修改请求头
    request.continue_(headers={"Authorization": "Bearer token"})
    
    # 修改请求体
    request.continue_(post_data={"key": "value"})
```

### 修改响应

```python
def modify_response(request):
    # 获取原始响应
    original = request.get_response()
    
    # 修改响应
    request.fulfill(
        response_code=200,
        body={"status": "success", "data": "modified"}
    )
```

### 抛弃请求

```python
def block_request(request):
    # 抛弃请求
    request.abort("BlockedByClient")
    
    # 可用的错误原因:
    # "Failed", "Aborted", "TimedOut", "AccessDenied",
    # "ConnectionClosed", "ConnectionReset", etc.
```

### 多规则拦截

```python
router.intercept("*api.example.com/v1/*", handle_v1_api)
router.intercept("*api.example.com/v2/*", handle_v2_api)
router.intercept("*.css", lambda r: r.abort("AccessDenied"))
router.intercept("*.jpg", lambda r: r.abort("AccessDenied"))

router.start_intercept()
```

### 传递额外参数

```python
def handler_with_params(request, token, timeout):
    request.continue_(headers={"Authorization": f"Bearer {token}"})

router.intercept("*api.example.com/*", handler_with_params, token="xxx", timeout=30)
```

## DrissionRouterRequest API

### 属性

| 属性 | 类型 | 说明 |
|------|------|------|
| `url` | str | 请求 URL |
| `method` | str | 请求方法 |
| `post_data` | dict | 请求体 |
| `headers` | dict | 请求头 |
| `status` | int | 响应状态码 |
| `resource_type` | str | 资源类型 |

### 方法

| 方法 | 说明 |
|------|------|
| `continue_()` | 继续请求，可修改参数 |
| `fulfill()` | 修改响应 |
| `abort()` | 抛弃请求 |
| `get_response()` | 获取响应体 |

## 注意事项

1. **响应填充** - 如果调用了 `get_response()` 但没有设置 `is_auto_fill_response=False`，会自动填充响应
2. **拦截时机** - 必须在页面导航前调用 `start_intercept()`
3. **通配符** - URL 模式支持 `*` 通配符匹配
4. **CDP 命令** - 底层使用 Chrome DevTools Protocol 的 Fetch 域

## 示例项目

### 屏蔽广告请求

```python
def block_ads(request):
    request.abort("BlockedByClient")

router.intercept("*ads.*", block_ads)
router.intercept("*google-analytics.*", block_ads)
router.start_intercept()
```

### API Mock

```python
def mock_api(request):
    request.fulfill(
        response_code=200,
        body={"status": "ok", "mocked": True}
    )

router.intercept("*api.example.com/user/*", mock_api)
router.start_intercept()
```

### 请求日志记录

```python
import json
from datetime import datetime

def log_request(request):
    log_entry = {
        "time": datetime.now().isoformat(),
        "url": request.url,
        "method": request.method,
        "headers": request.headers,
    }
    with open("request_log.jsonl", "a") as f:
        f.write(json.dumps(log_entry) + "\n")
    request.continue_()

router.intercept("*", log_request)
router.start_intercept()
```

## License

MIT License

## 贡献

欢迎提交 Issue 和 Pull Request！
