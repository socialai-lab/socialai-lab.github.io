# SOCIAL-LAB — 零额外云费用部署 / Zero-extra-cloud-cost deployment

截至 2026-12-11，HF 官方文档说明新建 Docker/Gradio compute Space 即使 CPU Basic 不按小时计费，也需付费计划。Static Space 不运行 Python。参见 https://huggingface.co/docs/hub/spaces-overview 。HF 包保留兼容部署方案，但不能承诺免费。Inference Providers 同样不能保证免费额度。推荐在自己的电脑上运行，GitHub Pages 仅负责公开项目页。

## 1. 本地 Mac / Windows（合成 QA）
安装 Python 3.11，解压包，终端 cd 进入包含 app.py 的目录。
```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python run_demo.py
```
Windows PowerShell 用 `py -3.11 -m venv .venv` 和 `.\.venv\Scripts\Activate.ps1`（或直接 `.\.venv\Scripts\python.exe`）。打开 http://localhost:7860 ，终端显示邀请和管理员密钥。右上角切换 EN/中文，保留同一标签页的参与者 token；管理员重新登录，未提交内容丢失，计时实验中不要切换。界面本地化不改变原始报道、参与者文本、固定英文刺激、任务/选项和模型输出。服务端错误/技术标识仍可能为英文。正式跨语言研究需要单独审查翻译、固定版本及随机设计。

GitHub：创建新公开 repo，上传源码根目录（绝不上传 data/、密钥、私有日志），Settings > Pages > Deploy from a branch > main > /docs。只在已有安全 HTTPS 实验服务时修改 docs/config.js 的 SPACE_URL；静态网页不是实验后端。

## 2. RSS（仅在确认许可后配置）
例如仅在核实来源允许本站相应用途后，在启动服务的同一终端设置：
```sh
export LAB_V4_ALLOWED_FEEDS='["https://www.espn.com/espn/rss/nba/news"]'
export LAB_V4_POLL_MIN=15
python run_demo.py
```
PowerShell 用 `$env:LAB_V4_ALLOWED_FEEDS='["https://www.espn.com/espn/rss/nba/news"]'` 和 `$env:LAB_V4_POLL_MIN='15'`。已有服务先 Ctrl+C。人机研究控制台 > 全球新闻来源 > 选允许列表中的地址 > 填来源名/领域/联赛/授权依据 > metadata 或其他已许可模式 > 保存 > 立即抓取 > 内容审核 > 批准。参与者登录后在全球观察中查看。候选地址见 NEWS_SETUP.md；CBA Google News 是非官方发现源；外部端点、网络及权限未实测。全文只导入获得授权或原创内容；RSS 不是转载许可。服务关机/休眠即停止轮询。

## 3. 本地真实 LLM（不调用付费 API）
安装 https://ollama.com/download 并启动 Ollama；下载本地模型（约 1 GB，实际磁盘与内存依机器）：
```sh
ollama pull qwen2.5:1.5b
ollama list
ollama run qwen2.5:1.5b
```
用 `/bye` 退出 CLI 对话。保持 Ollama 服务运行，Mac 上启动后在平台终端运行：
```sh
export LAB_OLLAMA_MODEL='qwen2.5:1.5b'
python run_demo.py
```
PowerShell 用 `$env:LAB_OLLAMA_MODEL='qwen2.5:1.5b'`。人机研究控制台 > 代理版本管理 > 生成待审核 LLM 建议 > 批准 > 创建平衡区组时选择 ollama 版本。只向 localhost:11434 发送固定虚构任务，未发送参与者内容；使用下载的本地模型，不使用云模型。不暴露 Ollama 端口。真实模型调用未在本环境完成；模拟接口测试验证了请求及存档。预生成建议是 LLM 输出，实验中的问答仍为脚本。HF 仍可选，但不保证免费。

## 4. 多设备 QA、备份、研究审批
本地同一信任局域网，合成账号测试：`python run_demo.py --lan`，查宿主私网地址（Mac `ipconfig getifaddr en0`，Windows `ipconfig`），其他设备访问 `http://私网地址:7860`。限制防火墙到可信局域网，勿做路由器公网端口映射；仅合成测试。测试四格完整区组需 16 个独立合成账户（每房 4 个）；先用 4 个测试一个房间，房间分配条件随机。人机研究控制台生成区组并分发代码；每个账号独立浏览器会话；完成 baseline→first→round1/2→final→optional，检查导出，不要把测试数据当真实数据。`python backup_db.py data/demo.sqlite3 exports/demo-backup.sqlite3`（新路径，快照会检查 integrity_check）。正式数据须使用机构批准的 HTTPS 环境、独立数据库、受控权限、批准的同意和退出方案及功效分析；同学/朋友不自动免审。不要把真实记录上传 GitHub 或公开 Space。

如只需公网演示，可在 Render 免费 Web Service 连接 GitHub repo，Runtime Docker，Free instance，配置 LAB_DEMO=1、独立高强度 LAB_ADMIN_TOKEN / LAB_INVITE_CODE、LAB_V4_POLL_MIN=15（可选）。默认 Docker 端口 7860。Render 免费服务休眠/重启丢失 SQLite 文件，**只适合合成测试**，不适合研究数据，不承诺全天运行；不支持直接调用你电脑的 localhost Ollama。https://render.com/docs/free 。若使用已有 HF 可运行 compute Space，参照 README 的 Docker 方式但先确认费用及存储；不要选择收费资源来冒充零成本。
