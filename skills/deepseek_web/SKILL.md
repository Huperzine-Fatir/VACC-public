---
name: deepseek_web
description: "Access DeepSeek official web API directly. Use for tasks that need the DeepSeek web portal (chat.deepseek.com) rather than QwenPaw's standard API routing."
---
# DeepSeek Web API Skill

## 触发条件（白名单机制）

**当前白名单为空。** 默认所有任务走 QwenPaw 标准 API，不触发此 skill。

白名单采用**精确任务类型匹配**。只有任务描述包含以下关键词之一时，才路由到 DeepSeek Web：

```
# 白名单（当前为空）
# 格式：每行一个任务类型关键词
# 示例（需要时取消注释并启用）：
# 文本翻译
# 代码生成
# 长文总结
# 文章撰写
```

**添加方式：** 在 `AGENTS.md` 中与用户协商后，直接编辑此文件的白名单列表。

**路由逻辑：**
1. 收到任务 → 检查任务描述是否命中白名单关键词
2. 命中 → 调用 `scripts/deepseek_web/ask_deepseek_web.py`
3. 未命中 → 走标准 API（默认行为）

## 调用方式

```bash
echo "你的问题" | python3 scripts/deepseek_web/ask_deepseek_web.py
python3 scripts/deepseek_web/ask_deepseek_web.py "你的问题"
python3 scripts/deepseek_web/ask_deepseek_web.py --prompt "你的问题"
```

**选项：**
- `--thinking`：启用深度思考模式（THINK fragment 包含完整回答）
- `--search`：启用联网搜索
- `--new-session` / `-n`：强制创建新对话会话

## 工作原理

1. 通过 `curl_cffi` 伪装 Chrome TLS 指纹，向 DeepSeek Chat 内部 API 发 HTTP 请求
2. 创建聊天会话 (`POST /api/v0/chat_session/create`)
3. 获取 PoW 挑战 (`POST /api/v0/chat/create_pow_challenge`)
4. 用 Node.js WASM 求解器破解 PoW（`DeepSeekHashV1` 算法）
5. 发送消息并流式接收 SSE 回复 (`POST /api/v0/chat/completion`)
6. 解析 SSE 流，提取回答文本（自动过滤深度思考内容）

## 依赖

- Python 包：`curl_cffi`, `requests`
- Node.js（用于 WASM PoW 求解器，若不可用则回退纯 Python）
- 认证文件：`scripts/deepseek_web/deepseek_auth.json`

## 认证文件

`scripts/deepseek_web/deepseek_auth.json` 格式：
```json
{
    "cookie": "HWWAFSESTIME=...; HWWAFSESID=...; ds_session_id=...",
    "authorization": "Bearer ..."
}
```

Cookie 和 Authorization 从浏览器 DevTools → Network → 任意 `chat.deepseek.com` 请求 → Request Headers 中获取。**会过期（约几小时），需手动刷新。**

## 相关文件

| 文件 | 用途 |
|------|------|
| `scripts/deepseek_web/ask_deepseek_web.py` | 主脚本 |
| `scripts/deepseek_web/pow_solver.js` | Node.js WASM PoW 求解器 |
| `scripts/deepseek_web/sha3_wasm_bg.wasm` | WASM 二进制（SHA3-256） |
| `scripts/deepseek_web/deepseek_auth.json` | 认证信息（不纳入版本控制） |
| `scripts/deepseek_web/deepseek_auth.example.json` | 认证模板 |
| `scripts/deepseek_web/deepseek_session.json` | 缓存的会话 ID（自动生成） |
