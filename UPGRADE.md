# SOCIAL-LAB — 网站与社区升级 / Community and editorial upgrade

本包为增量更新；你的 GitHub Pages、Supabase、管理员、已有 Tester 和 Turnstile 配置均保留。**没有 `docs/config.js`，不覆盖现有公开连接参数。** 不是全量部署包，不要删除原仓库。

## 上线顺序
1. 建议先在独立测试数据库执行 SQL；真实项目已有数据应先做备份（按机构要求保存，不上传公开仓库）。保持正式招募关闭。可先关闭讨论入口，缩短升级期写入。
2. Supabase SQL Editor → New query → 完整运行 `supabase/community_upgrade.sql`。成功后再运行 `supabase/news_ingestion.sql`。不要运行原 setup.sql 或任何测试 SQL。两份迁移均为事务式增量；重跑不会清空记录。`create_news_key.sql` 仅在需要新建/轮换新闻凭据时运行。
3. GitHub 上传本包全部根目录文件，保持原路径（尤其 docs、supabase、scripts、.github/workflows）。覆盖同名文件。Pages 保持 main /docs。无需修改 `config.js`，也不要覆盖已启用的 `scripts/feeds.json`（本包只提供 feeds.candidates.json）。Mac Command+Shift+. 显示隐藏文件夹。
4. GitHub Actions 检查 Cloud research protocol checks、Pages build and deployment。前者使用独立 PostgreSQL 服务运行旧协议及新 SQL 集成测试，不连接真实 Supabase。若失败，不开启公开招募，保存报错。刷新网站检查 Overview、Discover、Today；点击页面底部 Researcher access 登录。管理员登录后左栏才显示 Research Console。中英文切换继续使用原实现，管理员会话仅在内存中，切换语言后需重新登录。
5. 在两个独立浏览器用合成身份完成：新建投票、审核、各自投一次、尝试重复投票；发起辩论，测试支持/质疑/提问；验证普通用户无管理权；测试真实 CAPTCHA。至少五个不同测试身份后投票者才看到比例。既有旧评论显示为 Perspective。删除/隐藏测试内容；不要把合成数据当作科研观测。
6. 管理员 → Moderation assistant：默认关闭自动发布。确认权限与流程后，可勾选 Auto-publish low-risk discussion text。它是保守规则引擎，不是大语言模型：链接、联系方式、明显攻击、重复或极短文字进入人工待审核；其他文本可自动发布。人工审核、抽检与举报仍需保留。该规则不能可靠理解所有语言、讽刺、歧视或事实错误，不建议未经校验直接用于真实科研。自动审核可能产生选择偏差，必须记录策略并在研究分析中说明。新闻仍需独立审核。
7. 按 NEWS_AUTOMATION.md 配置自动新闻。已有授权全文/原创简报及旧实验保持可用。

## 研究与容量
- 首页只展示拓扑示意；路径动画在客户端，不写数据库，不显示估计的个人影响力。
- Discover 统一新闻、想法、投票、辩论，领域与子类。原有五类帖子兼容；以前的体育联赛和新类别统一映射。Today 使用 UTC 日期，避免把抓取时间当发布日期；新闻没有真实日期时进入 Latest，不伪造今日新闻。封面默认原创几何图案，可配置本地授权图片。
- 投票限制每人最多20个投票（每题一次），不保存设备轨迹。举报最多10条未解决记录。发帖仍最多2条，每人评论仍最多5条。投票、辩论是观察性记录，不替代随机实验；投票结果延后展示以减少从众反馈。跨设备仍是化名认证，不保证一个真实人只有一个账号。撤回会清除新增投票/举报并保留旧协议的退出处理。
- 新增数据库表全为私有，RPC 中明确检查管理员/参与者权限；350 MB 数据库写入保护。没有新的付费服务。10,000 累计 Tester 的投票最大20万行，必须实际测量索引、认证、数据库容量和出站流量，不是万人同时在线承诺。
- 原实验房间、随机化、消息可见性、导出与冻结 AI 代理保留，不修改实验刺激。

## QA
JavaScript 语法和 Python 编译通过。Chromium 使用内联真实页面文件和模拟 API 测试了首页拓扑、匿名参与、分类、投票、辩论回复、Today、管理员登录与审核开关。测试素材为合成记录。当前环境无法访问真实浏览器网络或运行 PostgreSQL；数据库测试由随附工作流在独立数据库执行，尚未声称通过。云端 CAPTCHA、跨设备、RSS 授权/连通性及压力测试必须上线后验证。前端使用原已修复 CAPTCHA 逻辑；没有实际对你的项目写入数据。
