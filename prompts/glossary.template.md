# Glossary 业务词表（转写纠错 + 分类参考）

> **模板说明 / TEMPLATE**：首跑访谈会把本文件实例化到 `~/.meeting-scribe/glossary.md`
> 并替换成你自己的内容。下面所有公司/人名/产品都是**虚构示例**（星云软件 Nebula Software）。
> ⚠️ 各节标题请保留英文半边（如 "Priority terms"）——`gen_whisper_prompt.py` 靠它定位取词。

用户：**张珍（Jane Zhang）**，星云软件 增长负责人（与 config.yaml 的 `user_identity` 保持一致）。

## Priority terms（prompt 优先词）

> 本段由 `bin/gen_whisper_prompt.py` 读取，生成 whisper 的 initial prompt。
> 维护规则：只放**当季会议里高频出现**的词（项目名/产品名/客户名/新术语）；
> 纠错飞轮发现的新正字也补进来；季度切换时增删。
> 人名不用放（脚本自动从"Key people"和"Name corrections"取）。
> **排序即优先级：越靠后越重要**——prompt 超预算时从最前面开始丢。

星轨 Pro、星轨 Lite、会员年费、续费率、客单价、私域、企微、
埋点、转化漏斗、AB 测试、灰度、NPS、Acme 制造、灯塔客户

## Routing keywords（业务线关键词）

分析录音判断 routing_hint 时对照此表。routing_hint 的合法值 = config.yaml 里 `routes:` 的 key。

| 客户 / 业务 | routing_hint | 常见别名 / 易错词 |
|---|---|---|
| 星轨 Pro 产品线 | `product_sync` | 星轨、Pro 版、产品周会 |
| Acme 制造（客户） | `client_acme` | Acme、艾克米、灯塔项目 |
| 个人语音笔记 | `personal` | 单人口述、灵感、复盘 |

## Key people（关键协作者）

> 每行格式固定 `- **名字**：角色`——gen_whisper_prompt.py 按 `- **名字**` 取人名。

- **王小明**：产品负责人，主持产品周会
- **李思**：运营，负责会员续费专项
- **陈晓**：Acme 制造侧对接人（客户方）

## Correction tables（误识纠错对照表）

> 转写后必做的后处理：下表匹配项**无脑替换**。
> 入表标准：误识写法在正常文本里不可能合法出现、且正确词 100% 确定——两条都满足才收，
> 拿不准的在纪要里标 `(存疑)` 而不是进表。说明列建议带上"YYYY-MM 发现"。

### Brand & product names（品牌/产品名）

| 误识写法 | 正确 | 说明 |
|---|---|---|
| 新轨 Pro / 星贵 Pro | 星轨 Pro | 主力产品名，2026-01 发现 |
| 艾克米 / 阿克美 | Acme | 客户名英文，中文语流常被音译 |

### Domain terms（业务术语）

| 误识写法 | 正确 | 说明 |
|---|---|---|
| 会员续非 / 会员需费 | 会员续费 | 高频词，2026-02 发现 |
| 客单价格 | 客单价 | 口语连读 |

### Colloquial（口语误识）

| 误识写法 | 正确 | 说明 |
|---|---|---|
| 拉起量 | 拉新量 | 增长语境 |

### Name corrections（人名误识）

| 误识写法 | 正确 | 说明 |
|---|---|---|
| 王晓明 / 王小名 | 王小明 | 产品负责人 |
| 李四 | 李思 | 运营，与成语"张三李四"混淆 |

---

**维护铁律**：本文件每次改动后必须跑
`python3 <skill_dir>/bin/gen_whisper_prompt.py`
（`<skill_dir>` = 你 clone 本仓库的位置，例如 `~/.claude/skills/meeting-scribe`；
首跑把本文件实例化到 `~/.meeting-scribe/glossary.md` 时，这里应替换成你本机的实际路径）
——不跑，新词只能事后纠错，转写层永远不会变准（这是整个系统"越用越准"的唯一机制）。
