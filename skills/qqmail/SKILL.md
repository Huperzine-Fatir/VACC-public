---
name: qqmail
description: "Send and manage QQ mail — compose, read, search, and organize emails. Use this skill ONLY when the user explicitly asks about QQ email / QQ邮箱 / QQ mail. Triggers: 'QQ邮箱', 'qqmail', 'QQ邮件', '发邮件给', '查QQ收件箱', 'QQ已发送'. Do NOT trigger on bare '收件箱' or 'inbox' (those may refer to the agent's message inbox). If uncertain, ask which inbox the user means."
---

# QQ Mail Skill

Agent 的 QQ 邮箱能力。

> ⚠️ **注意区分：** 本 skill 仅处理 QQ 邮箱的收发。
> QwenPaw WebUI 也有一个消息收件箱（message inbox），那是另一个东西——不要混淆。
> 用户说「收件箱」时，如果上下文不明确，先确认指的是 QQ 邮箱还是 QwenPaw。
>
> 🔐 **隐私提示：** `纯数字@qq.com` 格式的邮箱地址，前面的数字大概率是对方的 QQ 号。
> 在公开场合（群聊、邮件群发等）应注意保护，避免间接泄露他人 QQ 号。

## 架构

```
发送：Python smtplib → SMTP 发件 → imaplib APPEND 存档已发送
读取：Himalaya CLI → IMAP 实时拉取
```

## 发送邮件

**唯一入口：** `scripts/send_mail.sh`

```bash
# 纯文本
bash scripts/send_mail.sh "收件人地址" "主题" "正文内容"

# 正文从 stdin 传入（适合长文本或管道）
echo "正文" | bash scripts/send_mail.sh "收件人" "主题"

# 带附件
bash scripts/send_mail.sh "收件人" "主题" "正文" /path/to/file1.pdf /path/to/file2.png
```

**内部实现：**
1. Python `smtplib.SMTP_SSL` → `smtp.qq.com:465` 发送
2. Python `imaplib.IMAP4_SSL` → `imap.qq.com:993` APPEND 到「Sent Messages」
3. 发件显示名和地址由配置文件设定

## 查收件箱

使用 Himalaya CLI：

```bash
# 收件箱列表
himalaya envelope list

# 分页
himalaya envelope list --page 1 --page-size 20

# 查看其他文件夹
himalaya envelope list --folder "Sent Messages"
himalaya envelope list --folder "Junk"

# 列出所有文件夹
himalaya folder list
```

## 读邮件

```bash
# 读第 N 封（纯文本渲染）
himalaya message read 42

# 导出原始 MIME
himalaya message export 42 --full

# 下载附件
himalaya attachment download 42 --dir ~/Downloads
```

## 搜索

```bash
# 按发件人
himalaya envelope list from user@example.com

# 按主题关键词
himalaya envelope list subject 测试
```

## 管理

```bash
# 删除
himalaya message delete 42

# 移动
himalaya message move 42 "Archive"

# 标记已读
himalaya flag add 42 --flag seen
```

## 关键文件

| 文件 | 说明 |
|------|------|
| `scripts/send_mail.sh` | 发件脚本（Python SMTP + IMAP APPEND） |
| `~/.config/himalaya/config.toml` | Himalaya 账户配置 |
| `~/.himalaya_qq_pass` | QQ 邮箱授权码（chmod 600，不入版本控制） |

## 已知限制

- Himalaya `template send` 不可用 — QQ 邮箱 IMAP APPEND 后 UID 响应格式不被 Himalaya 识别，报 `cannot find UID of appended IMAP message`。发送全部走 `send_mail.sh`。
- Himalaya 读取端完全正常，可放心使用。
- `message.send.save-to-folder` 在 config.toml 中已注释（避免 Himalaya 自己尝试 APPEND）。

## 收件人速查

> ⚠️ 此处为示例格式，实际收件人信息应配置在 `MEMORY.md` 或 `PROFILE.md` 中，不纳入公开版本控制。
>
> | 人物 | 邮箱 |
> |------|------|
> | 用户A | `user_a@qq.com` |
