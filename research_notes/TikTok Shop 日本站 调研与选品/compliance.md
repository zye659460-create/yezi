# TikTok Shop 日本站：政策合规与避坑（隐私／广告／产品安全与认证／税务／平台规则／文化禁忌）

> 方法与可信度说明（写作者必读）
> - 调研日期：2026-12-14。本次会话中 **WebFetch 全部失败**（lexology.com、houkaisei.jp、businesslawyers.jp、ppc.go.jp 均无法解析，网络策略拦截），之后会话的 **WebSearch 配额也已用完**。因此下文所有"Cited Findings"都**只基于 WebSearch 返回的摘要/片段**（等同"[snippet]"级证据），没有打开原文逐字核对。官方 PDF（caa.go.jp、meti.go.jp、nta.go.jp、mof.go.jp）只是出现在搜索结果里，内容由摘要转述。
> - 标"【未核实背景知识】"的内容来自模型已有知识，本次没有检索验证，写进正式报告前必须核对，或者在报告里注明"待核实"。
> - 所有日期均为公历；"施行"=生效。

---

## Q1. APPI 個人情報保護法：卖家处理日本买家数据的义务、向中国跨境传输、2026 年修法状态

### Takeaway
令和8年改正个人信息保护法（令和8年法律第56号）已于 **2026-07-10 成立、2026-07-17 公布**。罚则强化部分 **2027-01-17** 生效，课征金等主体部分在 **2028-07-16 前**由政令定日生效。跨境卖家只要把日本买家数据（姓名、地址、电话）传回中国（ERP、客服、仓库），就落在第28条"外国にある第三者への提供"的规制范围内：要么事先取得本人同意并提供对方国家制度信息，要么走"体制整備"路线。

