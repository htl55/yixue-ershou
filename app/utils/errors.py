"""统一业务异常：视图/服务层抛出 AppError，由全局异常处理器转为友好页面或 JSON。"""


class AppError(Exception):
    def __init__(self, message: str, status: int = 400, code: str = "BAD_REQUEST"):
        super().__init__(message)
        self.message = message
        self.status = status
        self.code = code
