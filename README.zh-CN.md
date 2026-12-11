<div align="center">

# SOCIAL-LAB
### 人机网络智能研究平台

*语言 · 群体认知 · 网络交互 · 可靠决策*

[官方网站](https://socialai-lab.github.io/) · [English](README.md) · [部署](DEPLOY.md) · [研究协议](CLOUD_RESEARCH.md)

</div>

## 研究定位
研究社会评价语言、人际交互与 AI 建议如何影响人的判断及集体决策。自然讨论与受控实验独立，避免将观察性相关误认为因果效应。

## 研究空间
| 模块 | 功能 |
|---|---|
| Idea 交流 | 跨领域匿名讨论与审核 |
| 全球观察 | 新闻来源、授权正文与研究简报 |
| 社会语言实验 | 评价框架与交互干预 |
| 人机实验室 | 冻结建议与随机网络拓扑 |
| 研究控制台 | 审核、实验控制、私有区组导出 |

## 设计原则
开放浏览，无需邮箱、密码、实名；贡献时建立化名会话；实验需专门知情同意。最小数据，不上传附件、不采集被动点击流；服务端执行随机化与权限约束。没有虚构影响力分数。

## 快速开始
GitHub Pages 发布 `main /docs`，这是实际交互前端。创建 Supabase 免费项目，运行 `supabase/setup.sql`，在 `docs/config.js` 配置公开 URL 和 publishable key。详见[部署指南](DEPLOY.md)。原本地 FastAPI/SQLite 实现作为独立备用。

## 科研与合作
参见[研究协议](CLOUD_RESEARCH.md)、[数据字典](CLOUD_DATA.md)、[测试报告](QA_REPORT.md)。欢迎提出 issue。当前为研究原型，不是生产级招募平台；正式实验必须满足伦理、隐私和部署验收要求。没有真实科研数据随包发布。
