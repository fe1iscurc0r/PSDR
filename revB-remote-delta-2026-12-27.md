# rev-B 远端增量核查（相对 2026-12-25 报告）

- 核查日期：**2026-12-27**。基线：`/workspace/PSDR-1hxy684e/revB-github-summary-2026-12-25.md`（原报告未改动）。
- 本文**只列相对 12-25 报告的新增事实和可直接采纳的结论**；未变的结论不重复展开。

## 1. 来源与工具可见性

- **GitHub MCP 仍然不可用**：重试 `mcp_GitHub_get_issue`（`MichaelRColton/PSDR#16`）和 `mcp_GitHub_list_pull_requests`（`MichaelRColton/PSDR`, state=all），仍返回 `rmcp error: Mcp error: -32603: fetch failed`。MCP 成功返回仍为 **0 条**。
- **替代来源（全部公开、匿名、可复核）**：
  - GitHub 公开网页 HTML / 内嵌 `react-app.embeddedData` JSON、`partials/body`、`/user_content_edits/show_edit_history_log/<id>`（带 `X-Requested-With: XMLHttpRequest`）。
  - 匿名 `git` 协议 `ls-remote` 与只读 fetch（上游、fork、DM2NT、`jamm87/sdr-repo`、`cylentra-bert/psdr`）。
  - Hackaday 公开项目页 HTML（可匿名访问项目正文与讨论；Hackaday 搜索和用户个人主页 `/hacker/...` 对匿名访问跳 `/signin`，未登录读取）。
- **网络可达性对照**：同一时段、同一代理下，`github.com`、`example.com`、`hackaday.io`、`codeberg.org` 均返回 HTTP 200；独立 WebFetch 浏览器也能正常读取 `example.com` 和 `hackaday.io`。因此下文 `dm2nt.goip.de` 的连接失败**不是本环境整体断网所致**。

## 2. 上游 14 个 issue、9 个 PR 与提交：相对 12-25 报告**零新增**

### 2.1 Issue / PR 全量差分结果

重新拉取列表页：上游 `is:issue` 仍 `totalCount=14`（编号 `1,2,6,7,8,9,10,11,13,14,16,19,20,21`），`is:pr` 仍 `totalCount=9`（编号 `3,4,5,12,15,17,18,22,23`），无新 issue、无新 PR。

| 核对维度 | 14 个 issue 结果 | 9 个上游 PR + fork PR #1 结果 |
|---|---|---|
| 状态（OPEN/CLOSED/MERGED） | 与 12-25 **完全一致** | **完全一致** |
| 页面 `updatedAt` | 14/14 与 12-25 **逐秒一致** | — |
| 时间线条目数 `timelineTotal` / `tItems` | 14/14 与 12-25 **完全一致**（无新评论、无新引用提交事件、无状态事件） | 10/10 **完全一致**（#22、#23 仍各为 6 个 `TimelineItem-body` 块） |
| 评论数与评论 ID | 评论数全部一致（#16 仍 23 条，最后一条仍是 DM2NT `issuecomment-7902320951`） | 评论 ID 集合逐一相同（#22/#23 仍 0 评论，`reviews=0`；#18 仍 `6615994815`、`6622367887`；#17 仍 `6553367174`） |
| 编辑历史 | `issueLastEditedAt` 全部为 `null`；所有评论里唯一非空 `lastEditedAt` 是 #6 一条 **2017-01-07** 的编辑；**12-25 之后无任何编辑** | 9 个 PR 中仅 #18 正文有 `edited` 标记；读取其编辑历史接口确认共 5 次编辑，**全部在 2026-11-02**（最近一次 `2026-11-02T09:06:58Z`），其余 9 个 PR 正文/评论编辑标记为 **0** |
| 合并与 head SHA | — | `mergedAt`、`mergeCommitSha`、`headSha` 全部不变（#22 仍 `3e0a573` / `fb586b3`，#23 仍 `691dcbe` / `40c5ff1`） |

> 注：初次脚本曾报 PR `bodyLen` 变化（如 #22 由 1088→1055、#18 由 5217→5589）。已查实是 12-25 脚本用 `node_text_clean` 把子节点 `<code>`/链接文字错位拼接产生了纯文本长度，本次直接取原生 `clipboard-copy[value]` 原始 Markdown，并结合服务端 `edited` 编辑历史证明正文未被改动，**不是新编辑**。

### 2.2 Git refs 核对（`git ls-remote`）

- 上游 `master` 仍是 **`691dcbef6a64d39098a3b6041cd2286fdb729687`**，`fix/hmc1023-lpf` 仍是 `654fadfc...`；所有 `refs/pull/*/head` 与 12-25 **逐一相同**（无 `refs/pull/24` 等新 PR ref）。
- fork `master` 仍为 `c34afeb`、`next` 仍为 `cdcfd44`；12-25 的三个 `revB` 预览分支 tip（`dabee4f`、`2d8e047`）未变。

