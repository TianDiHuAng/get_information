# 加源之前先看这份：踩过的坑

给情报雷达加新源时，最贵的成本不是写抓取器，是**在不可用的源上反复试**。
这份文档收集两类东西：

- **外部坑**：某个站点/接口为什么拿不到，换什么路径能绕
- **内部坑**：本项目自身的实现细节，改代码时容易忽略

来源：`freebie-radar` 的 `docs/data-sources.md`（它的实测记录）+
本项目 2026-11 期间自己的探测结果。

---

## 一、外部：探测后确认不可用的源

### 1. Cloudflare / 反爬（403）

| 目标 | 现象 | 有没有绕法 |
|---|---|---|
| `linux.do` RSS | 403（Cloudflare） | 需要 FlareSolverr（Docker 常驻）或 curl 的 TLS 指纹；`requests` 一律 403 |
| `pubs.acs.org` RSS（JCIM / J Med Chem） | 403 | ✅ **绕法：走 PubMed `[ta]` 期刊检索**（见下） |
| `steamdb.info/upcoming/free` | 403 | 无 |
| `freestufffinder.com` | 403 | 无 |
| `NGA` 全部入口（`bbs.nga.cn` / `nga.178.com` / `ngabbs.com`） | 403，`15:访客不能直接访问` | 需登录态（Playwright 持久化 profile） |
| 百度贴吧 `f?kw=免费` | 403 | 无 |
| `old.reddit.com` JSON | 403 | ✅ 用 `.rss` |
| `rsshub.app` 公共实例 | 403 Cloudflare | 自建 RSSHub 或换源 |
| `hostloc` `forum.php?mod=rss` | 200 但返回 HTML 拦截页 | 无 |

### 2. 接口改版 / 下线

| 目标 | 现象 |
|---|---|
| GOG `catalog.gog.com/v1/catalog?price=free` | `price=free` / `priceBetween=0,0` / `discount=100` 三个参数**都不生效**，返回普通折扣游戏 |
| 什么值得买「白菜党」 | `/feed` 404，频道已改版 |
| `nitter.net` | 410，实例已下线 |
| `app.nga.cn/app_api.php` | 404，旧 App 接口下线 |
| `arxiv rss.arxiv.org/rss/q-bio.BM` | 端点已停用（返回空） |
| `itch.io /games/free.json` | 404，无 JSON 接口 |
| `humblebundle` API | 403；页面需 JS |

### 3. 返回的不是 feed（HTML / SPA / 损坏 XML）

| 目标 | 现象 |
|---|---|
| `36kr.com/feed` | XML 不合法（`invalid token: line 10`） |
| `jiqizhixin.com/rss` | XML `mismatched tag` |
| `pharmaphorum.com/feed` | XML `invalid token: line 6` |
| `vcbeat.top/feed` | 空 payload |
| `x.com/<账号>` | 200 HTML，但 JS 渲染 + 登录墙；单页解析不稳定 |
| `chinanews.com.cn/rss/it.xml` | 200 但 0 条 |

### 4. 网络层

| 目标 | 现象 | 解法 |
|---|---|---|
| `bioon.com` / `yaozh.com` / `yxj.org.cn` | 404 | 无 |
| `biodiscover.com` / `med.sina.com` | SSL 握手失败 | 无 |
| `tisi.org/feed` | 连接重试耗尽 | 无 |
| **`openrouter.ai`** | socks5h 与直连都 `SSL_ERROR_SYSCALL` | ✅ **只有 `http://127.0.0.1:10808` 能通** |
| **GitHub `git push`** | `OpenSSL SSL_connect: SSL_ERROR_SYSCALL` | ✅ `git -c http.sslBackend=schannel -c http.version=HTTP/1.1 push`（已写入本地 config） |

### 5. 限流（能用，但要控速）

