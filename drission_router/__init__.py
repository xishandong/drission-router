"""
DrissionRouter - 基于 DrissionPage 的浏览器请求拦截与路由库

一个强大的浏览器网络请求拦截工具，支持修改请求/响应、抛弃请求等功能。
"""

import base64
import fnmatch
import json
from typing import Union, Callable, Literal

from DrissionPage import ChromiumPage
from DrissionPage.items import ChromiumTab
from loguru import logger

# 抛弃的错误原因
ErrorReason = Literal[
    "Failed", "Aborted", "TimedOut", "AccessDenied", "ConnectionClosed", "ConnectionReset",
    "ConnectionRefused", "ConnectionAborted", "ConnectionFailed", "NameNotResolved",
    "InternetDisconnected", "AddressUnreachable", "BlockedByClient", "BlockedByResponse"
]


class DrissionRouterRequest:
    """
    DrissionRouter 的请求对象
    
    封装了浏览器拦截到的网络请求，提供继续、修改、抛弃等操作。
    """
    
    def __init__(
        self,
        page_or_tab: Union[ChromiumPage, ChromiumTab],
        status,
        request_id,
        request,
        response_headers,
        resource_type
    ):
        """
        DrissionRouter 的请求对象
        
        :param page_or_tab: 传入当前的访问页面
        :param status: 请求的状态码，int 类型或者 None，如果是 None 则只可做抛弃或者修改请求操作
        :param request_id: 请求的唯一 id
        :param request: 请求对象，包含 url，method，headers 等
        :param response_headers: 响应的响应头
        :param resource_type: 请求的资源类型，例如 XHR 等，可用于过滤请求
        """
        self.page_or_tab = page_or_tab
        self.status = status
        self.request_id = request_id
        self.request = request
        self.response_headers = response_headers
        self.resource_type = resource_type

    def continue_(self, url=None, method=None, post_data=None, headers=None, intercept_response=None):
        """
        继续发送请求，可以设置修改或者拦截响应
        
        :param url: 如果修改 url，传入即可
        :param method: 如果修改请求的方法，传入即可，"GET", "POST"等
        :param post_data: 请求体，如需修改传入即可，可以是 dict 或者 str
        :param headers: 如过修改请求头，传入即可，可以是 dict 或者 list
        :param intercept_response: bool 类型，是否修改响应体，如果传入 True，那么回调方法会执行两次
        :return:
        """
        params = {"requestId": self.request_id}

        if url is not None:
            params["url"] = url

        if method is not None:
            params["method"] = method

        if post_data is not None:
            if isinstance(post_data, dict):
                post_data = json.dumps(post_data)
            elif isinstance(post_data, str):
                pass
            else:
                raise ValueError("post_data 必须是 dict 或者 string")
            byte_data = post_data.encode('utf-8')
            base64_encoded = base64.b64encode(byte_data)
            base64_string = base64_encoded.decode('utf-8')
            params["postData"] = base64_string
            params["postDataEntries"] = [{"bytes": base64_string}]

        if headers is not None:
            if isinstance(headers, dict):
                headers = [{"name": k, "value": v} for k, v in headers.items()]
            elif isinstance(headers, list):
                pass
            else:
                raise ValueError("headers 只能是 dict 或者 list[dict]")
            params["headers"] = headers

        params['interceptResponse'] = True if intercept_response else False

        call = self.page_or_tab.driver.run("Fetch.continueRequest", **params)
        assert isinstance(call, dict) and call.get('error') is None, f"Fetch.continueRequest 执行 cdp 命令失败：{call}"

    def fulfill(self, response_code=None, body=None):
        """
        修改响应体
        
        :param response_code: 响应体的响应码
        :param body: 需要修改的响应体本身
        :return:
        """
        if self.status and self.response_headers:
            params = {"requestId": self.request_id, "responseHeaders": self.response_headers}

            if response_code is not None:
                params["responseCode"] = response_code
            if body:
                if isinstance(body, dict):
                    body = json.dumps(body)
                byte_data = body.encode('utf-8')
                base64_encoded = base64.b64encode(byte_data)
                base64_string = base64_encoded.decode('utf-8')
                params["body"] = base64_string

            call = self.page_or_tab.driver.run("Fetch.fulfillRequest", **params)
            assert isinstance(call, dict) and call.get('error') is None, f"Fetch.fulfillRequest 执行 cdp 命令失败：{call}"
        else:
            self.continue_(intercept_response=True)

    def abort(self, error_reason: ErrorReason):
        """
        抛弃请求
        
        :param error_reason: 抛弃的请求原因，可见 ErrorReason
        :return:
        """
        call = self.page_or_tab.driver.run("Fetch.failRequest", requestId=self.request_id, errorReason=error_reason)
        assert isinstance(call, dict) and call.get('error') is None, f"Fetch.failRequest 执行 cdp 命令失败：{call}"

    def get_response(self, is_auto_fill_response: bool = True) -> str:
        """
        获取请求的响应，如果没有手动先执行 continue_ 方法，那么该方法默认自动填充原始响应
        
        :param is_auto_fill_response: 是否自动填充响应
        :return: 响应体字符串
        """
        if not self.status:
            self.continue_(intercept_response=True)
            return ""
        else:
            response = self.page_or_tab.driver.run("Fetch.getResponseBody", requestId=self.request_id)
            body = response.get("body")
            if body:
                data = base64.b64decode(body).decode('utf-8')
                if is_auto_fill_response:
                    self.fulfill(response_code=self.status, body=data)
                else:
                    logger.warning("没有设置自动填充响应，别忘记手动在回调函数填充响应体不然请求不会传到浏览器里")
                return data
            else:
                if is_auto_fill_response:
                    self.fulfill(response_code=self.status, body="")
                else:
                    logger.warning("没有设置自动填充响应，别忘记手动在回调函数填充响应体不然请求不会传到浏览器里")
                return ""

    @property
    def url(self) -> str:
        """获取请求的 url"""
        return self.request.get('url')

    @property
    def method(self) -> str:
        """获取请求的方法"""
        return self.request.get('method')

    @property
    def post_data(self):
        """获取请求的请求体"""
        return self.request.get('postData', {})

    @property
    def headers(self) -> dict:
        """获取请求头"""
        return self.request.get("headers", {})


