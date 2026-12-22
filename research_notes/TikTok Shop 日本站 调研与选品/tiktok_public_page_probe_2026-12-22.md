# TikTok Shop 日本站公开网页试探（2026-12-22）

**结论：此路不通，已按规则熔断，不再重试。**

TikTok 网页把我们识别成了机器人，返回的是安全验证页或没有商品的空壳页。日本站的商品目前只在 App 里看得到。

## 做法

- 环境放行了 `www.tiktok.com` 和 `shop.tiktok.com` 两个域名（用户 2026-12-22 批准）。
- 用普通 Chromium（Playwright）打开，不伪装、不登录、不换 IP。
- 每页间隔 8–12 秒，一共只打开了 3 个页面。

## 结果

| 页面 | 返回 | 判定 |
|---|---|---|
| `https://shop.tiktok.com/jp/c`（日本站帮助页） | 200，标题「Security Check」，是人机验证页 | **验证码 → 熔断 shop.tiktok.com** |
| `https://www.tiktok.com/shop/jp` | 200，空页面，只有一段需要浏览器执行的 proof-of-work 校验脚本（`ssr-challenge-config`） | 机器人校验，不执行、不绕过 |
| `https://www.tiktok.com/shop/jp/s/ペプラム`（猜的搜索地址） | 200，只有页头页脚和 FAQ，没有任何商品 | 页面数据里写明 `is_bot: true`、`crawler_purpose: headless`、`real_region_source: BOT_DEFAULT_REGION`（被当作美国机器人）；没识别出 jp 区域路径 |

FAQ 原文：TikTok Shop 的入口是「In-App: Open TikTok and tap the "Shop" tab」，也就是说日本站商品在 App 里浏览。

## 为什么停

要想拿到商品数据，就得做下面这些事，都违反用户 2026-12-13 定的采集规则：
- 隐藏无头浏览器特征（反检测浏览器）；
- 执行或破解校验、验证码；
- 用日本 IP 代理。

规则原文：出现验证码、人机验证就熔断；不使用打码平台、反检测浏览器或代理池绕过。另外，TikTok 服务条款也禁止自动采集。

## 替代路线

1. 用户免费注册 Kalodata、FastMoss 或 TikTok Business（Creative Center Top Products），自己导出 CSV，走采集器的 `manual_import` 导入。
2. 乐天官方 API（免费 App ID），代替被拒的 ranking.rakuten.co.jp。

**2026-12-22 用户决定：两条都不做，不再拉外部数据**（用户原话：「算了 不拉了 api要钱」）。

- 查到的资料都说乐天 API 免费，没找到收费的说法，已告诉用户。
- 选品依据维持现状：日本流行趋势、乐天价格和评价、用户的售价表、乐天差评。
- TikTok 日本站本身的需求，改为用首批小批量测款（每款 30–60 件）的实际销售来验证。

原始页面（诊断样本）保存在会话临时目录，没有入库。