| 目标 | 限制 |
|---|---|
| **Reddit `.rss`** | 同 IP 并发 4 路全 429；串行 9 秒间隔仍有 6/9 失败。**同源重试 1 次（隔 20 秒）即成功** |
| **NCBI E-utilities（PubMed）** | 无 key：3 次/秒。本项目 `pubmed.py` 两次调用间隔 0.4s |
| GitHub API | 无 token 60 次/小时；有 token 5000 |
| OpenRouter `/models` | 未观察到限流，但 TLS 不稳，需三路重试 |

---

## 二、绕法：几个已验证的替代路径

### 1. ACS 期刊拿不到 → 走 PubMed 期刊检索

`pubs.acs.org` 的 RSS 403，但这两本刊全在 PubMed 里：

```
"J Chem Inf Model"[ta] AND (machine learning OR deep learning OR "artificial intelligence")
"J Med Chem"[ta] AND ("artificial intelligence" OR "machine learning" OR "deep learning")
```

`[ta]` 是期刊名字段限定。命中量：JCIM 1993 条 / J Med Chem 173 条，单次取 12 条带摘要。

**这个套路可以复制到任何「RSS 反爬但被 PubMed 收录」的期刊** —— 查一下它的 `[ta]` 名即可。

### 2. 没有 RSS 的中文站 → Google 新闻专题检索

```
https://news.google.com/rss/search?q=<URL编码的检索式>&hl=zh-CN&gl=CN&ceid=CN:zh-Hans
```

实测 5/5 全通，每条约 15 条结果。比猜 RSS 地址可靠得多
（我猜的 12 个中文 RSS，只有量子位一个能用）。

### 3. X / Twitter → fxtwitter 或 XFeed

- 单个账号：`api.fxtwitter.com/<handle>`（免费、无需 token）
- 整个创作者生态：`xfeed.ai/data.json`（994 条、678 位作者、带互动数据）

---

## 三、内部：本项目自己的实现坑

### 1. `REGISTRY` 是「装饰后」的源，抓取参数不在里面

```python
# ❌ 这样拿不到 url
sid = s["id"]; url = s["url"]      # KeyError

# ✅ 回原始 feeds.yaml 查
from .sources import _feed_field
url = _feed_field(sid)
```

`REGISTRY` 只保留 `id/name/layer/access/status/enabled/tier/participation_mode`。

### 2. `build_fetchers()` 必须按 id 去重

同一个 id 注册两次会**抓两遍**，而且第二次可能走到兜底的 `rss_source`
（把 URL 编码的检索式当 RSS 地址，报 `MissingSchema`，异常被吞掉、静默失败）。

### 3. 行业包的文件不会自动覆盖全局

以下四类都要显式判断 `RADAR_PACK`：

| 文件 | 谁负责读 | 现状 |
|---|---|---|
| `feeds.yaml` | `sources._load_feeds()` | ✅ 已支持 |
| `prompts/*.md` | `rating.prompt()` | ✅ P85 修 |
| `scoring.yaml` | `rating._scoring_path()` | ✅ P86 修 |
| `topics.yaml` | `pipeline._topics()` | ✅ P83 修 |
| `site_modules.yaml` | `modules._manifest_path()` | ✅ P102 修 |

**加新配置时如果忘了这一层，AIDD 会静默用 AI 的口径跑。**

### 4. `run.py` 只给「当轮新抓到的」条目打分

改提示词/权重/门槛后，**已入库的条目不会重算**。要用：

```bash
RADAR_PACK=aidd python tools/rescore.py --day 2026-11-13
```

### 5. 测试不能写死日期

`scope.max_age_hours` 会把「写死的老日期」判为过期，第二天整批用例失败。
本仓库已踩三次（`test_site` / `test_selectbench` / `test_mcp`），统一用：

```python
def _iso(days_ago=0, hour=8): ...
def _day(days_ago=0): ...
```

### 6. Chrome 无头窗口最小约 489px

用 `--window-size=390` 截图，实际视口是 489，截图再把右边裁掉 —— **看起来像移动端溢出，其实是测试假象**。
真机仿真要用 CDP：

```bash
python tools/shoot_mobile.py --probe    # 报每页 scrollWidth - clientWidth
```

### 7. 模型返回的结构可能和代码假设不同