### 可直接采纳的结论

1. **PR #22/#23 合并后没有任何维护者或他人补充讨论、Review 或追加提交**；作者 MichaelRColton 自 2026-11-10T07:16:09Z 起依旧零回帖，我方 11-12 的 G1/G2 测量请求**依然无人回应**。
2. **rev-B 不要再把上游 GitHub 讨论当作近期输入源**：G1 丝印、G2 轨压/R6/R113/3V3 电平数据在远端依然空白。按上次已核实的路径自行闭环：我方 11-08 测试板桥接 U16/U24/U30 后刷 `master`（`691dcbe`），手动把 LPF 从默认 Bypass 切到 0/+20 dB 实测 VDDBG 与电平。下次监控只需比对 `git ls-remote` 的 `master` / `refs/pull/*/head` SHA 是否变化，无需重爬全部评论。

## 3. DM2NT：新增发现与公开资料核实

### 3.1 新增发现 1：他也在 Hackaday 官方 PortableSDR 项目下发过同一条招募（12-25 报告未收录）

- 链接：[Hackaday PortableSDR · discussion-210546](https://hackaday.io/project/1538-portablesdr/discussion-210546)（项目总讨论数由 199 变为 **200**，全部增量就是他这一条）。
- 作者：Hackaday 用户 **Tino**（`/hacker/276601-tino`），落款签名 **`73 DM2NT`**（与 GitHub `DM2NT` 资料名 Tino 一致，可确认为同一人）。
- 页面标注时间：**`12/20/2026 at 17:15`**（Hackaday 未登录默认显示美西太平洋时间 UTC−8，对应约 `2026-12-21T01:15Z`，比他 GitHub #16 的 `2026-12-21T05:13:03Z` 评论早约 4 小时；这是他在全站 2026 年唯一一条评论，下面紧邻的是 2019 年的评论）。
- 原文全文：
  > If any of you have a PSDR with an F7 CPU, you are welcome to test out my firmware. You can find it here: https://dm2nt.goip.de/en/projects/psdr/
  > 73 DM2NT
- **没有附带任何额外信息**：没有固件仓库地址、没有下载直链、没有替代件或 KiCad 说明；该评论下**没有任何回复**。项目日志最新仍停在 2015-01-17，Files = **0**。

### 3.2 新增发现 2：第三方自动巡检给出了他服务器最后在线的精确时间锚点

开源 WebSDR 目录/链接巡检仓库 [`jamm87/sdr-repo`](https://github.com/jamm87/sdr-repo) 由 GitHub Actions（`github-actions[bot]`）定时检测并提交 `data/link_status.csv`。其中收录了 DM2NT 的接收机 `WebSDR Halle an der Saale 11m,2m,70cm,Freenet,Airband`（`http://dm2nt.goip.de:8073/`，位于 Halle (Saale)，定位 JO61al）：

| 巡检提交时间 (UTC) | `data/link_status.csv` 该行状态 | HTTP code / reason | `checked` 日期 |
|---|---|---|---|
| `2026-12-13T10:20:46Z` | `ok` | `200` | 2026-12-13 |
| `2026-12-17T11:04:47Z` | `ok` | `200` | 2026-12-17 |
| `2026-12-21T11:57:46Z`（`9776208`） | `restricted` | `403` / `access denied (403)`（服务器有应答，拒绝该来源访问） | 2026-12-21 |
| **`2026-12-24T11:36:40Z`（`2592664`）** | **`ok`** | **`200`**（`consecutive_failures=0`，`down_since` 为空） | **2026-12-24** |

- 该仓库最新提交就停在 `2026-12-24T11:36:40Z`（下一次例行检查尚未运行），因此**第三方最后一次确认他公网可达是在 `2026-12-24T11:36Z`**。
- 对照本次和上次探测：
  - 我们在 **2026-12-25 约 05:51–06:05Z** 已测到 `dm2nt.goip.de` 连接失败；
  - 本次（2026-12-27）再测：`http(s)://dm2nt.goip.de/`（80/443）和 `http://dm2nt.goip.de:8073/` 在沙箱代理（HTTPS TLS EOF / HTTP `502 Forwarding error: connection closed before message completed`）和独立 WebFetch 浏览器（`ERR_CONNECTION_CLOSED`）下**全部失败**（`:8073` 也已从 12-24 的 `200 ok` 变为连不上）。
- 结论（只陈述证据边界）：他家主机/线路的公网可达性在 **`2026-12-24T11:36Z` ～ `2026-12-25 约 06:05Z`** 之间发生了中断，且**截至本次核查仍未恢复**。由于他家是动态域名（`goip.de`，当时解析 `84.175.223.239`），具体是家庭宽带/动态 IP 变更未更新、端口映射失效还是主机停机，**无法从外部确定**。注意：巡检仓库只记录 `:8073` 接收机端口，不记录 80/443 网站端口。

### 3.3 他声称的新固件、硬件改动和 KiCad 发布：**仍拿不到原文，且排除了一切公开镜像**

以下公开渠道已逐一查过，**均没有他 2026-12-21 声称的新固件、硬件改动文档或 KiCad 工程的内容或下载链接**：

| 渠道 | 核查结果 |
|---|---|
| `dm2nt.goip.de` 项目页（80/443） | 当前连接被对端关闭，正文与下载链接不可见 |
| GitHub `DM2NT` 全部公开仓库（7 个） | `DM2NT/PSDR` 仍只有 `master`（`290b28a`，2021-03-05，仅 2021 旧代码，无 KiCad/新固件）；其余仓库为 `S50-Enclosure-Control`、气象延时摄影、树莓派显微镜、esphome 相关，无 PSDR 发布物 |
| GitHub 公开活动 Atom（`https://github.com/DM2NT.atom`） | 仅 2 条公开事件：最新即 2026-12-21 #16 那条评论，上一条是 12-09 在无关仓库 `skyscout-patcher` 的评论；**12 月没有任何 PushEvent / CreateEvent / 建分支 / fork 事件** |
| GitHub Gists（`gist.github.com/DM2NT`） | 0 个 Gist |
| GitHub 搜索（网页 `blackbirdSearchRoute`，无需登录） | `dm2nt+PSDR` issue 搜索**仅命中上游 #16**；`"dm2nt.goip.de"` 搜索**仅命中 #16 和上述巡检 issue**；`"dm2nt.goip.de" in:readme` 仓库搜索 **0 命中**；`PSDR KiCad` 仓库搜索 **0 命中** |
| Codeberg | 用户搜索 API `users/search?q=dm2nt` 返回 `{"data":[],"ok":true}`（**无 `dm2nt` 用户**）。仓库搜索 API 触发 HTTP 429、HTML 触发反爬页，故 Codeberg 全站仓库搜索**未完成**，不声称排除其以别的用户名发布的可能 |
| Hackaday | 除 `discussion-210546` 外无其他线索；Files=0、无新日志；个人主页对匿名访客跳登录；WebSearch 对 `site:hackaday.io/project "PSDR"`、`site:hackaday.io "PSDR" KiCad` 均 0 命中 |
| Wayback Machine（`web.archive.org`） | HTTP 代理 `502`、HTTPS 连接失败、WebFetch `ERR_CONNECTION_CLOSED`，**本环境通道无法访问 archive.org**，未取得历史快照 |
| 其他 GitHub 同名/近似仓库 | `cylentra-bert/psdr` 已拉取核查：基于 2021 旧代码仅多一个 2026-02-09 的提交 `b99e11c`（作者 `Bert Nielson`，只新增 `CLAUDE.md` 89 行说明），与 DM2NT、替代件、KiCad 迁移均无关 |

### 可直接采纳的结论（针对 U304/SXB-2089Z、U16/U24/U30、KiCad 迁移）

1. **DM2NT 的发布物目前对 rev-B 替代件和 KiCad 迁移提供不了任何可直接采纳的答案**。关于 `U304`（SXB-2089Z）或 `U16/U24/U30`（MASWSS0129）的替代料号、改板电路、测量数据，以及他的 KiCad 转换质量/封装映射/网表正确性，**一个字节原文都没拿到**——**不要把他的评论当成设计或选型输入**，也不要为他宣称的“转换了 KiCad / 写了硬件改动”预留任何设计假设。
2. **rev-B 继续按我方已验证的方案推进，不被 DM2NT 阻塞**：替代件选型/引脚/隔直以 `next` 分支（`cdcfd44`）的原厂手册 PDF（`ZDH3020_v1.2.3.pdf`、`ZDH5438_v1.2.0.pdf`）和已核对的网表为准；原理图改动仍以 12-25 已核对完的 `revB_sch_remaining/`（p04+p09+p10）核对结果为参考。
3. **若团队想拿到他的资料，低成本可行做法（供决策，本次未执行任何写操作）**：
   - 在 **GitHub #16** 或他的 **Hackaday 原帖**下礼貌回复一次：说明他的站点从海外数据中心网络连不上（可附第三方 12-24 HTTP 200、现在关闭连接的事实），请他把新固件和 KiCad 工程推到 **GitHub 仓库**（哪怕推到他自己已有的 `DM2NT/PSDR` 新分支也行）或贴出关键硬件改动清单。他 12-21 刚主动在 GitHub 和 Hackaday 同时发帖求测试者，这两个渠道都是他**当天刚活跃使用、确认会看的入口**，比等他家动态 DNS 网站恢复可靠。
   - 同时可用普通住宅网络/不同地区网络稍后重试 `https://dm2nt.goip.de/en/projects/psdr/`（家用动态 IP/重启可能恢复），但**不要把它排进 rev-B 的关键路径**。
