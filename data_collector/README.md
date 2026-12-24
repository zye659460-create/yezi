# 数据采集器：插件化数据源 + 云端 PostgreSQL + 定时任务 + 可验证的判断器

用途：定时从多个来源采集“热度/销量/搜索指数”这类数值，存进云端 PostgreSQL。
它只做两件事：采到的数据要可信，采不到的时候要说清楚。

它的原则：

- **只退让，不绕过**：遇到限流就放慢，遇到 401/403 就停下等你授权，遇到验证码就熔断。不伪装身份，不用代理池、打码平台或反检测浏览器。
- **采不到就是采不到**：错误页面、改版页面、解析失败的值，绝不当成“热度为 0”写进数据库。缺失的时间段不插值、不补假数据。
- **白盒**：每个判断都有规则编号和证据数值。规则在 `config/judge_rules.yaml` 表格里，改表就能调整。有一套“标准答案”随时复核判断器准不准。

---

## 1. 五分钟上手（本地试用，不需要数据库）

```bash
cd data_collector
```

```bash
python3 -m venv .venv
```

```bash
source .venv/bin/activate
```

（Windows 用 `.venv\Scripts\activate`）

```bash
pip install -r requirements.txt
```

```bash
python -m collector init-db
```

没设置 `DATABASE_URL` 时，会自动用本地文件 `collector.db`（SQLite），仅供试用。

导入一份示例数据，看看效果：

```bash
mkdir -p inbox/manual_inbox && cp examples/sample_export.csv inbox/manual_inbox/
```

```bash
python -m collector run manual_inbox
```

输出类似：`[manual_inbox] 成功：接受 3 条，隔离 0 条，拒收 1 条｜判断记录 #1`。
示例里 P004 的数值是 `--`，所以被拒收，而不是写成 0。查看原因：

```bash
python -m collector judge-explain 1
```

```bash
python -m collector latest product_heat
```

```bash
python -m collector status
```

## 2. 接云端 PostgreSQL（Supabase）

**Windows 用户直接看 [QUICKSTART_SUPABASE.md](QUICKSTART_SUPABASE.md)**：双击 `1_setup.bat` → `2_demo.bat` → `3_import.bat` 三步跑通。

命令行方式：

```bash
python -m collector setup-db
```

向导会让你粘贴 Supabase 的连接串（Connect → URI → Session pooler），在隐藏输入框里输入密码。它会自动转义密码里的特殊字符、加上加密连接参数、测试连接，成功后才保存到 `.env` 并建表。
程序每次启动都会自动读取 `.env`。连不上时会给出中文原因和建议。之后随时可以检查：

```bash
python -m collector check-db
```

其他 PostgreSQL（Neon、阿里云 RDS……）也一样，或者直接设置环境变量 `DATABASE_URL`。
`init-db` 会建好 7 张表和视图 `latest_records_v`。这个视图给出每个条目最新的可信数值，并带“数据已过期”标记，可以直接接飞书多维表格、Metabase 等看板。
在 PostgreSQL 上，所有表都会开启行级安全（RLS），这样 Supabase 自带的网页 API 读写不到这些表。

## 3. 定时运行（三选一）

| 方式 | 适合 | 怎么做 |
|---|---|---|
| GitHub Actions | 不想买服务器 | 把 `deploy/github-actions-collector.yml` 复制到 `.github/workflows/`，在仓库 Secrets 里填 `DATABASE_URL` |
| 云服务器 cron | 已有服务器 | 参考 `deploy/crontab.example`，每 10 分钟执行一次 `run-due` |
| 常驻进程 | 本地电脑临时跑 | `python -m collector schedule --tick 60` |

`run-due` 只跑“到点了”的来源，每个来源自己的间隔写在 `config/sources.yaml` 的 `interval_minutes`。
同一来源不会被两个任务同时运行（有运行锁）。

## 4. 遇到问题时它会怎么做