### Cited Findings
- **修法时间线**：政府于 2026-04-07 内阁会议通过《個人情報の保護に関する法律等の一部を改正する法律案》并提交国会，依据是"3年ごと見直し"；众议院 2026-05-26 通过；参议院 2026-07-10 通过成立；2026-07-17 公布为令和8年法律第56号。—— 依据搜索摘要综合的多份资料：[GVA法律事務所](https://gvalaw.jp/blog/i20260515/)、[セキュリティ対策Lab（衆院通過）](https://rocket-boys.co.jp/security-measures-lab/japan-privacy-law-2026-amendment-passes-house/)、[三宅法律事務所 成立版レジュメ PDF](https://www.miyake.gr.jp/wp-content/uploads/2026/07/%E4%BB%A4%E5%92%8C8%E5%B9%B4%E6%94%B9%E6%AD%A3%E5%80%8B%E4%BA%BA%E6%83%85%E5%A0%B1%E4%BF%9D%E8%AD%B7%E6%B3%95_%E8%A7%A3%E8%AA%AC%E3%83%AC%E3%82%B8%E3%83%A5%E3%83%A1_%E6%88%90%E7%AB%8B%E7%89%88.pdf)、[個人情報保護委員会 令和8年改正ページ](https://www.ppc.go.jp/personalinfo/legal/r8kaiseihogohou/)。另有资料说明国会审议中**未作修正**。
- **生效日期**：原则上在公布之日起 2 年内由政令定日（最迟约 2028-07-16）；部分罚则规定 **2027-01-17** 生效；个人情报保护委员会的目标是 2028 年春至 7 月全面施行。—— [個人情報保護法改正まとめ（罰則2027年1月17日施行）](https://kojinjoho-kaisei-desk.com/)、[山中弁護士ブログ](https://yamanaka-bengoshi.jp/2026/10/25/kojinjoho-kachoukin-bassoku-r8-kaisei/)、[法改正ナビ](https://houkaisei.jp/laws/kojin-joho-minaoshi-2026/)
- **配套政令/规则**：个人情报保护委员会在"令和８年 改正個人情報保護法について"页面公布了 **2026-11-25** 和 **2026-12-09** 两次决定的政令、规则相关资料（具体内容未能打开）。—— [個人情報保護委員会](https://www.ppc.go.jp/personalinfo/legal/r8kaiseihogohou/)
- **课征金（新设）**：算定基础不是销售额，而是违法行为所得的对价（金钱等），具体算法交由政令规定（法第148条の3）；过去 10 年内受过课征金命令者再犯加算 **1.5 倍**；法案阶段方案为企业主动向委员会报告可**减额 50%**。另有解说提到"1000人基准"（千人超违反），具体要件本次未查到。—— [TMI総合法律事務所 連載第7回](https://www.tmi.gr.jp/eyes/blog/2026/18466.html)、[長島・大野・常松 速報第7回](https://www.nagashima.com/publications/publication20260515-1/)、[山中弁護士ブログ](https://yamanaka-bengoshi.jp/2026/10/25/kojinjoho-kachoukin-bassoku-r8-kaisei/)
- **其他修法要点**：16 岁未满儿童个人信息的规律、"特定生体個人情報"（生物特征数据）、受托者义务、AI·统计处理特例（用于 AI 学习时取得要配慮個人情報**无需同意**）。—— [セキュリティ対策Lab](https://rocket-boys.co.jp/security-measures-lab/japan-privacy-law-2026-amendment-passes-house/)、[実務ガイド](https://jitsumu-guide.com/personal-data-protection-reform-guide/)、[J-TRUST 解説](https://jtrustc.co.jp/knowledge/hogohou-kaisei-2604/)
- **跨境传输（第28条）**：向外国第三者提供个人数据，原则上需要事先取得本人同意；取得同意时，必须告知对方国家的名称、该国个人信息保护制度、对方采取的保护措置（第28条第2項）。国家无法特定时，改为告知无法特定的事实及理由等替代信息。不取同意的话，可走"体制整備"路线（对方具备与日本法第4章第2節趣旨相当的措置），但提供后须持续采取规则规定的措施（第28条第3項）。—— [PPC 外国第三者提供編ガイドライン](https://www.ppc.go.jp/personalinfo/legal/guidelines_offshore/)、[同 PDF（251212版）](https://www.ppc.go.jp/files/pdf/251212_guidelines02.pdf)、[条文解説 第28条](https://lawplayer.com/jp/article/415AC0000000057/28)、[BUSINESS LAWYERS 同意の取り方](https://www.businesslawyers.jp/practices/1438)

### Inferences
- 对中国跨境卖家的实际含义：TikTok Shop 下发的订单数据（收件人姓名、地址、电话）一旦被同步到中国境内的 ERP、打单系统或客服团队，就构成"向外国（中国）提供"或外国事业者自行处理日本居民数据。最低限度要做到：在店铺/隐私政策中写明数据会被传输到中国、中国的个人信息保护制度概要和本方的安全措施；同时用合同约束 ERP 等受托方。
- 2027-01-17 起罚则加重；2028 年课征金生效后，"非法取得或违法第三者提供并获利"会被追缴经济利益。买卖、转让买家名单，或把买家数据用于站外营销，风险会明显上升。
- 2026 年修法新增 16 岁未满儿童数据规律。如果做母婴、童装、玩具类目，并在直播或短视频里收集儿童照片、生日等信息（例如抽奖登记），需要特别注意（具体规则待政令）。

### Gaps
- 课征金的具体算定率、"1000人"门槛、16 岁未满规则（法定代理人同意等）的条文细节未能确认（政令/规则待查）。
- PPC 指南中有没有针对"越境EC＋中国 ERP 委托"的 Q&A 示例，本次未查到。
- 【未核实背景知识】APPI 对向日本居民提供商品的外国事业者有域外适用（法第171条）；PPC 只认定 EU 和英国为"同等水准国"，中国不在其列；现行法下泄露事件涉及 1,000 人以上（或要配慮情報、财产损害风险、不正目的）须向 PPC 报告并通知本人；有罚则的命令违反最高 1 亿日元法人罚金（2020 年修法）。以上均须核对。

---

## Q2. 景品表示法：優良誤認／有利誤認、二重価格、No.1表示、ステマ規制、2024 修法、SNS 执法案例、直播抽奖赠品上限

### Takeaway
SNS 内容的最大单一风险是**ステマ規制**：内閣府告示第19号，2023-03-28 告示，**2023-10-01 施行**。只要商家对达人/联盟/买家秀的内容有委托、提供样品、指示文案等"关与"，就必须在显眼位置明确标"広告/PR/プロモーション"。截至 2026 年下半年，已有约 8 件措置命令，涵盖 Instagram、X 和买家秀转载。2024-10-01 起生效的改正法新增确约程序、再犯课征金 1.5 倍和直罚 100 万日元。直播抽奖如果以购买为条件，属于"一般懸賞"，奖品上限为成交价 20 倍且不超过 10 万日元。

### Cited Findings
**ステマ規制（第5条第3号）**
- 告示和运用基准于 2023-03-28 公布、2023-10-01 施行，指定"一般消費者が事業者の表示であることを判別することが困難である表示"为不当表示。—— [大江橋法律事務所 NL PDF](https://www.ohebashi.com/jp/newsletter/02_OHBNL_202307.pdf)、[TryNow 解説](https://www.trynow.jp/legal/stealth-marketing)
- 运用基准列举的"明瞭"表示：「広告」「宣伝」「プロモーション」「PR」，或"A社から商品の提供を受けて投稿している"之类的说明。即使写了这些字样，如果整体看不出是广告，仍可能不合规。应放在投稿开头等容易识别的位置；**夹在大量 hashtag 中间**、视频中**极短时间显示**、放在末尾不起眼处或字很小，都属于不明瞭的例子。部分解说认为单独一个"#PR"可能不够。—— [TryNow](https://www.trynow.jp/legal/stealth-marketing)、[ニナレル（VTuber案件）](https://ninareru.com/vtuber-stealth-marketing-pr/)、[biscotto 媒体別PR表記](https://biscotto.co.jp/otona-pr/media/stema-pr-hyouki)
- 适用范围：只要有委托、提供、报酬等"关与"，即使无偿提供样品也须标注；从问卷或口碑中**只挑好评**转载到自家页面的部分，被视为"事業者の表示"。—— [biscotto](https://biscotto.co.jp/otona-pr/media/stema-pr-hyouki)、[freee](https://www.freee.co.jp/kb/kb-trend/stealth-marketing-regulation/)
- **执法案例（按时间）**：
  - 2024-06 医疗法人社団祐真会：ステマ规制下第一件措置命令（准确日期未在一手资料中核对）。2024-08 RIZAP（chocoZAP）：把 Instagram 投稿转载到自家网站。—— [AKSK ステマ規制事例](https://aksk-marketing.jp/archive/1654/)
  - 2024-11-13 大正製薬：自营网站销售补充剂时使用 ステマ，为规制开始后第 3 件、健康食品领域第 1 件。—— [通販新聞](https://www.tsuhannews.jp/shopblogs/detail/73873)
  - 2025-03-25 ロート製薬（补充剂「ロートV5アクトビジョンa」）：向消费者 monitor 无偿提供商品，并按指示方针投稿，再把这些投稿转载到自家网站，未充分表明是广告。—— [薬事法広告研究所](https://www.89ji.com/news/41.html)、[企業法務ナビ](https://www.corporate-legal.jp/news/6050)
  - 2026-06-29 高光製薬（补充剂「ノビルンC」等）；2026-08-06 自撮りアプリ「SNOW」的 2 家提供商：指示达人投稿文案，导致 72 条 X 投稿没有"PR"等标注。—— 来自"ステマ措置命令"检索的摘要，摘要未区分具体页面，涉及 [e-Guardian](https://www.e-guardian.co.jp/blog/20261106.html)、[阿部国際法律事務所](https://abe-legal.jp/ja/news/stealth-marketing-regulation-2-years-2026)、[h2navi](https://h2navi.jp/ai-insights/ai-keihyo-stealth-cbd9/)、[合同会社謙虚](https://kenkyo.ai/stealth-marketing-regulation-sns-guide/)
  - **件数存在矛盾**：e-Guardian 称截至 2026-11-03 共 8 件措置命令；其他文章分别称"2024–2026 年度 10 件中措置命令 7 件＋確約計画認定 3 件"和"累计约 20 件"。—— [e-Guardian](https://www.e-guardian.co.jp/blog/20261106.html)，其余出处摘要未区分
**2024 年修法（令和5年改正，2024-10-01 施行）**
- **確約手続**：涉嫌违法的企业提交是正措置计划，获认定后不受措置命令和课征金处分。**课征金加算**：10 年内曾受课征金命令者再犯，按 1.5 倍（算定率 4.5%）计算。**直罚**：恶性的优良误认和有利误认可不经行政处分直接处 **100 万日元以下罚金**。**自主返金**：返金方式新增电子货币等（须消费者同意）。—— [薬事法広告研究所 2024年10月改正解説](https://www.89ji.com/keihyou-guide/kaisei2410.html)、[契約ウォッチ](https://keiyaku-watch.jp/media/hourei/keihinhyojihou-2024/)、[Winds行政書士](https://www.windsgyosei.com/column/detail/id=349)
**No.1表示 / 二重価格**
- 消费者厅 **2024-09-26** 发布《No.1 表示に関する実態調査報告書》，整理了景表法上的看法。没有合理根据的"No.1"按优良误认处理，第7条第2項（不实证广告规制，要求提交根据资料）与此相关。—— [消費者庁 公表文 PDF](https://www.caa.go.jp/policies/policy/representation/fair_labeling/survey/assets/representation_cms216_240926_01.pdf)、[Guardian 解説](https://guardian.jpn.com/web-strategy-labo/compliance/keihyouhou/double-pricing/)
- 二重价格属于有利误认（第5条第2号）。价格表示指南的"8週間ルール"：促销开始前 8 周内，须有过半期间以比较对照价格实际销售，且距最后一次以该价格销售不超过 2 周等。以"将来价格"作比较对照，消费者厅于 **2020-12-25** 公布了执法方针。**2025-09** ジャパネットたかた因"没有合理且确实的按该价格销售的计划"受措置命令。—— [アドミル 二重価格](https://blog.admille.co.jp/1314/)、[消費者庁 検討会資料 PDF](https://www.caa.go.jp/policies/policy/representation/meeting_materials/assets/review_meeting_002_0003.pdf)、[DM学会資料 PDF](https://dm-gakkai.jp/wp-content/uploads/2025/01/%EF%BC%88%E3%83%86%E3%83%BC%E3%83%9E%EF%BC%91%EF%BC%89%E6%99%AF%E5%93%81%E8%A1%A8%E7%A4%BA%E6%B3%95%E3%81%AE%E5%9F%BA%E6%9C%AC%E7%9A%84%E3%81%AA%E8%80%83%E3%81%88%E6%96%B9.pdf)
**景品（赠品/抽奖）上限**
- **一般懸賞**（以购买为条件的抽奖、问答等）：成交价不满 5,000 日元时，奖品最高为成交价的 20 倍；5,000 日元以上时最高 10 万日元；奖品总额不超过预计销售总额的 2%。**総付景品**（全员赠送）：成交价不满 1,000 日元时为 200 日元，1,000 日元以上时为成交价的 2/10，无总额规定。**共同懸賞**：最高 30 万日元，总额 3%。**オープン懸賞**（不以购买为条件）：不受景品规制，无上限。示例：购买 3,000 日元商品才能参加的抽奖，奖品上限为 6 万日元。—— [Squad beyond](https://squadbeyond.com/blog/keihin_kisei/)、[アドミル 景品上限](https://blog.admille.co.jp/696/)、[anygift 早見表](https://business.anygift.jp/businesscases/keihyo-ho-limit)、[久保日向太 note](https://note.com/hinata_legalnews/n/nfe24523b377b)
- 关注、转发即可抽奖的 SNS 活动，如不以购买为条件，可能属于オープン懸賞；以购买为条件则属于一般懸賞。—— [Squad beyond](https://squadbeyond.com/blog/keihin_kisei/)、[s--line](https://s--line.co.jp/kigyo-sns-campaign-keihyoho/)

### Inferences
- **对短视频/直播的含义**：
  - (1) 品牌方或卖家寄样、付佣金、给联盟佣金的达人视频，必须在**视频开头加口播＋字幕"PR／広告"**，并使用平台的"広告"标签（如果有），不能只在文末 hashtag 里放 #PR。
  - (2) 把买家秀、达人视频剪进自家 listing 或广告素材，等于"事業者の表示"。RIZAP、ロート案例都是"转载"出的问题。
  - (3) 直播间"下单即抽 iPhone"属于一般懸賞。以客单价 3,000 日元计，奖品上限 6 万日元，总额不超过该场预计销售额的 2%。"全员赠品"上限为成交价的 20%（不满 1,000 日元时为 200 日元）。
  - (4) "原价¥9,980→今だけ¥2,980"必须有 8 周规则的实际销售记录；"No.1""売上1位""満足度98%"必须有客观、可提交的调查根据（调查对象、期间、方法），否则按优良误认处理。
- 执法以健康食品和美容为主，且常与薬機法、健康増進法并用。补充剂、美容类达人带货风险最高。

### Gaps
- 祐真会处分的准确日期、截至 2026-12 的完整措置命令清单（消费者厅页面无法访问）。
- 2025–2026 年有无景表法本体的新修法：本次检索仅发现 2026 年的ダークパターン检讨，见 Q7，未发现景表法新修法。
- 直播特有的景品判断（例如直播中"限时秒杀＋抽奖"组合、观看即抽）没有找到专门的官方指引。
- 【未核实背景知识】ステマ告示的规制对象是"事業者"（广告主），达人本人不直接受景表法处罚，但可能违反薬機法第66条（"何人も"）。课征金为对象商品销售额的 3%（再犯 4.5%）。

---

## Q3. 薬機法（PMD Act）：化粧品56效能、医薬部外品、健康食品、医療機器（EMS/按摩器/美容仪/隐形眼镜）、进口许可、適正広告基準

### Takeaway
化妆品广告只能在**厚劳省通知规定的 56 项效能范围**内表述（56 项为 2011 年追加"乾燥による小ジワを目立たなくする"后的数目）。SNS 投稿只要满足"誘引性・特定性・認知性"即视为广告；第66条适用于"何人も"，达人本人也可能被追责。违法可被处措置命令、**4.5% 课征金**、2 年以下拘禁刑或 200 万日元以下罚金。进口化妆品转售需要**化粧品製造販売業許可＋製造業許可（包装・表示・保管）**，以个人输入名义采购再转售属违法。EMS 和美容仪通常按杂货销售，但不得宣称医疗效果。电动按摩器、彩色隐形眼镜属医疗机器，需要许可。

### Cited Findings
- 化妆品可表述的效能限于厚劳省通知的 **56 项**，2011 年通知追加"乾燥による小ジワを目立たなくする"后由 55 项变为 56 项。超出范围的表述原则上不可用，例如"シミが消える"须改为"メイクでシミを目立たなくする"。—— [医療法務オンライン（小清水法律事務所）](https://medical.koshimizu-law.com/articles/keshohin-kono-hyogen-yakkiho.html)、[薬事法ドットコム](https://www.yakujihou.com/knowledge/cosme-advertisement/)、[you-first](https://biz.you-first.co.jp/yakkihou/yakkihou-cosmetics-ads-basics/)
- SNS 投稿满足誘引性、特定性、認知性即构成广告，不论媒体；第66条规制"何人も"，发布夸大广告的达人本人也可能被追究。企业应在合同中写明 PR 明示义务，并建立事前、事后审核体制。—— [tatap 薬機法とSNS投稿](https://tatap.jp/knowledge/yakkiho-sns/)、[influencer-company](https://influencer-company.info/influencer-column/influencer-pr-law-guideline/)
- 制裁：措置命令（第72条の5）、对价合计额 **4.5%** 的课征金（第75条の5の2）、2 年以下拘禁刑或 200 万日元以下罚金（第85条）。有解说称追溯期最长 3 年（单一来源）。判断依据为《医薬品等適正広告基準》和日本化粧品工業会的指南。有解说引用工業会 2026 年 7 月"改订 α 版"指南（是否已有正式版不明）。—— [you-first](https://biz.you-first.co.jp/yakkihou/yakkihou-cosmetics-ads-basics/)、[oggo 早見表](https://oggo.jp/point-kaisetsu/healthcare/cosmetics-and-beauty/cosmetics-ad-rules/)、[NoLang 化粧品広告ガイド](https://no-lang.com/learn/cosmetics-advertising-guide)
- **进口与销售**：个人输入的海外化妆品仅限自用，不得转售；销售通常需要化粧品製造販売業許可和化粧品製造業許可。打着"个人输入代行"旗号、实际以业务形态进口的，也需要製造販売業许可（东京都）。在日本保管、贴标属于"製造"（包装・表示・保管区分），这一点常被忽视。海外制造商须事先提交"外国届"，每个品目还须提交製造販売届。海外合法的配方不一定符合日本化粧品基準（禁用成分和上限不同）。—— [東京都保健医療局](https://www.hokeniryo.metro.tokyo.lg.jp/anzen/iyaku/koukokukisei/zenpanfrima/kojinyunyuutenbaing)、[g-houmu](https://www.g-houmu.jp/oyakudachi/20260916-2/)、[MIPRO 化粧品の輸入・販売](https://www.mipro.or.jp/Import/qanda/itmes/cosmetic/q01.html)、[MIPRO マニュアル2024 PDF](https://www.mipro.or.jp/Document/hti0re0000000vi2-att/pdf_publications_00632023.pdf)
- **EMS／美容仪**：多数来源视为"雑品（杂货）"而非医疗机器，但不得宣称疾病诊断、治疗、预防或影响身体结构功能（如"シワが治る""小顔になる""シミを除去"），否则构成未承认医疗机器广告。—— [丸の内ソレイユ法律事務所 EMS](https://www.health-beauty-soleil.jp/ems%E3%81%AF%E8%96%AC%E6%A9%9F%E6%B3%95%E3%81%AE%E8%A6%8F%E5%88%B6%E3%81%8C%E3%81%82%E3%82%8B%E3%81%8B%EF%BC%9F%E4%BD%BF%E3%81%88%E3%82%8B%E5%BA%83%E5%91%8A%E8%A1%A8%E7%8F%BE%E3%81%A8%E3%81%AF/)、[アドミル 医療機器と雑貨の線引き](https://blog.admille.co.jp/1354/)
- **按摩器**：有来源把电动按摩器列为医疗机器，另有来源指出仅振动的按摩小物以杂货形式销售，结论取决于具体功能和表述，**来源之间存在分歧**。**彩色隐形眼镜**被列为需要许可或备案的重点商品，无许可销售有行政处分风险。高度管理医疗机器等需事先取得销售许可。—— [netshop impress](https://netshop.impress.co.jp/node/1125)、[行政書士高橋光事務所 カラコン・脱毛器・マッサージ器](https://hikaru-office.com/iryokiki-hanbai-kyoka/)

### Inferences
- **listing 和短视频红线**：化妆品只能说 56 项之内的话。不能说"美白（除非是医薬部外品的承认效能）、シミが消える、毛穴が消える、アンチエイジング、治る、細胞レベル"；before/after 对比和"医生推荐"也高风险。美容仪、EMS 不能说"痩せる、小顔、シワが消える、たるみ改善"。按摩器若无医疗机器认证，只能说"リラックス""気分転換"之类。
- 达人口播同样受第66条约束。卖家应向达人提供"可用/禁用词表"，并保留审核记录。
- 跨境直邮（以日本消费者为进口人）和以日本法人一般贸易进口转售在薬機法上的处理不同。TikTok Shop JP 对化妆品类目要求提交资质文件（见 Q8），实操中大概率需要日本的製造販売業者（自有或委托代理）。这是推断，需平台确认。

### Gaps
- 医薬部外品（"薬用"）的承认流程、可表述范围（美白、防止痘痘等须个别承认），本次未检索。
- 彩色隐形眼镜的具体分类（【未核实背景知识】：属高度管理医療機器，销售需都道府县的高度管理医療機器等販売業許可）、家用电动按摩器（【未核实背景知识】：多为管理医療機器，需认证）的准确分类未得到一手确认。
- 【未核实背景知识】薬機法课征金制度于 2021-08-01 施行（令和元年改正）；2025 年的薬機法改正（令和7年）主要涉及医药品供应，对化妆品广告的直接影响未核实。
- 跨境直邮化妆品（海外卖家对日 B2C 直发）在薬機法上如何处理，未找到权威解说。

---

## Q4. 健康増進法／食品表示法／食品衛生法：食品、补充剂、食品接触器具

### Takeaway
红曲事件后，机能性表示食品制度于 **2024-09-01** 起强制报告健康受害信息，GMP 义务化和表示方式变更的过渡期到 **2026-08-31** 结束，现已全面适用。食品接触用合成树脂器具的**ポジティブリスト制度**过渡期于 **2025-05-31** 结束，2025-06-01 起只能使用清单内物质。另外，TikTok Shop JP 目前把"医薬品・サプリメント"列为**暂不受理品类**（见 Q8），补充剂实际上无法在该平台销售。

### Cited Findings
- 2024-09-01 起食品表示法和食品衛生法相关改正施行：机能性表示食品的申报者对医生诊断的健康受害信息，即使因果关系不明也须迅速向保健所和消费者厅报告，违反可能被处营业禁止或停止。GMP 义务化和表示方式变更设有过渡期至 **2026-08-31**；申报者对遵守事项的自我评估和年度报告自 2025-04-01 起施行。—— [消費者庁 機能性表示食品の今後について PDF](https://www.caa.go.jp/policies/policy/food_labeling/foods_with_function_claims/movie_004/assets/food_labeling_cms206_20250106_04.pdf)、[JADMA](https://jadma.or.jp/contents/blog/foods_with_function_claims)、[食品ITnavi](https://food.uchida-it.co.jp/info/f20250704/)
- 健康受害报告期限：JADMA 称重笃事例 15 日以内；消费者厅资料称将按重笃度等设定明确规则。两者表述有差异。—— [JADMA](https://jadma.or.jp/contents/blog/foods_with_function_claims)
- **食品用器具・容器包装 PL 制度**：依据 2018 年公布的食品卫生法修法，2020-06-01 施行，过渡期 2025-05-31 结束。2025-06-01 起合成树脂（塑料）原则上只能使用 PL 收载的原材料。对象材质目前只有合成树脂，纸、金属、橡胶、玻璃暂不在对象内。实务上需要向制造商索取适合证明。—— [消費者庁 PL制度ページ](https://www.caa.go.jp/policies/policy/standards_evaluation/appliance/positive_list_new)、[大阪健康安全基盤研究所](http://www.iph.osaka.jp/s017/070/2025/06/20250602095534.html)、[Atsumi & Sakai NL PDF](https://www.aplawjapan.com/application/files/3317/4849/6671/Newsletter_AFFL_012.pdf)

### Inferences
- 厨房用品、餐具、水杯、硅胶/塑料保鲜盒等类目：须确认树脂原料在 PL 上，并备好供应商适合证明；同时进口时需办理食品卫生法输入申报（见 Gaps）。
- 食品和补充剂的宣传：普通食品不得暗示药效（如"血压が下がる""がんに効く""痩せる"），否则同时违反薬機法（未承认医药品）和健康増進法的夸大广告规定。

### Gaps
- 食品衛生法**輸入届出**（检疫所"食品等輸入届出"）对"进口供销售的餐具、厨房用品、婴儿玩具"的具体程序，本次检索未返回一手资料。【未核实背景知识】进口供销售的食品、添加剂、器具、容器包装以及指定玩具（以 6 岁以下儿童为对象），均须向检疫所提交输入届出，并可能需要检测。
- 健康増進法第65条（虚偽誇大広告）与"46通知"（医薬品的効能効果の判断基準）的具体内容未检索到。
- 食品表示法的标签义务（成分、过敏原、原产地等，进口食品须由国内进口商标示）未检索。

---

## Q5. 产品认证与安全：PSE、技適、PSC／子供PSC、制品安全4法修法（国内管理人＋平台义务）、移动电源新规、回收义务

### Takeaway
跨境卖家最需要关注的变化是 **改正製品安全4法**（消費生活用製品安全法等の一部を改正する法律，令和6年法律第67号，2024 年 6 月公布，**2025-12-25 施行**）。它覆盖电气用品安全法、消费生活用制品安全法、燃气事业法、液化石油气法。海外向日本消费者直销的事业者成为"特定輸入事業者"，须**选任国内管理人**并备案。消费者厅/经产省可要求平台删除违规商品。新设**子供PSC**（3 岁以下玩具、婴儿床；2026-07-08 起追加床护栏、婴儿车）。移动电源方面：2026-04-01 起被纳入资源有效利用促进法的**回收义务**；经产省计划 **2027-03** 起由丸形 PSE 改为**菱形 PSE（第三方检查）**，过渡期至 2028-02 末，目前仍是方针案。

### Cited Findings
**改正製品安全4法**
- 法律名与编号：消費生活用製品安全法等の一部を改正する法律（**令和6年法律第67号**），2024 年 6 月。—— [経産省 法律概要 PDF](https://www.meti.go.jp/policy/consumer/seian/shouan/contents/shouan_kaisei_Japanese.pdf)
- 施行日 **2025-12-25**。内容包括：伴随网络交易扩大将海外事业者纳入规制；新设子供用特定製品（乳幼儿用玩具即 3 岁以下对象玩具、乳幼儿用床）规制。—— [四国経済産業局](https://www.shikoku.meti.go.jp/01_releases/2025/07/20250703b/20250703b.html)、[JETRO ビジネス短信 2025/03](https://www.jetro.go.jp/biznews/2025/03/c532497f253ec454.html)
- 从海外直接向国内消费者销售的事业者以"特定輸入事業者"身份备案，并须选任**国内管理人**。省令要求国内管理人位于日本、能以日语沟通，个人或法人均可担任。新设对**取引デジタルプラットフォーム提供者的出品删除要请**制度。—— [経産省 改正内容説明 PDF](https://www.meti.go.jp/product_safety/consumer/pdf/seido_kaisei_shoann.pdf)、[経産省 対象者・対象製品説明 PDF](https://www.meti.go.jp/product_safety/consumer/pdf/2025Jan_block_setumei.pdf)、[経産省 審議会資料 2025-03-21 PDF](https://www.meti.go.jp/shingikai/sankoshin/hoan_shohi/seihin_anzen/pdf/017_03_00.pdf)
- 子供用特定製品须符合国家技术基准，并标示对象年龄、使用注意等警告；无"**子供PSCマーク**"不得销售。2026 年施行令修订（令和8年政令第117号）自 **2026-07-08** 起把**乳幼儿用床护栏（ベッドガード）和婴儿车（ベビーカー）**追加为子供用特定製品兼特定製品。—— [SAKURA法律事務所 Legal Update 2026年版](https://sakura-lawyers.jp/legal-update-41/)、[四国経済産業局](https://www.shikoku.meti.go.jp/01_releases/2025/07/20250703b/20250703b.html)
- 销售或陈列无 PSE 标识的对象电气用品，可处 1 年以下拘禁刑或 100 万日元以下罚金；2025-12-25 起直接向日本消费者销售的海外事业者也纳入规制。—— [pse-mark.jp](https://pse-mark.jp/portablecharger-pse/)
**PSE 区分与移动电源**
- 菱形 PSE＝**特定電気用品**，须经登录检查机关的适合性检查；丸形 PSE＝特定电气用品以外，可凭自我确认和自主检查标示。经产省 FAQ：移动电源属"特定電気用品以外"，标**丸形 PSE**；与直流电源装置一体的产品须同时标菱形和丸形。—— [経産省 モバイルバッテリーFAQ](https://www.meti.go.jp/policy/consumer/seian/denan/mlb_faq.html)、[pse-mark.jp](https://pse-mark.jp/portablecharger-pse/)
- **移动电源改为菱形 PSE（方针案）**：2026-08-31 经产省制品安全小委员会确认方针，引入更严格的技术基准、制造工序品质管理和登录检查机关第三方适合性检查。预定 2027-02 前公布政省令、**2027-03 施行**，施行后约 1 年（至 **2028-02 末**）为过渡期，允许继续以丸形 PSE 销售。2026-09〜11 具体化技术基准，2026-12 小委员会确认技术基准案。背景是事故 4 年间增至 4 倍。—— [ケータイWatch](https://k-tai.watch.impress.co.jp/docs/news/2137043.html)、[エンビューロ 2027年3月施行案](https://www.en-beau-lo-pota.com/mobile-battery-diamond-pse-2027/)、[VOLTECHNO](https://voltechno.com/blog/pse-2026-transition/)、[やすだ行政書士事務所](https://yasudagyosei.com/portable-charger-pse2027/)。**注意：截至检索时政省令尚未公布，均为方针案。**
**资源有效利用促进法（回收义务）**
- **2026-04-01** 施行的改正资源有效利用促进法，将移动电源、智能手机、加热式烟草器具追加为"指定再資源化製品"。义务主体为**制造事业者和自行进口销售的事业者**（OEM 视商流而定）。要求包括：无偿回收、公布回收地点、在产品或说明书上标示、再资源化目标（电池重量 30% 以上）、从市町村接收等。—— [日本経済新聞](https://www.nikkei.com/article/DGXZQOUA128QY0S5A810C2000000/)、[ITmedia Mobile（dメニュー転載）](https://topics.smt.docomo.ne.jp/article/itmedia_mobile/trend/itmedia_mobile-20250814_097)、[エンビューロ 回収義務](https://www.en-beau-lo-pota.com/mobile-battery-recycling-obligation-2026/)
- 义务对象的规模门槛：有个人博客称"年销 1,000 台以上"，其他解说只写"一定规模以上"，**存在冲突，需看一手资料**。—— [斎藤英次商店](https://www.saito-eiji.co.jp/blog/10805/)、[エンビューロ](https://www.en-beau-lo-pota.com/mobile-battery-recycling-obligation-2026/)
**電波法・技適**
- 制造商、进口商和销售商对技术基准适合负有努力义务（電波法第102条の11第1項）。总务省 2020-12-15 发布《技術基準不適合無線機器の流通抑止のためのガイドライン》，原则上要求不销售无法确认适合的设备，并促请网购商城运营方自主应对。—— [総務省 ガイドライン PDF](https://www.tele.soumu.go.jp/resource/j/monitoring/illegal/counter/futekigou_guideline.pdf)、[総務省 基準認証制度資料 PDF](https://www.tele.soumu.go.jp/resource/j/equ/mra/pdf/04/j/02.pdf)
- 使用无技適的设备发射电波，可依第110条处 1 年以下拘禁刑或 100 万日元以下罚金。有解说称销售行为本身不直接受刑罚，但可能被勧告、公表、命令（此点未在公的资料中确认）。—— [無線化相談室](https://www.musen-connect.co.jp/blog/course/planning/musen-soudan-03-giteki-nashi/)、[modern-g](https://modern-g.com/giteki-mark)
- 总务省 2025 年度试买测试：国内电商流通的 203 款微弱无线设备中 168 款不合规；2026 年总务省开设技適宣传门户。—— [nc-news](https://nc-news.jp/%E5%9B%BD%E5%86%85ec%E6%B5%81%E9%80%9A%E3%81%AE%E7%84%A1%E7%B7%9A%E8%A8%AD%E5%82%99168%E6%A9%9F%E7%A8%AE%E3%81%8C%E5%9F%BA%E6%BA%96%E4%B8%8D%E9%81%A9%E5%90%88%E3%80%82%E7%B7%8F%E5%8B%99%E7%9C%81/)、[ITmedia Mobile 2026-05](https://www.itmedia.co.jp/mobile/articles/2605/01/news083.html)、[hamlife（令和6年度試買テスト）](https://www.hamlife.jp/2025/02/03/musen-setsubi-shibai-test-r0701/)

### Inferences
- **listing 的实操含义**：
  - (1) 所有带插头或内置锂电池的电器，包括充电宝、手持风扇、卷发棒、加湿器、充电器，都须标 PSE。充电宝在 2027-03 方针落地后转为菱形 PSE，须第三方检查，过渡期到 2028-02 末。2027 年下半年起备货应以菱形 PSE 为准。
  - (2) 蓝牙耳机、音箱、智能手表、Wi-Fi 设备必须有技適。listing 图片中露出技適标志和认证编号，可降低平台审核和消费者投诉风险。
  - (3) 3 岁以下玩具、婴儿床、床护栏、婴儿车必须有子供PSC 标志和警告标示，否则不得销售。
  - (4) 海外主体直接向日本消费者销售 PSE/PSC 对象产品，须选任国内管理人并备案。
  - (5) 自行进口销售移动电源、手机者，须承担回收义务（公布回收地点、在产品上标示）。
- TikTok Shop 作为取引デジタルプラットフォーム，可能收到监管部门的删除要请。平台会把 PSE、PSC、技適列为限售资质材料（见 Q8），无证产品被下架的风险很高。

### Gaps
- 子供PSC 的完整对象品目清单和过渡期，以及 2025-12-25 后经产省首批对平台的删除要请、公表实例，本次未查到。
- 【未核实背景知识】PSC 特定製品现有对象（乘车用头盔、圧力鍋、ライター、レーザーポインター、浴槽用浮き輪、石油ストーブ、磁石製娯楽用品、吸水性合成樹脂製玩具等；其中特别特定製品如婴儿床、ライター须第三方检查）；SG 标志为任意认证。需核对 2025–2026 年追加品目（磁石玩具、吸水性树脂玩具于 2023-12 前后追加）。
- **家庭用品品質表示法**（纤维制品组成表示、合成树脂制品、电器的耐热温度、消费电力等表示义务）本次未检索。
- **銃刀法**：【未核实背景知识】刃长 15cm 以上刀剑须登录证，携带 6cm 以上刃物无正当理由违法，飞出刀、某些折叠刀属于禁止携带或所持的对象。另有资料称 2024–2025 年对十字弓（クロスボウ）实施许可制（2022 年修法、2022-03-15 施行），需核对。TikTok Shop JP 将武器列为禁售（见 Q8）。
- **ガス事業法／液化石油ガス法**（便携燃气炉、燃气器具 PSTG/PSLPG）未检索。
- 2025 年电波法有无针对销售者的勧告、命令强化修法，本次未找到。

---

## Q6. 税务：消费税、インボイス、进口消费税与关税、少额进口免税废止、プラットフォーム課税

### Takeaway
- 消费税インボイス制度自 2023-10-01 起实施。从 **2024-10-01 以后开始的课税期间**起，在日本无恒久性设施（PE）的国外事业者**不能使用简易课税和 2 割特例**。
- 2025-04-01 起实施的**プラットフォーム課税**只适用于"電気通信利用役務"（数字服务），**不适用于实物商品销售**，所以目前不涉及 TikTok Shop 的实物交易。
- 重大变化：根据令和8年度税制改正，**2028-04-01** 起取消 1 万日元以下少额进口货物的进口消费税免税，改为在销售环节由卖家申报缴纳。通过指定平台（第二种平台事业者）收款的，由平台代为缴纳，相当于把平台课税扩大到实物商品。个人使用货物的"0.6 掛け"课税价格特例也将废止（日期存在冲突）。

### Cited Findings
- **プラットフォーム課税**：适用于 2025-04-01 以后的交易，对象是国外事业者通过数字平台提供、并通过特定平台事业者收取对价的面向消费者的电气通信利用役务。国税厅 Q&A 明确写道："**物品販売は、電気通信利用役務の提供に該当しませんので、プラットフォーム課税の対象となりません**"。国内事业者不在对象内。—— [国税庁 プラットフォーム課税Q&A（国外事業者用）PDF](https://www.nta.go.jp/publication/pamph/shohi/kazei/pdf/0024004-028_02-1.pdf)、[同（プラットフォーム事業者用）PDF](https://www.nta.go.jp/publication/pamph/shohi/kazei/pdf/0024004-028_02-2.pdf)、[横須賀・久保田 等解説](https://www.yckz.co.jp/archives/18103)
- **国外事业者与インボイス**：2024-10-01 以后开始的课税期间，课税期间首日在日本无恒久性设施的国外事业者，不能适用简易课税和インボイス 2 割特例。旧"登録国外事業者"制度已并入 2023-10 开始的适格请求书发行事业者登录制度。无 PE 的非居民或外国法人按原则课税申报时，进口消费税的仕入税额控除以选任"**税関事務管理人**"为前提（解说）。—— [財務省 令和6年度税制改正の解説 PDF](https://www.mof.go.jp/tax_policy/tax_reform/outline/fy2024/explanation/PDF/p0789-0809.pdf)、[キヤノンITS SuperStream](https://www.superstream.canon-its.co.jp/column/trend_invoice-tax-reform)、[tax-bps](https://tax-bps.com/240124-kokugaijigyousya-syohizei/)
- 进行インボイス登录后，即使基准期间课税销售额在 1,000 万日元以下，也成为纳税义务人。—— [国税庁 Q&A 摘要中的注记](https://www.nta.go.jp/publication/pamph/shohi/kazei/pdf/0024004-028_02-1.pdf)（摘要转述，未核原文）
- **少额进口货物免税废止**：1 万日元（不含税）以下的少额进口货物将改为课税，由销售事业者申报缴纳。通过第二种平台事业者的数字平台、且价款经平台收取的，由**平台事业者**纳税。施行日 **2028-04-01（令和10年4月1日）**，多份解说一致；平台课税的扩大同日施行。—— [凪（公認会計士・税理士）note](https://note.com/nagi_cpa_tax/n/n09ac02e67887)、[pendel](https://www.pendel.jp/topics/column/44949/)、[global-scm 関税定率法改正解説](https://global-scm.com/blog/?p=5709)、[AMT Bulletin 2026-01-15 PDF](https://www.amt-law.com/asset/pdf/bulletins5_pdf/260115001.pdf)、[TMA税理士](https://tmatax.jp/d036/)
- **法律名称和编号存在冲突**：note.com 称依据《所得税法等の一部を改正する法律（令和8年法律第12号）》；global-scm 解说的是《関税定率法等の一部を改正する法律》，并称 2026-03-31 成立公布、分段施行（2026-04-01、2027-10-01、2028-04-01）。部分申报义务据称 2027-04-01 施行，各来源整理不一。—— [note](https://note.com/nagi_cpa_tax/n/n09ac02e67887)、[global-scm](https://global-scm.com/blog/?p=5709)
- **个人使用货物"海外零售价×0.6"课税价格特例**：hunade 和 shikaku-compass 称 **2028-04-01** 废止，另一博客称 2026-04-01 废止，**存在冲突**。—— [hunade](https://hunade.com/low-value-import-tax-reform)、[資格コンパス](https://shikaku-compass.net/tsukanshi/career/shogaku-menzei-minoshi-tsukanshi-mirai/)

### Inferences
- **对 TikTok Shop JP 卖家的含义**：
  - (1) 日本本土法人或个人事业主（平台目前的主流入驻要求）照常申报消费税；如果买家是企业或需要发票，适格请求书登录会影响竞争力。
  - (2) 2028-04-01 起，若 TikTok Shop 被指定为第二种平台事业者，跨境直邮小包的消费税可能改由平台在结算时代扣代缴，对价格和利润构成直接冲击（约 10%，食品 8%）。"1 万日元以下免税直邮"的价格优势将消失。
  - (3) 2025 年开始的平台课税与实物电商无关，不应混淆。
- 走一般贸易进口（日本法人做进口人）时，进口消费税可作仕入税额控除。无 PE 的外国法人做进口人（IOR），需选任税関事務管理人，且不能使用简易课税或 2 割特例。

### Gaps
- 关税侧的少额免税（课税价格合计 1 万日元以下关税免除）是否同时废止或调整、第二种平台事业者的指定门槛、TikTok Shop 是否会被指定，均未确认。
- 一手资料（财务省税制改正大纲原文、官报）未能打开，施行日以多份民间解说的一致结论为准。
- 【未核实背景知识】日本消费税标准税率 10%（食品等轻减 8%）；インボイス制度 2023-10-01 开始。

---

## Q7. 电商/消费者法：特定商取引法、取引デジタルプラットフォーム消費者保護法、消費者契約法、ダークパターン新规动向

### Takeaway
在 TikTok Shop JP 开店，须按特商法第11条在店铺页显示卖家信息和**退货特约**。2022-06-01 起，**下单前的最终确认画面**也必须显示退货特约等信息（第12条の6）；未明确显示退货特约时，消费者在收货后 8 日内可退货。取引DPF法规定了平台的努力义务、危险商品删除要请（可公表）和卖家信息披露请求权（损害超过 1 万日元）。下一步是**ダークパターン规制**：消费者厅 2026-09-10 发布中间汇总，**特商法修正案预计 2027 年通常国会提交**（未成立）。

### Cited Findings
- 2022-06-01 施行的改正法要求在下单确认前的最终确认画面显示退货特约（第12条の6）。消费者厅指南明确：在广告中按第11条显示，并不等于履行了第12条の6第1項的表示义务。退货特约须写明可否退货、期间等条件、退货运费负担。无明确特约表示时，通信销售也可在收货后 8 日内退货。表示不足可被处业务改善指示、业务停止命令，适格消费者团体可请求停止误认表示。—— [消費者庁 返品特約の表示についてのガイドライン PDF](https://www.no-trouble.caa.go.jp/pdf/20230421la02_07.pdf)、[Recustomer 返品特約の書き方 2026](https://recustomer.me/blog/return-special-terms-labeling)、[アドミル 返品特約](https://blog.admille.co.jp/1002/)、[賢誠総合法律事務所](https://kensei-law.jp/yourbestlawyer/case/post-5393/)
- **取引DPF消費者保護法**：内容包括平台提供者的努力义务、危险商品等的出品删除要请、卖家信息披露请求权。卖家无法特定、个别法难以执行时，内阁总理大臣可要请平台删除，要请**可能被公表**（第4条第2項）。披露请求限于损害额合计**超过 1 万日元**。设官民协议会。实例：施行后曾就电锯向平台发出删除要请。—— [消費者庁 説明資料 PDF（JANE掲載）](https://jane.or.jp/app/wp-content/uploads/2021/08/45613b7cf54991024bfd9f79b22bcce3.pdf)、[政府広報オンライン](https://www.gov-online.go.jp/article/202212/entry-10062.html)、[消費者庁資料 PDF](https://www.caa.go.jp/policies/policy/representation/meeting_materials/assets/representation_cms212_220413_04.pdf)、[日本法令外国語訳DB](https://www.japaneselawtranslation.go.jp/ja/laws/view/4310)
- **ダークパターン规制（未成立）**：消费者厅检讨会 2026-09-10 发布中间汇总，意见征集至 2026-10-31。报道称特商法修正案预计 2027 年通常国会提交，规制范围覆盖广告、申请与契约、解约各阶段（最终确认画面、订单后契约记录、解约妨碍、SNS 聊天劝诱等）。截至 2026-12-14 未确认法案提交或成立。—— [KAB/ANN ニュース](https://www.kab.co.jp/news/article/16831463)、[共同通信（Yahoo!）](https://news.yahoo.co.jp/articles/a2a6459bcb17d2da077d99e1e0463556306a485a)、[funnel-ai](https://funnel-ai.jp/media/dark-pattern-law-2026/)、[Recustomer ニュース](https://recustomer.me/blog/news-japan-dark-pattern-regulation-2026)

### Inferences
- 直播常用的"残り3点！""あと5分で終了"等倒计时，如与事实不符，现在已可能构成有利误认；2027 年后还可能被纳入ダークパターン规制。定期购（订阅）解约流程必须简单。
- 平台层面若被消费者厅要请删除危险商品，卖家的 listing 会被直接下架。取引DPF法的披露请求意味着纠纷金额超过 1 万日元时，卖家身份信息可能被披露给消费者。

### Gaps
- 取引DPF法施行日：【未核实背景知识】2022-05-01（本次搜索摘要未直接确认）。TikTok Shop 是否被列为"特定取引DPF"或加入官民协议会，未查到。
- 特商法第11条的通信销售表示事项清单（事业者名称、地址、电话、代表人、价格、运费、支付时期与方法、交付时期、退货特约等）未在本次结果中完整列出，属【未核实背景知识】，需核对。
- 消費者契約法近期修法（2023-06-01 施行的令和4年改正：解约费用说明努力义务等）未检索。

---

## Q8. TikTok Shop 日本站自身的禁售/限售与内容/直播政策

### Takeaway
TikTok Shop JP 的商品政策分"禁止商品""取扱対象外商品（暂不受理）""制限付き商品（需事先审批，提交认证或检测报告）"三层，**2026-09-11 更新过一次**。暂不受理品类包括酒类、汽车配件、**医药品・补充剂**、**医疗机器（Class I/II）**、SIM 卡、虚拟商品、二手和瑕疵品等。本土店要求在日本有据点的法人或个人事业主。跨境方面，2026-09 推出了"日本跨境POP領航計劃"，跨境卖家条款中列有日本专属的禁售、限售及邀约制政策，但正文无公开数据。企业账号自 2025-07-25 起只能使用**商用音源库（CML）**。

### Cited Findings
- 2026-09-11 TikTok Shop 日本站更新"禁止商品および取扱対象外商品"政策。禁止商品指被日本法律或平台规则明确禁止的商品；另有一类即使有资质也暂不能上架。取扱対象外的例子：酒类、汽车配件、医药品・补充剂、医疗机器（クラスI・II）、SIM 卡、虚拟或无形商品、二手或瑕疵品。其中有的永久不许可，有的将来可能开放。—— [niceggie（TikTok Shop日本サイト ポリシー更新）](https://www.niceggie.com/ja/news/tiktok-shop-japan-updates-prohibited-and-unsupported-product-policy-2026-6aa7216e1bc406cba45ef47b)
- 制限付き商品须事先获批，提交认证、检测报告、商品或包装图片等规制文件后进入类目审批。—— [TikTok Shop JP Seller University「制限付き商品」](https://seller-jp.tiktok.com/university/essay?knowledge_id=2721296229222161&lang=ja-JP)、[妙手跨境学院](https://erp.91miaoshou.com/blog/article_1595.html)
- 2025-08 出品政策更新，开放生鲜与冷冻食品、隐形眼镜、观叶植物与种子、实体 SIM 卡等 7 个类目；观叶植物、鲜花、种子仅限在国税厅登录的企业卖家。—— [entercommerce 出品可否一覧](https://entercommerce.co.jp/column/tiktok-shop/add-category-aug/)、[degipro](https://degipro.com/blog/tiktok-shop-prohibited-products/)。**冲突**：2025-08 称 SIM 卡开放，2026-09 的政策又把 SIM 卡列为取扱対象外，可能是政策收紧，也可能是不同类型 SIM 的区别，需核对。
- 入驻条件（本土店）：在日本有据点的法人或个人事业主、有日语支持体制等。—— [degipro](https://degipro.com/blog/tiktok-shop-prohibited-products/)、[entercommerce](https://entercommerce.co.jp/column/tiktok-shop/add-category-aug/)
- 内容政策：违反适用法令的内容将被删除；禁止助长违法行为的内容和带赌博性质的机制；景表法有利误认和ステマ规制也适用。—— [TikTok Shop コンテンツ・ポリシー（JP Seller University）](https://seller-jp.tiktok.com/university/essay?knowledge_id=2707587427927825&lang=ja-JP)、[プロスパイア法律事務所](https://prospire-law.com/articles_influencer/26060901/)
- 出品禁售或限售商品是账号被停用的主要原因之一。—— [sharing-live](https://sharing-live.jp/magazine/2025/08/07/post-566/)
- 跨境：新浪 2026-09-14 报道 TikTok Shop 日本跨境 POP 推出"領航計劃"，面向工厂和商家入驻日本。TikTok Global Selling 卖家条款列有"日本禁售商品政策"和"日本限售及邀约制商品政策（跨境）"，并于 2026-11 修订，变更日本支付主体，**2026-11-30 生效**。—— [新浪科技](https://finance.sina.com.cn/tech/roll/2026-09-14/doc-inirveaq9310742.shtml)、[Global Selling Seller Terms of Service](https://seller.tiktokglobalshop.com/university/essay?knowledge_id=4611080967456529&default_language=zh-CN&identity=1)
- 中文卖家资料：限售包括美妆个护、母婴、个护电器、医疗设备；禁售包括武器、赌博相关、金融产品；普通化妆品不得宣称"治疗""治愈"。—— [妙手跨境学院](https://erp.91miaoshou.com/blog/article_1595.html)。另有文章称日本跨境店"2026 Q4 开放"，并推测 PSE、PSC、薬機法类目"大概率"需资质，属**预测性内容，非官方**。—— [cocoloop](https://ask.cocoloop.cn/news/tiktok-shop-2026-q4-japan-cross-border-open)
- **音乐**：2025-07-25 规约修订后，企业和商业账号投稿原则上只能使用 CML 收录曲；把一般音乐库用于商业宣传违反规约；CML 曲目视频不得带出 TikTok 外使用。—— [koukoku.jp TikTok新Music規約ガイド](https://www.koukoku.jp/service/suketto/marketer/sns/%E3%80%902025%E5%B9%B4%E6%9C%80%E6%96%B0%E3%80%91tiktok%E6%96%B0music%E8%A6%8F%E7%B4%84%E5%AE%8C%E5%85%A8%E5%AF%BE%E5%BF%9C%E3%82%AC%E3%82%A4%E3%83%89%EF%BD%9C7%E6%9C%8825%E6%97%A5/)、[トリハダ](https://www.torihada.co.jp/media/2244/)、[HolyTech](https://holytech.jp/column/tiktok-short-movie-latest-guide/)

### Inferences
- 选品时可直接排除：补充剂、医药品、医疗机器（含 EMS 若被认定为医疗机器）、酒类、汽车配件、二手。美妆、母婴、个护电器、3C 带电产品按"限售"准备资质包：PSE 证书和检测报告、技適编号、子供PSC、化妆品製造販売業许可和製造販売届、食品卫生法输入届出等。
- 达人和直播内容须同时满足"平台内容政策＋景表法（ステマ、景品）＋薬機法"三重约束。商业账号视频只能使用 CML 音乐。

### Gaps
- **无公开数据 / no public info found**：TikTok Shop JP 禁止商品、取扱対象外、制限付き商品的完整清单原文；直播专用规范（直播中的价格、抽奖、违禁词规则）；跨境店对国内管理人、日本进口商、退货仓的具体要求；平台违规扣分（处罚积分）标准。Seller University 页面无法打开，以上均依赖第三方转述。
- 【未核实背景知识】TikTok Shop 日本站于 2025-06-30 前后正式上线，本次搜索未直接确认上线日期。
- TikTok 社区准则的日本特有条款未检索到。

---

## Q9. 文化禁忌与敏感点（日本内容）

### Takeaway
本次检索只拿到少量可引用的材料：宫内厅禁止将皇室照片用于商业广告，近年还出现天皇深伪投资广告和皇室阴谋论短视频；有报道称"国旗损坏罪"相关新法引发 SNS 争议（来源可靠性低）。数字禁忌、灾害不谨慎、比较广告、强推销反感、动漫 IP 和名人肖像权（パブリシティ権）等**都未找到可引用来源**，列入 Gaps，供写作者按常识谨慎表述或补充检索。

### Cited Findings
- 宫内厅不允许将皇室照片用于营利目的的贩卖品或广告、个人目的或特定个人与团体的宣传；YouTube 上出现过冒用天皇陛下劝诱投资的广告（疑似深伪），宫内厅表示将"与相关省厅联合应对"。—— [週刊女性PRIME](https://www.jprime.jp/articles/-/25038)、[ライブドアニュース](https://news.livedoor.com/article/detail/30074102/)、[Yahoo!ニュース（週刊女性PRIME）](https://news.yahoo.co.jp/articles/ce9aa5f69b4b5f2b367499cc356c6e954432d0b6)
- 关于悠仁亲王的阴谋论、佳子内亲王的 AI 生成视频等恶性皇室短视频扩散，宫内厅起用新的广报室长，表示将坚决应对（2025-07）。—— [NEWSポストセブン](https://www.news-postseven.com/archives/20250723_2053336.html?DETAIL=)
- 有博客称"国旗损坏罪"新法施行后，SNS 上出现"#国旗損壊チャレンジ"；也有艺人因相关发言引发争议。**来源为个人博客或聚合，可靠性低；该法是否成立、何时施行均未核实。**—— [kokunanmonomousu（ブログ）](http://www.kokunanmonomousu.com/article/521337130.html)、[note ネットニュースマガジン](https://note.com/news777/n/n9a04e4b71498)
- 音乐版权：企业账号只能用 CML，见 Q8。—— [koukoku.jp](https://www.koukoku.jp/service/suketto/marketer/sns/%E3%80%902025%E5%B9%B4%E6%9C%80%E6%96%B0%E3%80%91tiktok%E6%96%B0music%E8%A6%8F%E7%B4%84%E5%AE%8C%E5%85%A8%E5%AF%BE%E5%BF%9C%E3%82%AC%E3%82%A4%E3%83%89%EF%BD%9C7%E6%9C%8825%E6%97%A5/)

### Inferences
- 视频中**任何皇室形象（含 AI 生成）都不能出现**；日章旗、国旗不要做加工、搞笑或贬损使用。在"国旗损坏罪"状态未核实的情况下，以最保守做法处理。

### Gaps（全部为【未核实背景知识】，写作时须标"经验性建议"）
- 数字 4（し=死）、9（く=苦）忌讳，礼品套装、包装避免 4 件装；送礼场景避免白菊等丧事意象。
- 灾害（3·11、能登半岛地震、台风等）发生期间或纪念日前后，避免促销蹭热点和"不谨慎"内容；发生大灾时暂停直播促销是常见做法。
- 历史、政治敏感（中日历史、领土问题、靖国、战争题材）完全回避；中国卖家账号尤其容易引发炎上。
- 日本消费者对"煽动式喊麦、强推销（押し売り）、夸张降价"反感较强，偏好细致说明、真实测评和礼貌用语（敬语）。比较广告在景表法上并非禁止，但须客观、可证明，且不得贬损他社；日本广告惯例上很少点名比较。
- 动漫、游戏 IP 未授权使用（角色、logo、BGM）属著作权或商标侵权，日本权利人维权积极（CODA 等）；名人或艺人照片、名字、模仿用于带货侵犯パブリシティ権（最高裁ピンク・レディー事件 2012-02-02 确立判断基准）。
- 以上均未在本次检索中找到来源，搜索配额已用尽，无法补充。

---

## Q10.（跨主题）2022–2028 关键日期时间轴（供"政策合规"章节和"避坑清单"使用）

### Takeaway
2025–2026 年已生效的主要新规：製品安全4法（2025-12-25）、移动电源等回收义务（2026-04-01）、子供PSC 追加床护栏和婴儿车（2026-07-08）、机能性表示食品过渡期结束（2026-08-31）、APPI 修法公布（2026-07-17）。2027–2028 年已排期：APPI 罚则强化（2027-01-17）、移动电源转菱形 PSE（方针案，2027-03，过渡至 2028-02 末）、ダークパターン特商法修法（2027 国会提交，未成立）、少额进口消费税免税废止和平台课税扩大（2028-04-01）、APPI 课征金等全面施行（最迟约 2028-07-16）。

### Cited Findings
| 日期 | 事项 | 来源 |
|---|---|---|
| 2020-06-01 / 2025-05-31 | 食品用器具 PL 制度施行 / 过渡期结束（2025-06-01 起全面适用） | [消費者庁](https://www.caa.go.jp/policies/policy/standards_evaluation/appliance/positive_list_new) |
| 2020-12-15 | 总务省 技術基準不適合無線機器 流通抑止ガイドライン | [総務省 PDF](https://www.tele.soumu.go.jp/resource/j/monitoring/illegal/counter/futekigou_guideline.pdf) |
| 2020-12-25 | 消费者厅 将来价格二重价格执法方针 | [アドミル](https://blog.admille.co.jp/1314/)、[消費者庁資料](https://www.caa.go.jp/policies/policy/representation/meeting_materials/assets/review_meeting_002_0003.pdf) |
| 2022-06-01 | 特商法改正：最终确认画面表示义务（第12条の6） | [消費者庁 GL PDF](https://www.no-trouble.caa.go.jp/pdf/20230421la02_07.pdf) |
| 2023-03-28 / 2023-10-01 | ステマ告示 公布 / 施行 | [大江橋 PDF](https://www.ohebashi.com/jp/newsletter/02_OHBNL_202307.pdf) |
| 2023-10 | インボイス制度开始（登録国外事業者制度并入） | [キヤノンITS](https://www.superstream.canon-its.co.jp/column/trend_invoice-tax-reform) |
| 2024-06 | 製品安全4法改正 公布（令和6年法律第67号） | [経産省 PDF](https://www.meti.go.jp/policy/consumer/seian/shouan/contents/shouan_kaisei_Japanese.pdf) |
| 2024-06 起 | ステマ措置命令：祐真会（首例）→ RIZAP 2024-08 → 大正製薬 2024-11-13 → ロート 2025-03-25 → 高光製薬 2026-06-29 → SNOW 2社 2026-08-06 | 见 Q2 |
| 2024-09-01 | 机能性表示食品 健康受害报告义务化 | [消費者庁 PDF](https://www.caa.go.jp/policies/policy/food_labeling/foods_with_function_claims/movie_004/assets/food_labeling_cms206_20250106_04.pdf) |
| 2024-09-26 | 消费者厅 No.1表示 实态调查报告书 | [消費者庁 PDF](https://www.caa.go.jp/policies/policy/representation/fair_labeling/survey/assets/representation_cms216_240926_01.pdf) |
| 2024-10-01 | 改正景表法施行（确约程序、1.5 倍课征金、直罚 100 万日元）；同日起无 PE 国外事业者不可用简易课税和 2 割特例（课税期间起算） | [89ji](https://www.89ji.com/keihyou-guide/kaisei2410.html)、[財務省 PDF](https://www.mof.go.jp/tax_policy/tax_reform/outline/fy2024/explanation/PDF/p0789-0809.pdf) |
| 2025-04-01 | プラットフォーム課税（仅数字服务，**不含物品销售**） | [国税庁 Q&A PDF](https://www.nta.go.jp/publication/pamph/shohi/kazei/pdf/0024004-028_02-1.pdf) |
| 2025-07-25 | TikTok 商业账号音乐规约（只能用 CML） | [koukoku.jp](https://www.koukoku.jp/service/suketto/marketer/sns/%E3%80%902025%E5%B9%B4%E6%9C%80%E6%96%B0%E3%80%91tiktok%E6%96%B0music%E8%A6%8F%E7%B4%84%E5%AE%8C%E5%85%A8%E5%AF%BE%E5%BF%9C%E3%82%AC%E3%82%A4%E3%83%89%EF%BD%9C7%E6%9C%8825%E6%97%A5/) |
| 2025-08 | TikTok Shop JP 开放 7 个类目（生鲜、隐形眼镜等） | [entercommerce](https://entercommerce.co.jp/column/tiktok-shop/add-category-aug/) |
| 2025-09 | ジャパネットたかた 将来价格二重价格措置命令 | [アドミル](https://blog.admille.co.jp/1314/) |
| **2025-12-25** | 改正製品安全4法施行：特定輸入事業者＋国内管理人、平台删除要请、子供PSC | [四国経産局](https://www.shikoku.meti.go.jp/01_releases/2025/07/20250703b/20250703b.html) |
| 2026-03-31 | 关税定率法等修法成立公布（据称分段施行：2026-04-01 / 2027-10-01 / 2028-04-01） | [global-scm](https://global-scm.com/blog/?p=5709) |
| **2026-04-01** | 资源有效利用促进法：移动电源、手机、加热式烟草器具回收义务 | [日経](https://www.nikkei.com/article/DGXZQOUA128QY0S5A810C2000000/) |
| 2026-07-08 | 子供PSC 追加床护栏、婴儿车（令和8年政令第117号） | [SAKURA法律事務所](https://sakura-lawyers.jp/legal-update-41/) |
| **2026-07-10 / 07-17** | 令和8年改正 APPI 成立 / 公布（法律第56号） | [PPC](https://www.ppc.go.jp/personalinfo/legal/r8kaiseihogohou/) |
| 2026-08-31 | 机能性表示食品 GMP、表示变更过渡期结束；同日经产省小委员会确认移动电源菱形 PSE 方针 | [消費者庁 PDF](https://www.caa.go.jp/policies/policy/food_labeling/foods_with_function_claims/movie_004/assets/food_labeling_cms206_20250106_04.pdf)、[ケータイWatch](https://k-tai.watch.impress.co.jp/docs/news/2137043.html) |
| 2026-09-10 | 消费者厅 ダークパターン检讨会中间汇总（意见征集至 10-31） | [funnel-ai](https://funnel-ai.jp/media/dark-pattern-law-2026/) |
| 2026-09-11 | TikTok Shop JP 禁止和取扱対象外商品政策更新 | [niceggie](https://www.niceggie.com/ja/news/tiktok-shop-japan-updates-prohibited-and-unsupported-product-policy-2026-6aa7216e1bc406cba45ef47b) |
| 2026-09-14 | TikTok Shop 日本跨境 POP"領航計劃"（报道） | [新浪](https://finance.sina.com.cn/tech/roll/2026-09-14/doc-inirveaq9310742.shtml) |
| 2026-11-30 | TikTok Global Selling 条款：日本支付主体变更生效 | [Seller ToS](https://seller.tiktokglobalshop.com/university/essay?knowledge_id=4611080967456529&default_language=zh-CN&identity=1) |
| **2027-01-17** | 改正 APPI 罚则强化部分施行 | [kojinjoho-kaisei-desk](https://kojinjoho-kaisei-desk.com/) |
| 2027 通常国会（预计） | ダークパターン特商法修正案提交（**未成立**） | [KAB/ANN](https://www.kab.co.jp/news/article/16831463) |
| **2027-03（方针案）→ 2028-02 末** | 移动电源转菱形 PSE（第三方检查），过渡期 1 年 | [エンビューロ](https://www.en-beau-lo-pota.com/mobile-battery-diamond-pse-2027/) |
| **2028-04-01** | 少额进口（≤1 万日元）消费税免税废止＋平台代缴扩大到实物；0.6 掛け特例废止（日期有冲突） | [note 凪](https://note.com/nagi_cpa_tax/n/n09ac02e67887)、[pendel](https://www.pendel.jp/topics/column/44949/) |
| 最迟约 2028-07-16 | 改正 APPI 主体（课征金、儿童数据等）施行 | [kojinjoho-kaisei-desk](https://kojinjoho-kaisei-desk.com/) |

### Inferences
- **避坑清单优先级（写作者可直接改写）**：
  1. 带电、带电池产品无 PSE 或技適的，不上架；充电宝 2027 年起备货按菱形 PSE。
  2. 婴幼儿玩具、婴儿床、床护栏、婴儿车无子供PSC 的，不上架。
  3. 补充剂、医药品、医疗机器、酒类不碰（平台暂不受理）。
  4. 化妆品只用 56 项效能话术；美容仪、EMS 不说医疗效果。
  5. 达人和联盟视频开头必须口播加字幕"PR/広告"，转载买家秀要标注。
  6. 直播抽奖以购买为条件的，最高为成交价 20 倍且不超过 10 万日元，总额不超过 2%；全员赠品不超过成交价 20%。
  7. 原价划线价须满足 8 周规则；"No.1"须有调查根据。
  8. 店铺页和最终确认画面都要显示退货特约。
  9. 买家数据传回中国须在隐私政策中披露并取得同意。
  10. 商业账号只用 CML 音乐；不使用皇室、国旗、动漫 IP、名人肖像。
  11. 2028-04 起直邮小包的免税优势消失，提前测算 10% 税负。

### Gaps
- 上表所有日期均来自搜索摘要，**未打开一手原文核对**；标"方针案"、"预计"的项目可能变动。
- 本次检索预算用尽，未覆盖：家庭用品品質表示法、銃刀法、ガス事業法、消費者契約法、医薬部外品、食品衛生法輸入届出程序、パブリシティ権与动漫 IP 的判例或执法、数字与灾害禁忌的可引用来源。
