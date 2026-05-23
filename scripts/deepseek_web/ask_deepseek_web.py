#!/usr/bin/env python3
"""
ask_deepseek_web.py — 通过 DeepSeek Chat 内部 API 获取 AI 回复。
无需浏览器，纯 HTTP 请求，极省 token。

用法:
    echo "你的问题" | python3 scripts/ask_deepseek_web.py
    python3 scripts/ask_deepseek_web.py "你的问题"
    python3 scripts/ask_deepseek_web.py --prompt "你的问题"

首次使用:
    创建 scripts/deepseek_auth.json，包含:
    {
        "cookie": "HWWAFSESTIME=...; HWWAFSESID=...; ds_session_id=...",
        "authorization": "Bearer +rKQL2lHA8X..."
    }
"""

import argparse
import base64
import hashlib
import json
import os
import struct
import sys
import time
from pathlib import Path

from curl_cffi import requests

SCRIPT_DIR = Path(__file__).resolve().parent
AUTH_FILE = SCRIPT_DIR / "deepseek_auth.json"
SESSION_FILE = SCRIPT_DIR / "deepseek_session.json"

BASE_URL = "https://chat.deepseek.com"
API_PREFIX = "/api/v0"

# TLS 伪装成 Chrome 131（与 DeepSeek 网页一致）
IMPERSONATE = "chrome131"


# ============================================================
#  PoW Solver
# ============================================================

class DeepSeekPoW:
    """
    破解 DeepSeekHashV1 工作量证明。
    优先使用 Node.js WASM 求解器（与网页端完全一致），
    若 Node 不可用则回退到纯 Python 实现。
    """

    def solve(self, config: dict) -> str:
        """返回 base64 编码的 x-ds-pow-response"""
        # 优先用 Node.js WASM
        result = self._solve_via_node(config)
        if result:
            return result

        # 回退到纯 Python
        print("[PoW] Node.js 不可用，回退到纯 Python 求解...")
        answer = self._find_nonce(config)
        result = {
            "algorithm": config["algorithm"],
            "challenge": config["challenge"],
            "salt": config["salt"],
            "answer": answer,
            "signature": config["signature"],
            "target_path": config["target_path"],
        }
        return base64.b64encode(json.dumps(result).encode()).decode()

    def _solve_via_node(self, config: dict) -> str | None:
        """调用 Node.js WASM 求解器"""
        import subprocess
        pow_js = SCRIPT_DIR / "pow_solver.js"
        if not pow_js.exists():
            return None
        try:
            input_json = json.dumps(config)
            result = subprocess.run(
                ["node", str(pow_js), input_json],
                capture_output=True, text=True, timeout=300,
                cwd=str(SCRIPT_DIR),
            )
            if result.returncode == 0 and result.stdout.strip():
                # stdout 最后一行是 base64 编码的 PoW 响应
                lines = result.stdout.strip().split("\n")
                pow_resp = lines[-1]  # 取最后一行
                # 验证是有效的 base64
                decoded = base64.b64decode(pow_resp)
                answer = json.loads(decoded).get("answer")
                print(f"[PoW-WASM] nonce={answer}")
                return pow_resp
            return None
        except FileNotFoundError:
            return None
        except Exception as e:
            print(f"[PoW-WASM] 失败: {e}")
            return None

    def _find_nonce(self, config: dict) -> int:
        challenge = config["challenge"]
        salt = config["salt"]
        difficulty = config["difficulty"]
        expire_at = config["expire_at"]

        prefix = f"{salt}_{expire_at}_"
        max_uint32 = 2 ** 32
        threshold = max_uint32 // difficulty

        start = time.time()
        for nonce in range(10_000_000):
            data = prefix + str(nonce)
            hash_input = (challenge + data).encode()
            h = hashlib.sha3_256(hash_input).digest()
            value = struct.unpack("<I", h[:4])[0]
            if value < threshold:
                elapsed = time.time() - start
                ips = (nonce + 1) / elapsed if elapsed > 0 else 0
                print(f"[PoW] nonce={nonce} ({elapsed:.2f}s, {ips:.0f} iter/s)")
                return nonce

        raise RuntimeError(f"PoW 未在 10M 次内找到解")