class DrissionRouter:
    """
    DrissionRouter 主类
    
    提供浏览器网络请求拦截、修改、抛弃等功能。
    """
    
    def __init__(self, page_or_tab: Union[ChromiumPage, ChromiumTab]):
        """
        DrissionRouter 的入口
        
        :param page_or_tab: 传入的 chromium 的 Page 或者 Tab
        """
        self.page_or_tab = page_or_tab
        self.url_fun_map = {}  # 存放回调函数与 url 的映射表
        self.kwargs_map = {}  # 存放回调函数的参数与 url 的映射表

    def _intercept_request(self, url_patterns: list):
        """
        设置拦截的链接
        
        :param url_patterns: list
        :return:
        """
        # 设置请求被暂停时的回调函数
        self.page_or_tab.driver.set_callback("Fetch.requestPaused", self._callback_func)
        # 设置需要拦截的请求
        call = self.page_or_tab.driver.run("Fetch.enable", patterns=url_patterns)
        assert isinstance(call, dict) and call.get('error') is None, f"Fetch.enable 执行 cdp 命令失败：{call}"

    def _callback_func(self, **kwargs):
        """
        管理所有的回调函数以及对应关系
        
        :param kwargs:
        :return:
        """
        status = kwargs.get("responseStatusCode")
        request_id = kwargs['requestId']
        resourceType = kwargs.get("resourceType")
        request = kwargs['request']
        url = request['url']
        responseHeaders = kwargs.get("responseHeaders")
        
        request_obj = DrissionRouterRequest(
            page_or_tab=self.page_or_tab,
            status=status,
            request_id=request_id,
            request=request,
            response_headers=responseHeaders,
            resource_type=resourceType
        )

        for key in self.url_fun_map.keys():
            if fnmatch.fnmatch(url, key) or key in url:
                callback = self.url_fun_map[key]
                kwargs = self.kwargs_map.get(key, {})
                callback(request_obj, **kwargs)
                break

    def intercept(self, url: str, callback: Callable, **kwargs):
        """
        设置拦截的对象
        
        :param url: 可接受 * 等的通配符
        :param callback: 回调函数，回调函数第一个参数是 DrissionRouterRequest
        :param kwargs: 回调函数的其他参数
        :return:
        """
        self.url_fun_map[url] = callback
        self.kwargs_map[url] = kwargs

    def start_intercept(self):
        """
        开始启动拦截器
        :return:
        """
        url_patterns = []
        for key in self.url_fun_map.keys():
            url_patterns.append({"urlPattern": key})
        self._intercept_request(url_patterns)

    def end_intercept(self):
        """
        终止拦截器
        :return:
        """
        self.page_or_tab.driver.run("Fetch.disable")
        self.url_fun_map.clear()
        self.kwargs_map.clear()


__version__ = "1.0.0"
__author__ = "xishandong"
__all__ = ["DrissionRouter", "DrissionRouterRequest", "ErrorReason"]
