#!/usr/bin/env python3
"""节日提醒 — 查表匹配并输出 JSON 结果。贺词生成和消息发送由 Agent (LLM) 完成。"""

import json
import sys
from datetime import date, timedelta, datetime
from pathlib import Path

HERE = Path(__file__).parent
CONFIG_PATH = HERE / "holidays.json"
PRECOMPUTED_PATH = HERE / "precomputed.json"
LOOKAHEAD_DAYS = 7


def ensure_coverage():
    """检查预计算覆盖，不足则自动拓展"""
    if not PRECOMPUTED_PATH.exists():
        print("⚠ precomputed.json 不存在，运行预计算...", file=sys.stderr)
        import subprocess
        subprocess.run(["python3", str(HERE / "precompute.py")], check=True)

    with open(PRECOMPUTED_PATH) as f:
        pc = json.load(f)
    end_year = pc["years_covered"][1]
    next_year = date.today().year + 1
    if end_year < next_year:
        print(f"⚠ 预计算仅覆盖到 {end_year} 年，拓展中...", file=sys.stderr)
        import subprocess
        subprocess.run(["python3", str(HERE / "precompute.py")], check=True)


def match_target(target, subscribed_names, dates_map, today):
    """查表匹配单个 target，返回匹配结果"""
    today_matches = []
    upcoming_matches = []

    for d_offset in range(LOOKAHEAD_DAYS + 1):
        check_date = today + timedelta(days=d_offset)
        key = check_date.isoformat()
        entries = dates_map.get(key, [])
        for entry in entries:
            if entry["name"] in subscribed_names:
                match_info = {
                    "name": entry["name"],
                    "type": entry["type"],
                    "note": entry.get("note", ""),
                    "solar_date": key,
                    "month": check_date.month,
                    "day": check_date.day,
                    "weekday": check_date.weekday(),
                }
                if d_offset == 0:
                    today_matches.append(match_info)
                else:
                    match_info["days_away"] = d_offset
                    upcoming_matches.append(match_info)

    # 去重（同名同日期只保留一个）
    def dedup(matches):
        seen = set()
        result = []
        for m in matches:
            key = (m["name"], m["solar_date"])
            if key not in seen:
                seen.add(key)
                result.append(m)
        return result

    return {
        "name": target["name"],
        "type": target["type"],
        "id": target["id"],
        "enabled": target.get("enabled", True),
        "today_matches": dedup(today_matches),
        "upcoming_matches": dedup(upcoming_matches),
    }


def main():
    ensure_coverage()

    with open(CONFIG_PATH) as f:
        config = json.load(f)
    with open(PRECOMPUTED_PATH) as f:
        pc = json.load(f)

    dates_map = pc["dates"]
    today = date.today()

    # 建立 holiday name 索引
    holiday_index = {h["name"]: h for h in config["holidays"] if h.get("enabled", True)}

    results = []
    for target in config["targets"]:
        if not target.get("enabled", True):
            continue
        subscribed_names = set(target.get("subscribed", []))
        result = match_target(target, subscribed_names, dates_map, today)
        results.append(result)

    output = {
        "today": today.isoformat(),
        "weekday": today.weekday(),
        "targets": results,
    }

    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
