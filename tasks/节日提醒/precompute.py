#!/usr/bin/env python3
"""预计算脚本 — 一次性计算未来 N 年所有农历节日和节气的公历日期。
手动运行：python3 tasks/节日提醒/precompute.py
或每年 12 月由 run.py 自动调用（如果年份覆盖不足）。"""

import json
import math
from datetime import date, timedelta
from pathlib import Path

import ephem
from lunardate import LunarDate

HERE = Path(__file__).parent
CONFIG_PATH = HERE / "holidays.json"
OUTPUT_PATH = HERE / "precomputed.json"
YEARS_AHEAD = 10  # 预计算未来多少年

WEEKDAY_CN = {0: "周一", 1: "周二", 2: "周三", 3: "周四", 4: "周五", 5: "周六", 6: "周日"}

TERM_ANGLE = {
    "春分": 0, "清明": 15, "谷雨": 30, "立夏": 45,
    "小满": 60, "芒种": 75, "夏至": 90, "小暑": 105,
    "大暑": 120, "立秋": 135, "处暑": 150, "白露": 165,
    "秋分": 180, "寒露": 195, "霜降": 210, "立冬": 225,
    "小雪": 240, "大雪": 255, "冬至": 270, "小寒": 285,
    "大寒": 300, "立春": 315, "雨水": 330, "惊蛰": 345,
}


def solar_term_date(year, term_name):
    """精确计算指定年份某个节气的公历日期"""
    target_deg = TERM_ANGLE[term_name]
    jan1 = f"{year}/01/01"

    if target_deg == 0:
        dt = ephem.next_vernal_equinox(jan1).datetime()
    elif target_deg == 90:
        dt = ephem.next_summer_solstice(jan1).datetime()
    elif target_deg == 180:
        dt = ephem.next_autumnal_equinox(jan1).datetime()
    elif target_deg == 270:
        dt = ephem.next_winter_solstice(jan1).datetime()
    else:
        checkpoints = [0, 90, 180, 270, 360]
        for i in range(len(checkpoints) - 1):
            if checkpoints[i] < target_deg < checkpoints[i + 1]:
                lo_deg, hi_deg = checkpoints[i], checkpoints[i + 1]
                break
        else:
            lo_deg, hi_deg = 270, 360

        if lo_deg == 0:
            lo_date = ephem.next_vernal_equinox(jan1)
        elif lo_deg == 90:
            lo_date = ephem.next_summer_solstice(jan1)
        elif lo_deg == 180:
            lo_date = ephem.next_autumnal_equinox(jan1)
        else:
            lo_date = ephem.next_winter_solstice(jan1)

        if hi_deg == 360:
            hi_date = ephem.next_vernal_equinox(f"{year + 1}/01/01")
        elif hi_deg == 90:
            hi_date = ephem.next_summer_solstice(jan1)
        elif hi_deg == 180:
            hi_date = ephem.next_autumnal_equinox(jan1)
        else:
            hi_date = ephem.next_winter_solstice(jan1)

        sun = ephem.Sun()
        start = ephem.Date(lo_date)
        end = ephem.Date(hi_date)
        for _ in range(40):
            mid = ephem.Date((start + end) / 2)
            sun.compute(mid)
            ecl = ephem.Ecliptic(sun)
            lon = math.degrees(float(ecl.lon))
            if lon < target_deg:
                start = mid
            else:
                end = mid
        dt = ephem.Date((start + end) / 2).datetime()

    return dt.date()


def lunar_month_days(year, month):
    """返回农历某年某月的天数"""
    if month == 12:
        d1 = LunarDate(year, 12, 1).toSolarDate()
        d2 = LunarDate(year + 1, 1, 1).toSolarDate()
    else:
        d1 = LunarDate(year, month, 1).toSolarDate()
        d2 = LunarDate(year, month + 1, 1).toSolarDate()
    return (date(d2.year, d2.month, d2.day) - date(d1.year, d1.month, d1.day)).days


def compute_holiday_date(holiday, year):
    """计算某个节日在指定年份的公历日期，返回 date 对象或 None"""
    try:
        if holiday["date_type"] == "solar":
            return date(year, holiday["month"], holiday["day"])

        elif holiday["date_type"] == "lunar":
            lunar = LunarDate(year, holiday["month"], 1)
            solar = lunar.toSolarDate()
            day = holiday["day"]
            if day == -1:
                day = lunar_month_days(year, holiday["month"])
            lunar_exact = LunarDate(year, holiday["month"], day)
            solar = lunar_exact.toSolarDate()
            return date(solar.year, solar.month, solar.day)

        elif holiday["date_type"] == "solar_term":
            return solar_term_date(year, holiday["term_name"])

        elif holiday["date_type"] == "nth_weekday":
            # 第N个星期几，如母亲节（5月第2个周日）、父亲节（6月第3个周日）
            # n: 1-based（1=第1个），-1=最后一个
            month = holiday["month"]
            n = holiday["n"]
            target_wd = holiday["weekday"]  # 0=周一...6=周日
            first = date(year, month, 1)
            first_wd = first.weekday()
            if n > 0:
                # 第N个：计算从月初到目标星期几的偏移
                offset = (target_wd - first_wd) % 7
                day = 1 + offset + (n - 1) * 7
            else:
                # 倒数第N个：从月末往前找
                if month == 12:
                    last_day = 31
                else:
                    last_day = (date(year, month + 1, 1) - timedelta(days=1)).day
                last = date(year, month, last_day)
                last_wd = last.weekday()
                offset = (last_wd - target_wd) % 7
                day = last_day - offset + (n + 1) * 7
            return date(year, month, day)

    except Exception as e:
        print(f"  ⚠ 计算 {year} 年 {holiday['name']} 失败: {e}")
        return None


def main():
    print(f"🔮 节日预计算 — {date.today()}")

    with open(CONFIG_PATH) as f:
        config = json.load(f)

    holidays = [h for h in config["holidays"] if h.get("enabled", True)]
    today = date.today()
    start_year = today.year
    end_year = start_year + YEARS_AHEAD - 1

    print(f"📅 年份范围: {start_year}~{end_year}，共 {len(holidays)} 个节日\n")

    dates_map = {}

    for year in range(start_year, end_year + 1):
        for h in holidays:
            d = compute_holiday_date(h, year)
            if d is None:
                continue
            key = d.isoformat()
            entry = {"name": h["name"], "note": h.get("note", ""), "type": h["date_type"]}
            if key not in dates_map:
                dates_map[key] = []
            # 去重（同一天可能有多个节日）
            if entry not in dates_map[key]:
                dates_map[key].append(entry)
                print(f"  {key} → {h['name']}")

    output = {
        "generated": date.today().isoformat(),
        "years_covered": [start_year, end_year],
        "dates": dates_map,
    }

    with open(OUTPUT_PATH, "w") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    total_dates = len(dates_map)
    print(f"\n✅ 预计算完成 — {total_dates} 个日期条目 → {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
