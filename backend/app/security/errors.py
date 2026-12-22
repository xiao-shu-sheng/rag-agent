class AuthError(Exception):
    def __init__(self, status_code: int, detail: str) -> None:
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


class InvalidToken(AuthError):
    def __init__(self) -> None:
        super().__init__(401, "访问令牌无效或已过期")


class CacheUnavailable(AuthError):
    def __init__(self) -> None:
        super().__init__(503, "认证缓存暂不可用")


class EmailDeliveryError(AuthError):
    def __init__(self) -> None:
        super().__init__(502, "验证码邮件发送失败，请稍后重试")