| 情况 | 它的动作 | 你在哪里看到 |
|---|---|---|
| **HTTP 429 请求过于频繁** | 读取 `Retry-After`，按指数退避（2、4、8 秒……加随机间隔）最多重试 2 次。服务器要求等太久（超过 60 秒）就本次放弃，记下“某时之前不请求”，并把这个来源的调度间隔翻倍（最多 8 倍，成功一次减半）。不会立即反复请求。 | `status` 的“降频”列；`runs` |
| **401 / 403 / 缺令牌 / 要求登录** | 立刻停止，记录原因，标记“等待授权”。之后一次都不请求。官方 API 的令牌由你本人在官方后台授权后放进环境变量，再执行 `auth-done <来源>` | `status` 的“授权”列和说明 |
| **验证码 / 人机验证** | 熔断：暂停该来源（默认 24 小时，可设为必须人工解除），保留最后一次成功的数据，标记“数据已过期”，保存验证页原文作为诊断样本。冷却期满后只试探一次，失败则冷却期翻倍 | `status`；`latest` 的“新鲜度”；`diagnostics` |
| **页面结构变化** | 解析器发现选择器找不到数据或大部分字段缺失，就标记异常，保存页面样本，不写入任何数值。连续 3 次后熔断。修好选择器后执行 `reset <来源>` | `diagnostics --show <编号> --out page.html`（用浏览器打开对照） |
| **单个数值解析不出来** | 只拒收那一条（值为空，绝不当 0）。页面上明确写着 0 的才记为 0 | `judge-explain <编号>` |
| **公开页面暂时不可用**（5xx、超时、断网） | 少量退避重试；仍失败就切换到配置的回退来源（其他公开来源，或你合法导出放进 inbox 的 CSV/JSON/HTML）。数据管道继续运行 | `run` 输出里的 “↳ 作为…的回退” |
| **连续失败** | 记录错误类型、连续失败次数、最后成功时间、缺口时段。恢复后，能按时间段查询的来源（`window_params: true`）自动补采缺口；只有实时快照的来源把缺口标为“无法补采”，不伪造数据 | `status`；`gaps` |

数据库本身也有保险：`records.value` 列不允许为空。

## 5. 判断器：怎么用、怎么反馈、怎么复核

每批数据入库前都会经过判断器，结论有三种：

- **ACCEPT 接受**：进入“最新数据”。
- **QUARANTINE 隔离**：存进数据库但不进入“最新数据”，等你确认。例如一直几千的热度突然变 0、暴涨 20 倍以上、条数骤降。
- **REJECT 拒收**：不入库。例如验证码页、空页面、数值没解析出来、时间在未来。

规则在 `config/judge_rules.yaml` 里，每条都有编号、说明和阈值。

```bash
python -m collector judgments
```

```bash
python -m collector judge-explain 12
```

`judge-explain` 会列出命中的规则和证据，例如 `R04_ZERO_AFTER_HIGH 第3条 item=P001：…｜证据：value=0，history_median=5000`。
它还会按当前规则重放当时的输入，所以改了规则可以立刻看到结论变化。

**发现判错了怎么办**（反馈闭环）：

1. 标注正确结论：`python -m collector feedback 12 --label QUARANTINE --note "这是活动预告页"`
2. 复核：`python -m collector judge-eval --with-feedback`。会逐条对照 `golden/judge_cases.yaml` 里的标准答案和你的人工标注，输出通过率和混淆矩阵。
3. 有不通过的，就改 `config/judge_rules.yaml` 里的阈值或页面标记，重跑第 2 步，直到全部通过。
4. 典型的错例可以写进 `golden/judge_cases.yaml`，以后改规则时就不会把它改坏。

## 6. 加一个新数据源

**大多数情况只改配置**：在 `config/sources.yaml` 里复制一个示例，改 URL、选择器或 JSON 路径。内置 4 种插件：

| 插件 | 用途 | 能否补采 |
|---|---|---|
| `html_page` | 公开 HTML 页面，CSS 选择器取值 | 否（快照） |
| `json_api` | 公开 JSON 接口 | `window_params: true` 时可以 |
| `oauth_api` | 官方 API（OAuth / API Key，令牌只从环境变量读） | 同上 |
| `manual_import` | 你导出的 CSV / JSON / HTML，放进 inbox 文件夹 | — |

