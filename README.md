# SOCIAL-LAB · Human–AI Networked Intelligence

人类与 AI 智能体共同交互、群体认知与可靠决策研究。社会语言实验与人机混合实验使用独立数据库表和 API，旧研究数据不会被改写为人机实验。**研究原型，不是生产级招募平台。**

**平台支持中英文 UI、可选本地 Ollama、SQLite 一致性备份和局域网合成测试。零成本步骤优先见 [DEPLOY_FREE.md](DEPLOY_FREE.md)。当前 HF 新建计算型 Space 需订阅，CPU Basic 不按小时收费不等于任何账号均可免费部署。**

## 快速开始（合成测试，不收集真实数据）

Python 3.11 recommended. `pip install -r requirements.txt`，运行 `python run_demo.py`，打开 `http://localhost:7860`，终端输出本次测试的邀请与管理密钥。另开不同浏览器会话测试多人。不要把 DEMO 数据与正式数据混合。

## Hugging Face Docker Space

1. https://huggingface.co/new-space 创建 Space，SDK = Docker，CPU Basic，初期 Private。将包内根目录全部文件上传（不是把 zip 直接放在 repo）。
2. Settings → Variables and secrets. 新建 secrets `LAB_ADMIN_TOKEN`、`LAB_INVITE_CODE`，使用自己的高熵随机值。设置 `LAB_DEMO=1`（仅合成 QA）。`LAB_V4_POLL_MIN=15` 表示运行期间每 15 分钟刷新，0 禁用。默认不抓取任何未授权来源。
3. 如需跨重启持久化：配置可靠可写存储，设置 `LAB_DB` 指向数据库路径，如 `/data/sociallab.sqlite3` **仅在实际挂载并确认 SQLite 文件锁/WAL 兼容后**；不要将 SQLite 直接放在不保证锁语义的对象存储上。否则用单机持久磁盘/独立部署，定期安全备份。HF 免费 Space 休眠停止执行，重启可能丢失非持久数据。重要研究数据应在验证恢复前不要上线。详见 https://huggingface.co/docs/hub/spaces-storage 和 https://huggingface.co/docs/hub/spaces-sdks-docker。
4. Space 运行后用管理密钥打开 人机研究控制台。只有完成知情同意、伦理审查/豁免判断、隐私及安全评估、真实多人部署测试与功效分析后，才可考虑将 LAB_DEMO=0，使用独立正式数据库及邀请。默认未配置密钥时不可招募。

### GitHub 项目页

上传 GitHub 包根目录；Settings → Pages → Deploy from a branch → main → /docs。修改 `docs/config.js` 内的工作区 URL。GitHub Pages 只能展示静态项目页，不能直接运行实验后端。GitHub Actions 执行合成测试。不要将 `.env`、密钥、私有日志或数据库上传公开仓库。

## 全球新闻配置（NBA / CBA / EuroLeague / FIBA / WNBA / NCAA）

人机研究控制台支持源管理、逐条审核、授权全文/摘要/原创简报、版本指纹、原始链接与评论。**新闻源有 RSS 并不等于授权转载全文。** 先核实来源使用条款，确认允许本站用途、保存、显示及研究分析。

1. 查看 [NEWS_SETUP.md](NEWS_SETUP.md)，选择已核实权限的 RSS。将允许的完整 HTTPS URL 作为 JSON 数组加入 Space **Variable** `LAB_V4_ALLOWED_FEEDS`（不是 Secret；不得在 URL 中填入私有凭证）。例如仅在确认权利后：

```json
["https://www.espn.com/espn/rss/nba/news","https://www.talkbasket.net/euroleague/feed","https://news.google.com/rss/search?q=CBA%20basketball&hl=en-US&gl=US&ceid=US:en"]
```