# ============================================================
#  DeepSeek Chat API Client
# ============================================================

def load_auth():
    if AUTH_FILE.exists():
        with open(AUTH_FILE) as f:
            return json.load(f)
    return None


def load_session():
    if SESSION_FILE.exists():
        with open(SESSION_FILE) as f:
            return json.load(f)
    return None


def save_session(session_data):
    with open(SESSION_FILE, "w") as f:
        json.dump(session_data, f)


def ds_headers(auth, extra=None):
    """构造 DeepSeek API 请求头"""
    h = {
        "Accept": "*/*",
        "Accept-Language": "zh-CN,zh;q=0.9",
        "authorization": auth["authorization"],
        "Content-Type": "application/json",
        "Cookie": auth["cookie"],
        "Origin": BASE_URL,
        "Referer": f"{BASE_URL}/",
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/131.0.0.0 Safari/537.36"
        ),
        "x-app-version": "2.0.2",
        "x-client-locale": "zh_CN",
        "x-client-platform": "web",
        "x-client-version": "2.0.2",
    }
    if extra:
        h.update(extra)
    return h


def create_chat_session(auth):
    url = f"{BASE_URL}{API_PREFIX}/chat_session/create"
    resp = requests.post(url, headers=ds_headers(auth), json={},
                         timeout=30, impersonate=IMPERSONATE)
    resp.raise_for_status()
    data = resp.json()
    sid = data.get("data", {}).get("biz_data", {}).get("chat_session", {}).get("id")
    if not sid:
        sid = data.get("chat_session_id")
    if not sid:
        raise Exception(f"无法获取 chat_session_id: {data}")
    print(f"[INFO] 会话: {sid}")
    return sid


def get_pow_challenge(auth, target_path="/api/v0/chat/completion"):
    url = f"{BASE_URL}{API_PREFIX}/chat/create_pow_challenge"
    payload = {"target_path": target_path}
    resp = requests.post(url, headers=ds_headers(auth), json=payload,
                         timeout=30, impersonate=IMPERSONATE)
    resp.raise_for_status()
    raw = resp.json()
    challenge = raw.get("data", {}).get("biz_data", {}).get("challenge", {})
    if not challenge:
        challenge = raw.get("challenge", raw)
    print(f"[INFO] PoW: difficulty={challenge.get('difficulty')}")
    return challenge