**需要特殊解析时写插件**：新建一个 Python 文件，继承 `SourcePlugin`，实现 `fetch(window)`，然后在配置里写 `plugin: 你的模块:类名`。
插件里所有网络请求都用 `self.ctx.fetcher.get(...)`，这样限流、验证码、授权的处理会自动生效。
遇到问题就抛 `collector.errors` 里对应的错误（如 `StructureChanged`），不要自己吞掉，也不要返回 0。

启用公开页面来源前，请先确认对方的 robots.txt 和服务条款允许采集（采集器默认遵守 robots.txt）。

## 7. 日常排查命令

| 命令 | 作用 |
|---|---|
| `status` | 每个来源：正常/熔断/试探中、是否等待授权、最后成功时间、连续失败次数、最近错误、降频倍数、数据是否过期 |
| `runs --source X` | 每次运行：状态、错误类型、HTTP 状态码、请求次数、接受/隔离/拒收条数 |
| `gaps` | 缺口时段：待补采 / 已补采 / 无法补采 |
| `diagnostics` / `diagnostics --show 3 --out page.html` | 出问题时保存的原始页面 |
| `reset X` | 修好后手动解除熔断（不影响授权和限流状态） |
| `auth-done X` | 你本人完成授权后，解除“等待授权” |

## 8. 运行测试

```bash
python -m pytest -q
```

测试用假网站和假时钟，几秒跑完，覆盖上面表格里的每一种情况。
设置 `TEST_DATABASE_URL`（指向一个可以清空的测试库）时，会在 PostgreSQL 上再跑一遍：

```bash
TEST_DATABASE_URL="postgresql://..." python -m pytest -q
```

## 9. 文件结构

```
config/sources.yaml        数据源配置（间隔、回退、熔断阈值）
config/judge_rules.yaml    判断规则表 + 验证码/登录墙/错误页的识别标记
golden/                    判断器的标准答案集和页面样本
collector/http.py          礼貌抓取器（Retry-After、退避、robots.txt、401/403/验证码识别）
collector/runner.py        调度与错误处理（熔断、等待授权、回退、缺口、补采）
collector/plugins/         数据源插件
collector/judge/           判断器（页面识别、规则、复核）
collector/storage/         数据库表结构与读写
deploy/                    GitHub Actions、cron 模板
tests/                     自动化测试
```

## 10. 选品抓取与筛选（selection）

抓乐天女装 11 个类目的公开页面（每类当天销量前 100），按款式汇总，再套红线、运费、毛利、过季和 100 分评分；再给通过的款式补 1688 公开货源价（每次 2 类），最后出一份 Excel。

**Windows：双击 `4_select.bat`**。第一次会自动装依赖，抓一轮约 5 分钟，结果在 `out\日期\款式筛选.xlsx`。不需要数据库。

命令行：

```bash
python -m selection run
```

**判断 1688 候选：** 把 `examples/candidates_template.csv` 复制成 `data_collector/candidates.csv`，删掉示例行，一行填一个商品，再双击 `4_select.bat`（或运行下面这句）。结果在 `out\日期\候选判断.xlsx`。

```bash
python -m selection check candidates.csv
```

- 「款式」列照抄 `款式筛选.xlsx` 里的款式名；「售价円」可以留空，会用市场中位价。
- 成本没填就显示「待补」，不会硬给结论；重量没填会用假设值，最高只给「小批量测试」。

**改规则不用改代码：** 汇率、佣金、红线词、季节截止日、款式库和人工打分都在 `config/selection.yaml`；日文商品名和脚本在 `config/selection_copy.yaml`。

**抓不到的：** 乐天排行榜站和搜索站（拒绝访问）、TikTok 日本站（人机验证）。程序遇到拒绝、限流、验证码就停，不绕过。1688 只读它的 robots.txt 允许的关键词页，连读三四页就会弹验证，所以每次只补 2 类，弹验证后停 24 小时；能拿到标价、起订量、供应商；重量、尺码、成分页面上没有，要问厂家后填。