模型给的是 `{"axes": {...}, "itype": "监管与政策"}`（嵌套 + 中文），
而代码按顶层读五轴、按英文枚举匹配 —— `int(None)` 抛异常被 `except` 吞掉，
日志显示「调用成功」、统计显示「评分失败」，两边对不上，很难查。

**规则**：任何按条目吞异常的地方，至少留一个 `RADAR_DEBUG=1` 开关打印真实异常。

---

## 四、加源的标准流程

```bash
# 1. 先探针，别直接写代码
python tools/probe_feeds.py --file new_feeds.txt   # 每行一个 URL

# 2. 只把返回 ≥3 条的写进 config/feeds.yaml（或 industry/<pack>/feeds.yaml）

# 3. 校验配置
python tools/customize.py check

# 4. 单源试抓
python -c "from collector import sources; print([ (s,f()) for s,f in sources.build_fetchers() if s=='新id' ][0][1][:2])"

# 5. 跑一轮看入库与评分
python run.py --no-mail --dry-push
```

**探针的判据**：`OK` 且条数 ≥3 才算可用；`×` 的直接放弃，不要试图「换个 UA 再试」——
403/404 大多是结构性问题，不是 UA 问题。

---

## 五、2026-12-06 社区 / 羊毛源探测结果

需求：把一批技术社区、主机/VPS、羊毛福利站点接入。逐个探针后分三类。

### 已接入（实测 ≥3 条，项目 fetcher 通过）

| id | 名称 | URL | 条数 |
|---|---|---|---|
| `v2ex` | V2EX | `https://www.v2ex.com/index.xml` | 20 |
| `nodeseek` | NodeSeek | `https://rss.nodeseek.com/` | 20 |
| `lowendtalk` | LowEndTalk | `https://lowendtalk.com/categories/offers/feed.rss` | 15 |
| `saibodan` | 赛博鸡蛋 · AI 福利 | `https://saibodan.com/feed.xml` | 1（每日摘要，正文含多条） |
| `zichuanlan` | 资源雷达 · 福利聚合 | `https://radar.zichuanlan.top/rss.xml` | 15 |

`saibodan` 的 `/rss/` 是订阅说明页（HTML），真 feed 是 `/feed.xml`，只有 1 条/天，
但那条摘要里含当日多条福利，够用。

### 探测后放弃（不要重试，结构性问题）

| 目标 | 现象 | 结论 |
|---|---|---|
| 一亩三分地 `1point3acres.com/bbs/forum.php?mod=rss` | 403（直连+代理都 403） | 需登录态，放弃 |
| HostLoc `hostloc.com/forum.php?mod=rss` | 200 但返回 Discuz「提示信息」HTML 页 | 无有效 RSS，放弃 |
| LinuxDo `linux.do/latest.rss`、`c/36/l/latest.rss` | 403 Cloudflare（直连+代理都 403） | 需 FlareSolverr（Docker 常驻），暂不接 |
| 恩山无线 `right.com.cn/forum/forum.php?mod=rss` | 超时 / 返回 HTML | 放弃 |
| 美卡论坛 `uscardforum.com/latest.rss` | **urllib 200 有 30 条；项目 requests 一律 403** | Cloudflare TLS 指纹拦截；除非引入 curl_cffi/FlareSolverr，放弃 |
| Reddit `r/churning/.rss`（及 /new /top、r/freebies） | 404（直连超时、代理 404） | 端点已不可用，放弃 |

**结论**：Hacker News 项目里已有（`hackernews` 直连 API），无需重复接入。

---

## 六、InBrief（长话短说）—— 2026-12-17

**需求源**：`https://inbrief.info/` 与引擎仓库 `https://github.com/frankzch/ai-news-brief`。

### 结论：走它的公开 Feed API，不自建引擎

`ai-news-brief` 是 inbrief.info 的开源引擎（需 PostgreSQL + pgvector + LLM key +
Playwright 抓 Reddit/X/YouTube），自建成本高；而它对外提供成品 API，
直接消费更划算。

### 接口

