"""官方 API 插件（OAuth 令牌 / API Key）。

- 令牌只从环境变量读取（不写进配置文件、不进数据库）；
- 没有令牌：不发任何请求，标记“等待授权”；
- 收到 401/403：停止，标记“等待授权”，直到你本人重新授权后执行
  `python -m collector auth-done <来源名>`；
- 不尝试伪造身份、不借用他人账号。

配置示例：
    plugin: oauth_api
    options:
      url: https://open-api.example.com/v1/products/stats
      token_env: EXAMPLE_API_TOKEN        # 你在官方开发者后台授权后拿到的令牌
      auth_header: Authorization          # 默认 Authorization
      auth_scheme: Bearer                 # 默认 Bearer；API Key 型可写成空字符串
      ...其余与 json_api 相同
"""

from __future__ import annotations

import os

from collector.errors import AuthRequired
from collector.plugins.base import register
from collector.plugins.json_api import JsonApiPlugin


@register("oauth_api")
class OAuthApiPlugin(JsonApiPlugin):
    default_respect_robots = False  # 官方 API 由授权协议约束，不按网页爬虫的 robots.txt 处理

    def validate_options(self) -> None:
        super().validate_options()
        self.require_options("token_env")

    def _token(self) -> str | None:
        return os.environ.get(self.options["token_env"]) or None

    def check_ready(self) -> None:
        if not self._token():
            raise AuthRequired(
                f"缺少授权令牌：请先在官方开发者后台完成授权，再把令牌放进环境变量 "
                f"{self.options['token_env']}，然后执行 auth-done"
            )

    def auth_headers(self) -> dict[str, str]:
        token = self._token() or ""
        scheme = self.options.get("auth_scheme", "Bearer")
        header = self.options.get("auth_header", "Authorization")
        return {header: f"{scheme} {token}".strip()}
