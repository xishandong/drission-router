"""
DrissionRouter 基础使用示例
"""

from DrissionPage import ChromiumPage
from drission_router import DrissionRouter


def example_basic_intercept():
    """基础拦截示例"""
    page = ChromiumPage()
    router = DrissionRouter(page)
    
    def log_request(request):
        print(f"📝 请求：{request.method} {request.url}")
        request.continue_()
    
    router.intercept("*", log_request)
    router.start_intercept()
    
    page.get("https://www.example.com")
    router.end_intercept()


def example_modify_request():
    """修改请求示例"""
    page = ChromiumPage()
    router = DrissionRouter(page)
    
    def modify_headers(request):
        if "api" in request.url:
            print(f"🔧 修改请求头：{request.url}")
            request.continue_(
                headers={**request.headers, "X-Custom-Header": "DrissionRouter"}
            )
        else:
            request.continue_()
    
    router.intercept("*", modify_headers)
    router.start_intercept()
    
    page.get("https://httpbin.org/headers")
    router.end_intercept()


def example_block_resources():
    """屏蔽资源示例"""
    page = ChromiumPage()
    router = DrissionRouter(page)
    
    def block_resources(request):
        if request.resource_type in ["Image", "Stylesheet", "Font"]:
            print(f"🚫 屏蔽：{request.url}")
            request.abort("BlockedByClient")
        else:
            request.continue_()
    
    router.intercept("*", block_resources)
    router.start_intercept()
    
    page.get("https://www.example.com")
    router.end_intercept()


def example_mock_api():
    """Mock API 响应示例"""
    page = ChromiumPage()
    router = DrissionRouter(page)
    
    def mock_api(request):
        print(f"🎭 Mock API: {request.url}")
        request.fulfill(
            response_code=200,
            body={"status": "success", "mocked": True, "url": request.url}
        )
    
    router.intercept("*api.example.com/*", mock_api)
    router.start_intercept()
    
    # 实际使用时替换为真实 URL
    # page.get("https://api.example.com/users")
    
    router.end_intercept()


def example_log_to_file():
    """记录请求到文件示例"""
    import json
    from datetime import datetime
    
    page = ChromiumPage()
    router = DrissionRouter(page)
    
    def log_to_file(request):
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "url": request.url,
            "method": request.method,
            "resource_type": request.resource_type,
        }
        
        with open("request_log.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(log_entry, ensure_ascii=False) + "\n")
        
        request.continue_()
    
    router.intercept("*", log_to_file)
    router.start_intercept()
    
    page.get("https://www.example.com")
    router.end_intercept()


if __name__ == "__main__":
    print("DrissionRouter 使用示例")
    print("=" * 40)
    print("\n请选择要运行的示例：")
    print("1. 基础拦截 (example_basic_intercept)")
    print("2. 修改请求 (example_modify_request)")
    print("3. 屏蔽资源 (example_block_resources)")
    print("4. Mock API (example_mock_api)")
    print("5. 记录日志 (example_log_to_file)")
    
    # 取消注释以运行示例
    # example_basic_intercept()
    # example_modify_request()
    # example_block_resources()
    # example_mock_api()
    # example_log_to_file()