2. Space 自动重启后，人机研究控制台 → Global news sources → 选择允许列表中的 URL，填写来源、领域 Sports、频道 NBA / CBA / EuroLeague 等、授权依据，选择内容模式并保存。搜索聚合来源只允许 metadata。
3. 点击立即抓取，检查结果和失败原因；新闻进入待审核版本，批准后才进入全球观察界面。禁用某个来源可用相同 URL 保存并取消启用。删除允许列表 URL 也会阻止后续抓取。需要下架现有报道时在编辑审核中隐藏对应版本。
4. 若需要阅读完整报告：使用 `licensed_full`（允许全文的来源；RSS 必须提供完整 content 字段），或者导入已获许可的全文/自己撰写的 `research_brief`。没有全文字段则降级为摘要或元数据，不伪装成完整原文。授权全文最多 30,000 字符；更长内容需在源站阅读。HTML 转纯文本；不复制外部图片或执行脚本。`feed_summary` 最长 1600 字符且必须具有显示权限。`metadata` 仅标题/链接/时间。对全文真实性与授权仍需人工复核。
5. 每篇文章可以在阅读器发表评论，需审核。它们属于观察性数据，新闻不会自动进入实验随机化；阅读器打开记录不证明阅读。固定实验材料不能随新闻实时变化。

## AI / agent 版本

默认零 API 成本：`script-v4` 预审核脚本建议 + 可交互的固定证据问答，明确标注脚本，并非实时 LLM。四名真实人类参与，绝不自动以机器人填补空位。

可选真实 LLM：在 Space Secrets 设置 `LAB_HF_TOKEN`（具有 Inference Providers 权限），Variables 设置 `LAB_AI_MODEL`（当前支持的 chat completion 模型 ID，可从 HF Playground/模型页面选择，费用及供应商可变）。人机研究控制台 → Agent registry → 生成待审核 LLM 建议 → 审核内容和模型 → 选择已批准版本创建实验 block。模型服务只收到固定的虚构任务及提示，不接收人类消息/私有数据。API 调用可能计费，明确确认后才执行。生成失败时不自动冒充 LLM。实际人机交互中的证据问答仍由固定脚本执行；LLM 建议是在实验前生成并冻结，不是自由实时多 Agent 聊天。完整 provider 集成说明 https://huggingface.co/docs/inference-providers/tasks/chat-completion 。

## 实验与分析

人机研究控制台创建 block → 四个邀请码，按预先指定的分配方案发给四人小组。因子 AI advice availability (0/1) × human topology (chain/complete)。每间房 4 人随机编号，H1 为焦点，AI arm 的 H1 收到冻结建议及可选问答权限。基线→独立判断→2×45 秒拓扑约束消息→最终选择→自愿提交任务。其他人仅看允许的邻居消息，私有评分不分享。正确答案 B 基于固定虚构数值。房间未满、缺失或退出不填零，管理员可关闭。每个账户只进一个 Human–AI 房间；避免同时进入旧实验，防止干预污染。Social Language 账户需要 Human–AI 新同意及重新报名，不自动迁移。

下载 人机实验私有导出 zip，运行 `python analysis_v4.py sociallab-human-ai-private.zip > result.json`。包含房间/区组层面的 AI 效应、拓扑交互、focal 与 peers 分开结果、实际任务完成率、正确率、置信度 Brier（0–1），缺失最坏情况边界。完整区组描述性均值/SE 并非缺失下有效的确认性推断。未满房间按计划槽位进行边界分析，未招募槽位不能称真实参与者。

## 测试与限制

`pip install -r requirements-dev.txt`; `python tests/smoke.py`; `python tests/v4_smoke.py`; `node --check static/app.js`; `node --check static/v4.js`。可选安装 Playwright/Chromium 后 `python tests/browser_v4.py previews`。仅测试本地 API/离线浏览器桥接，未部署 HF，未实际接通外部 RSS 或付费 LLM，未完成渗透测试。正式招募之前要进行独立安全、伦理、持久化、备份恢复与多设备测试。见 QA_REPORT.md、RESEARCH_PROTOCOL.md、DATA_DICTIONARY.md。没有真实研究结果。