def send_message(auth, session_id, prompt, thinking=False, search=False, pow_response=None):
    url = f"{BASE_URL}{API_PREFIX}/chat/completion"
    extra = {}
    if pow_response:
        extra["x-ds-pow-response"] = pow_response

    payload = {
        "chat_session_id": session_id,
        "parent_message_id": None,
        "model_type": "expert",
        "prompt": prompt,
        "ref_file_ids": [],
        "thinking_enabled": thinking,
        "search_enabled": search,
        "preempt": False,
    }

    resp = requests.post(
        url, headers=ds_headers(auth, extra), json=payload,
        timeout=(30, 900), impersonate=IMPERSONATE, stream=True,
    )
    resp.raise_for_status()

    full_text = []
    fragment_types = {}
    current_fragment_id = None
    got_close = False
    last_data_time = time.time()
    heartbeat_timeout = 60

    for line in resp.iter_lines():
        if not line:
            now = time.time()
            if now - last_data_time > heartbeat_timeout:
                print(f"\n[WARN] {heartbeat_timeout}s 无数据", file=sys.stderr)
                break
            continue

        last_data_time = time.time()
        line = line.decode() if isinstance(line, bytes) else line

        if line.startswith("event:"):
            if line[6:].strip() == "close":
                got_close = True
                break
            continue

        if not line.startswith("data:"):
            continue

        try:
            data = json.loads(line[6:])
        except json.JSONDecodeError:
            continue

        v = data.get("v")
        p = data.get("p")   # path
        o = data.get("o")   # operation: APPEND / SET / BATCH

        # --- p/o/v 格式：新 fragment 追加 ---
        if p == "response/fragments" and o == "APPEND" and isinstance(v, list):
            for frag in v:
                fid = frag.get("id")
                ftype = frag.get("type", "")
                content = frag.get("content", "")
                if fid is not None and ftype:
                    fragment_types[fid] = ftype
                    current_fragment_id = fid
                if ftype == "RESPONSE" and content:
                    print()
                    full_text.append(content)
                    print(content, end="", flush=True)
                elif ftype == "THINK" and content:
                    print("[思考中...]", end="", flush=True)
                    full_text.append(content)
            continue

        # --- p/o/v 格式：fragment 内容增量 ---
        if p == "response/fragments/-1/content" and isinstance(v, str) and current_fragment_id:
            ftype = fragment_types.get(current_fragment_id, "RESPONSE")
            full_text.append(v)
            if ftype != "THINK":
                print(v, end="", flush=True)
            continue

        # --- v 为 dict: 初始响应 ---
        if isinstance(v, dict) and "response" in v:
            fragments = v.get("response", {}).get("fragments", [])
            for frag in fragments:
                fid = frag.get("id")
                ftype = frag.get("type", "")
                content = frag.get("content", "")
                if fid is not None and ftype:
                    fragment_types[fid] = ftype
                    current_fragment_id = fid
                if content:
                    full_text.append(content)
                    if ftype == "THINK":
                        print("[思考中...]", end="", flush=True)
            continue

        # --- v 为 dict: fragment 切换（旧格式，保留兼容） ---
        if isinstance(v, dict) and "fragments" in v:
            for frag in v.get("fragments", []):
                fid = frag.get("id")
                ftype = frag.get("type", "")
                if fid is not None and ftype:
                    fragment_types[fid] = ftype
                    current_fragment_id = fid
                    if ftype == "RESPONSE":
                        print()
            continue

        # --- v 为字符串: 旧格式增量 ---
        if isinstance(v, str) and current_fragment_id:
            ftype = fragment_types.get(current_fragment_id, "RESPONSE")
            full_text.append(v)
            if ftype != "THINK":
                print(v, end="", flush=True)

    print()

    reply = "".join(full_text)
    if reply.endswith("FINISHED"):
        reply = reply[:-8].rstrip()

    return reply


def main():
    parser = argparse.ArgumentParser(description="DeepSeek Chat 内部 API 客户端")
    parser.add_argument("prompt", nargs="?", help="提示词（也支持管道输入）")
    parser.add_argument("--prompt", "-p", dest="prompt_opt", help="提示词")
    parser.add_argument("--new-session", "-n", action="store_true", help="强制创建新会话")
    parser.add_argument("--thinking", action="store_true", help="启用深度思考（可能不稳定）")
    parser.add_argument("--search", action="store_true", help="启用联网搜索")
    args = parser.parse_args()

    prompt = args.prompt or args.prompt_opt
    if not prompt:
        if not sys.stdin.isatty():
            prompt = sys.stdin.read().strip()
        else:
            print("[ERROR] 请提供 prompt", file=sys.stderr)
            sys.exit(1)
    if not prompt:
        print("[ERROR] prompt 不能为空", file=sys.stderr)
        sys.exit(1)

    auth = load_auth()
    if not auth:
        print(f"[ERROR] 未找到 {AUTH_FILE}", file=sys.stderr)
        print('请创建: {"cookie": "...", "authorization": "Bearer ..."}', file=sys.stderr)
        sys.exit(1)

    # 会话管理
    session_data = load_session() if not args.new_session else None
    session_id = session_data.get("chat_session_id") if session_data else None
    if not session_id:
        session_id = create_chat_session(auth)
        save_session({"chat_session_id": session_id})

    # PoW
    challenge_data = get_pow_challenge(auth)
    pow_solver = DeepSeekPoW()
    pow_response = pow_solver.solve(challenge_data)

    # 发送消息
    reply = send_message(
        auth, session_id, prompt,
        thinking=args.thinking if args.thinking else False,
        search=args.search,
        pow_response=pow_response,
    )

    return reply


if __name__ == "__main__":
    main()
