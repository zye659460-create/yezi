from collector.plugins.base import PLUGINS, PluginContext, SourcePlugin, get_plugin_class, register

# 导入内置插件，让它们注册到 PLUGINS
from collector.plugins import html_page, json_api, manual_import, oauth_api  # noqa: E402,F401

__all__ = ["PLUGINS", "PluginContext", "SourcePlugin", "get_plugin_class", "register"]