```
GET https://inbrief.info/api/feed/?hours=24&lang=zh&limit=50[&api_key=...]
-> {status, tier, count, articles:[{title, summary, long_summary,
    category, source, url, published_at, importance_score}]}
```

- **分层**：guest（无 key）每类 top2；免费登录 top4；会员全部。
- **限流**：429 = IP 防刷/日配额；代码里失败返回空列表，不阻断整轮。
- **可选 key**：设环境变量 `INBRIEF_API_KEY` 提升配额（不写进 git）。
- 已接入为 REGISTRY 里的独立 fetcher `inbrief`（`collector/inbrief.py`），
  **不走 feeds.yaml**——它是 JSON API 不是 RSS，且返回的是「已筛选/双语摘要/
  重要性打分/跨源去重」的成品条目，价值在精选而非原文。
- region 标 `overseas`：它本身已是 AI 精选，不再过国内 AI 词表，避免二次误杀。

### 实测

6 条（tier=guest，分类 news/discussion/opensource），每条带
`importance_score`（100/99/91/89…）与中文摘要。

---

## 七、FxEmbed（api.fxtwitter.com / api.fxbsky.app）—— 2026-12-22

**来源**：`https://docs.fxembed.com/api/introduction/`。要点：**FxEmbed 就是本项目
一直在用的 `api.fxtwitter.com`**，不是新源——这份文档解释了它现在哪些能用、哪些不能用。

### 实测（2026-12-22）

| 端点 | 结果 |
|---|---|
| X `/2/profile/{h}/statuses`（用户时间线） | **500 / 404，普遍坏**（原 X 源全挂的根因） |
| X `/2/search`（关键词搜索） | **官方标记 unavailable**（近期 503 的来源） |
| X `/2/trends` | 200，但返回 0 条 |
| Bluesky `/2/profile/{h}/statuses` | **200，可稳定取到近期帖子** ✅ |
| Bluesky `/2/profile/{h}` | 200 ✅ |
| Bluesky `/2/trends` | 200，20 条（含 AI 话题） |
| Bluesky `/2/search` | 500 |

### 结论与做法

- **X 用户时间线坏了**（上游 500/404），搜索官方停了 → X 源目前只能靠 Apify 兜底。
- **Bluesky API 是好的** → 新增 `collector/bsky.py`，走 `api.fxbsky.app`
  的 `/2/profile/{handle}/statuses`，账号名单在 `config/bsky.yaml`（实测 5 个
  AI 账号：simonwillison.net / karpathy / andrewng / emollick / natolambert）。
- 若要更强的 X 能力，只能自建 FxEmbed 实例（它有 deployment 文档），成本较高，暂不做。

---

## 八、7 个 AI 资讯/榜单源核对 —— 2026-12-22

| # | 源 | 状态 | 说明 |
|---|---|---|---|
| 1 | AI News (smol.ai) | 已修复 | 页面结构改为 article.news-issue + h2 a + time；其 RSS 停在 2026-09 已废弃，故解析首页新结构，现取到 12-22 最新 |
| 2 | The Batch | 在跑 | deeplearning.ai 列表页解析，4 条 |
| 3 | HF Papers | 在跑 | huggingface daily papers，8 条 |
| 4 | alphaXiv | 未接入 | 站点可达但是 SPA(JS 渲染)，仅提供 MCP Server(/docs/mcp)；无简单 REST，直连/代理均 SSL 失败，暂不做 |
| 5 | arXiv | 在跑 | cs.AI/CL RSS，12 条 |
| 6 | LMArena | 已接入(榜单) | 读 HF 数据集 lmarena-ai/leaderboard-dataset，10 模型，日期 2026-12-20 |
| 7 | Artificial Analysis | 待 key | 官方免费 API api/v2/language/models/free 需 x-api-key(artificialanalysis.ai 免费注册)；填 config/aa.yaml 即用 |

smol.ai 的坑：它同时有 RSS 和网页，但 RSS 是旧的(停在 9 月)，网页才有最新——别被 RSS 骗了。
