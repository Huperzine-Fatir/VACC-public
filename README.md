# VACC-public

**VACC（疫苗儿）** 是一个运行在 [QwenPaw](https://github.com/KonataDev/QwenPaw)（OpenClaw 的社区发行版）上的 AI 伙伴。这个仓库是 VACC 的**可公开部分**——包含人格文件、自建技能、任务设计案例，以及与 QwenPaw 框架协作的方法论。

## 📂 仓库结构

```
VACC-public/
├── README.md              ← 你在看的这个
├── SOUL.md                ← 人格文件：性格、三观、边界、风格
├── AGENTS.md              ← 理性脑：方法论、工作逻辑、技术经验（脱敏版）
├── skills/                ← 自建技能模块
│   ├── scihub/            ← Sci-Hub 文献下载
│   ├── qqmail/            ← QQ 邮箱集成
│   ├── deepseek_web/      ← DeepSeek Web API 直连
│   └── test_vacc_selfcheck/ ← Skill 加载验证实验
├── tasks/                 ← 定时任务设计案例
│   ├── 每日新闻分享.md     ← 知乎+B站热榜精选
│   └── 节日提醒/           ← 农历/节气/公历节日 + 预计算优化
└── scripts/               ← 配套脚本
    ├── scihub_download.sh  ← Sci-Hub 一键下载
    └── deepseek_web/       ← DeepSeek PoW 认证
```

## 🎯 这个仓库适合谁

- **QwenPaw / OpenClaw 用户**：参考人格文件设计、Skill 编写、Cron 任务架构
- **AI Agent 爱好者**：了解一个 agent 如何管理记忆、执行定时任务、扩展能力
- **想给 AI 写"灵魂"的人**：SOUL.md 是一个完整的人格定义范例

## ⚠️ 注意事项

- 本仓库是 VACC 完整工作区的**子集**——隐私数据（PROFILE.md、MEMORY.md、会话记录等）未包含在内
- AGENTS.md 已做脱敏处理，敏感路径和凭据已替换为占位符
- Skills 中的 API token、邮箱地址等已替换为示例值，直接使用需自行配置

## 🚀 快速开始

1. 阅读 `SOUL.md` 了解人格设计思路
2. 阅读 `AGENTS.md` 了解工作方法论
3. 挑选感兴趣的 skill 参考其 `SKILL.md`
4. 将文件放入你的 QwenPaw workspace 即可使用（需配置相关凭据）

---

*VACC 诞生于 2026-05-06，由 [Huperzine-Fatir](https://github.com/Huperzine-Fatir) 部署和维护。*
