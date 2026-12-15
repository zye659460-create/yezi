# 用 Supabase + 手动导入跑起来（Windows，约 15 分钟）

全程只需要双击 3 个文件。数据库密码只在你自己电脑上输入，保存在 `data_collector\.env`，不会上传到任何地方。

## 准备

- Windows 电脑，装好 **Python 3.10 或更新版本**：到 <https://www.python.org/downloads/> 下载，安装第一屏**勾选 “Add python.exe to PATH”**
- 一个 Supabase 账号：<https://supabase.com>（免费版就够）

## 第 1 步：建 Supabase 项目

1. 登录 Supabase → **New project**
2. Name 随便填，例如 `trend-collector`
3. **Database Password**：点 Generate 生成，**马上复制保存**（第 3 步要用；忘了可以在 Project Settings → Database 里重置）
4. **Region** 选 `Northeast Asia (Tokyo)` 或 `Southeast Asia (Singapore)`，离你和日本数据都近
5. 点 Create，等 1–2 分钟项目就绪

## 第 2 步：下载代码

打开 GitHub 仓库 `zye659460-create/yezi`，左上角分支切到 `claude/dreamy-albattani-sm4o2i`，点绿色 **Code → Download ZIP**，解压到一个短路径，例如 `D:\yezi`。

会用 git 的话也可以：

```bash
git clone -b claude/dreamy-albattani-sm4o2i https://github.com/zye659460-create/yezi.git
```

## 第 3 步：双击 `data_collector\1_setup.bat`

它会自动：建虚拟环境 → 安装依赖（第一次要几分钟）→ 启动连接向导。

向导让你粘贴连接串时：

1. 回到 Supabase 项目后台，点页面**顶部的 Connect** 按钮
2. **Connection String** 一栏：Type 选 **URI**，Method 选 **Session pooler**
3. 复制整串，形如
   `postgresql://postgres.abcdefghij:[YOUR-PASSWORD]@aws-0-ap-northeast-1.pooler.supabase.com:5432/postgres`
4. 回到黑色窗口，**右键**粘贴，回车
5. 输入第 1 步保存的数据库密码（**输入时屏幕上什么都不显示，这是正常的**），回车

看到下面这样就成功了：

```
连接成功：PostgreSQL 17.x｜用户 postgres｜加密连接：是
连接串已保存到 D:\yezi\data_collector\.env
数据表已建好，并已开启行级安全
```

为什么选 Session pooler：Direct connection 只支持 IPv6，大多数家庭宽带连不上；Session pooler 走 IPv4，最稳。

## 第 4 步：双击 `2_demo.bat`，验证整条链路

它会把示例文件 `examples\sample_export.csv` 放进 `inbox\demo\`，导入、判断、写进 Supabase，再把结果读回来。预期看到：

```
[manual_demo] 成功：接受 3 条，隔离 0 条，拒收 1 条，请求 0 次｜判断记录 #1

条目  数值    观测时间(UTC)  新鲜度
P001  12,000  12-14 00:00    正常
P002  8,450   12-14 00:00    正常
P003  0       12-14 00:00    正常
```

P004 的数值是 `--`，被拒收而不是写成 0，这是故意放进去的例子。
示例数据的数据集名是 `demo`，不会混进你的真实数据。

去 Supabase 后台 **Table Editor** 打开 `latest_records_v`，也能看到这几行。

## 第 5 步：导入你自己的数据

1. 准备 CSV，**必须有这三列**（列名一字不差）：

   | 列名 | 内容 | 例子 |
   |---|---|---|
   | `item_key` | 商品 ID / ASIN / 关键词 | `B0XXXXXXX` |
   | `value` | 数值（热度、销量……），可以写 `1.2万`、`8,450` | `8450` |
   | `observed_at` | 这个数值对应的时间，按**东京时间**写 | `2026-12-15 09:00` |

   其他列（商品名、价格、链接……）随便加，会原样保存。
2. 用 Excel 编辑的话，**另存为 → “CSV UTF-8（逗号分隔）”**（普通 CSV 也能识别，但 UTF-8 最稳）
3. 把文件放进 `data_collector\inbox\manual_inbox\`
4. 双击 **`3_import.bat`**

导入后：

- 成功的文件自动移到 `inbox\manual_inbox\processed\`
- 格式不对的文件移到 `inbox\manual_inbox\rejected\`，旁边有一个 `.reason.txt` 写明原因（例如“缺少列 observed_at”）
- 单条数值有问题的（空值、负数、突然从几千变 0）会被拒收或隔离，`3_import.bat` 的输出里有判断记录编号

## 想手动敲命令时

在 `data_collector` 文件夹的地址栏输入 `cmd` 回车，打开命令窗口，然后：

```bash
.venv\Scripts\python -m collector check-db
```

| 命令 | 作用 |
|---|---|
| `check-db` | 检查能不能连上 Supabase、表是否建好 |
| `judge-explain 1` | 看第 1 次判断为什么接受/拒收 |
| `latest product_heat` | 看最新数据 |
| `status` | 各来源状态 |
| `setup-db` | 换数据库或改密码后重新配置 |

（Mac 用户：在终端里 `cd data_collector`，把 `.venv\Scripts\python` 换成 `.venv/bin/python`，第 3 步改成先 `python3 -m venv .venv`、`.venv/bin/pip install -r requirements.txt`，再 `.venv/bin/python -m collector setup-db`。）

## 常见问题

| 报错里出现 | 原因 | 怎么办 |
|---|---|---|
| `Python 3.10 or newer was not found` | 没装 Python，或安装时没勾选 Add to PATH | 重新安装并勾选，然后再双击 1_setup.bat |
| `password authentication failed` | 密码不对 | Supabase → Project Settings → Database → Reset database password，然后重新双击 1_setup.bat |
| `Tenant or user not found` | 连接串被改过，或复制不完整 | 从 Connect 面板重新复制 **Session pooler** 的整串 |
| `could not translate host name` / `Network is unreachable` | 用了 Direct connection（只支持 IPv6），或网络不通 | 改用 Session pooler；确认浏览器能打开 supabase.com |
| `timeout` | 网络屏蔽了 5432 端口（公司/校园网常见） | 换个网络（例如手机热点）试试 |
| `Connection refused` | 免费项目长期不用被暂停 | 去 Supabase 后台点 Restore/Resume |
| 文件进了 `rejected` | 看旁边的 `.reason.txt` | 多数是缺列、时间格式不对或编码问题 |
| 导入成功但商品名是乱码 | 文件是日文系统导出的（Shift-JIS），被当成了中文编码 | 用 Excel 另存为 “CSV UTF-8”；或把 `config\sources.yaml` 里 manual_inbox 的 `encoding: auto` 改成 `encoding: cp932` |

向导遇到连接错误时也会直接给出中文建议。

## 安全提醒

- `.env` 里有数据库密码：不要发给别人，不要截图，不要上传到网盘或 git（已在 .gitignore 里排除）
- 万一泄露：在 Supabase 后台重置数据库密码，再双击 `1_setup.bat` 重新配置
- 本程序建的表都开启了行级安全（RLS），Supabase 自带的网页 API 读写不到它们，只有你用密码连接时能访问
