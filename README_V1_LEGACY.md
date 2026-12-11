# SOCIAL-LAB · Social Language & Networked Behavior Laboratory

**Research prototype v1.0.0 | Language → Behavior → Network**

面向 ACL / computational social science 的邀请制研究平台。自然语言观察与随机实验严格分离。前端中英混合，默认实验材料为英文（虚构俱乐部场景）。不包含已采集的真实人类数据，不提供个体心理画像、操纵推荐或影响力排名。

## 快速启动（本机，纯演示）

Python 3.11+；Windows PowerShell 和 macOS/Linux 均可使用下列 Python 启动脚本。

```bash
python -m venv .venv
# macOS/Linux: source .venv/bin/activate
# Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
python run_demo.py
```

浏览器打开 `http://localhost:7860`。演示邀请码和管理密钥由启动脚本随机生成并在终端显示。数据保存在 `data/demo.sqlite3`，测试数据不能用于论文。管理员创建 1 个 block = 4 个房间 × 4 名独立参与者（16 个账号）；开多个浏览器窗口/独立隐私窗口或不同设备，使用不同会话。不要将演示服务暴露于互联网。

## GitHub

1. 新建私有仓库，解压后将文件（包含隐藏配置文件）上传至仓库根目录。GitHub 是源码管理，不是后端。
2. 若要发布项目介绍页：Settings → Pages → Deploy from a branch → `main` / `docs`。`docs/config.js` 的 `SPACE_URL` 可设为你部署后真实的 Space URL。GitHub Pages 不执行实验。
3. 真正的交互平台部署到 Hugging Face Docker Space 或自己控制的 HTTPS 服务器。不要提交数据库、密钥、私有导出、真实参与者记录。

## Hugging Face Spaces（Docker）

1. 新建 Space（建议 Private，参与者访问权限需要事先安排），SDK 选 Docker。使用 **HF 包**；根目录 README 的 YAML 已配置 `sdk: docker`、`app_port: 7860`。
2. 上传解压后的根目录文件；Settings → Variables and secrets。Secrets: `LAB_ADMIN_TOKEN`（随机长密钥），`LAB_INVITE_CODE`（独立长邀请码；只有伦理与部署准备完成后才配置）。生成示例：`python -c "import secrets; print(secrets.token_urlsafe(32))"`。试运行建议 `LAB_DEMO=1`，使用独立的演示 Space 和数据库。不要用本地演示密钥作为线上密钥。
3. Variables: `LAB_DB=/app/data/sociallab.sqlite3`（默认临时磁盘）。**真实实验前**必须提供经过验证的持久化数据库路径/存储卷（例如经测试支持 SQLite WAL、锁和原子写入的私有挂载），设为 `/data/sociallab.sqlite3` 或实际路径。普通 Space 容器重启会丢失本地磁盘；挂载对象存储桶并不自动意味着支持 SQLite 所需的文件系统语义。不确定时用自管服务器持久磁盘，不要用生产数据测试。每次会话前后导出加密备份并验证恢复；单实例单 worker。数据库应为非公开，备份不上传公开仓库。
4. Build → Running 后打开 Space 的 App URL。`/api/health` 可检查服务。若未设置邀请码，默认不允许注册；未设置管理员密钥，控制台无法登录。实际云端构建、网络与持久化尚未验证。

## 新闻来源

管理员在 Space 设置中配置 `LAB_FEEDS_JSON`（JSON 数组，最多 8 个源），只使用你有权抓取/展示标题的 HTTPS RSS/Atom 来源。以下是配置格式，URL 需要换成已获许可的实际 RSS 地址：

```json
[{"domain":"Sports","source":"Approved sports source","url":"https://example.org/approved-feed.xml"}]
```

管理员可点刷新来源；变量 `LAB_FEED_INTERVAL_MIN=15` 启用定期抓取（最短 10 分钟，Space 休眠时停止）。默认不配置任何源，避免未经许可转载。只保存标题、原文链接、来源、发布时间、抓取时间；不抓整篇文章、评论、图片，不绕过访问限制，不自动发布。管理员先审核再对参与者显示；新闻永不自动成为随机实验刺激。用户也可提交原文链接和自己的讨论问题。仅允许部署者配置可信的公网来源，不要配置内部地址或任意用户提供的 URL。

## 研究流程

- Idea Exchange：分领域提交文字 Idea、来源链接、审核、回复、打开日志。观察性资料，不等于真实阅读或因果。
- Domain Observatory：经审核的实时来源队列与议题讨论，管理员可手动或定时刷新。
- Experiment Studio：每 block 随机排列四种条件：事件/团队能力评价 × 允许/不允许组内结构化互动。每房四人、随机一名 focal，三名 peer；先基线、再各自文本、私有判断、90秒等时互动或独立思考、最终判断、可选任务实际提交。非直接分配者仍可能经互动受到影响。固定四人组、结构化消息是 V1 的范围；不支持自由实验聊天、任意网络拓扑或在线大规模自动招募。
- Console：匿名化前的私有原始数据需要授权管理密钥导出 ZIP；帖子/评论/新闻审核，创建/关闭房间。默认不公开实验分配条件，研究者须在收集前固定入组顺序并禁止根据分配选择成员。试验缺失保留缺失。
- `analysis.py`：按 block 计算文本版本效应、互动条件下文本版本效应、差分交互以及缺失结果的最坏情况边界；不是推断个体因果网络、不是显著性检测。运行 `python analysis.py sociallab-private-export.zip --out report.json`。

## 数据、伦理与安全

正式人类研究之前：请落实机构伦理审批/豁免、批准的参与者同意材料、研究者联系渠道、数据保留和删除政策、预注册、招募与功效分析。前端示例同意勾选不是正式同意书。管理员必须审查论坛，不允许针对真实个人的侮辱或敏感信息，避免研究任务对真实人的负面评价。退出会禁用会话并记录申请，不自动删除数据；研究者须依批准协议处理。原始数据为假名化而非匿名化。请勿在 Excel 中把不可信文本当作公式执行。

本版本为单实例邀请制 MVP，不是生产级安全、可用性或隐私合规认证系统。未实现强身份核验、持久登录恢复、自动删除工作流、完整限流/WAF、跨节点扩展。真实参与者需要安全的 HTTPS 环境、专人维护、备份与独立安全评估。先使用合成 QA 账户验收，不把 QA 数据作为科研证据。

## 测试

```bash
pip install -r requirements-dev.txt
python tests/smoke.py
node --check static/app.js
```

本地测试覆盖 16 个合成账号、四个实验条件、角色权限、分组阶段、审核、退出、缺失边界和导出。浏览器离线交互使用真实前端与 TestClient，检查首页、登录、Idea 发布、控制台和移动布局；浏览器环境限制了直接 URL 访问，Docker 云端和外部 RSS 尚未联机验收。测试报告 `QA_REPORT.md`。详见 `RESEARCH_PROTOCOL.md` 与 `DATA_DICTIONARY.md`。
