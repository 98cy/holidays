#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成「国内外节假日」iOS 订阅日历 (holidays.ics)

数据源：
  - 中国法定节假日：NateScarlet/holiday-cn (国务院办公厅公告)
  - 国外公共假期：Nager.Date (date.nager.at)
用法：python3 gen_holiday_ics.py
输出：holidays.ics（含 2026、2027 年）
"""
import json, os, glob, hashlib, datetime, urllib.request

YEARS = ["2026", "2027"]
COUNTRIES = {
    "US": "美", "GB": "英", "JP": "日", "DE": "德", "FR": "法",
    "KR": "韩", "CA": "加", "AU": "澳", "SG": "新",
}
CN_ORDER = ["US", "GB", "JP", "DE", "FR", "KR", "CA", "AU", "SG"]

# Nager.Date 英文名 -> 中文名
TRANS = {
    "All Saints' Day": "诸圣节",
    "Armistice Day": "停战纪念日",
    "Ascension Day": "耶稣升天节",
    "Assumption Day": "圣母升天节",
    "Australia Day": "澳大利亚国庆日",
    "Autumnal Equinox Day": "秋分日",
    "Bastille Day": "法国国庆日",
    "Buddha's Birthday": "佛诞节",
    "Canada Day": "加拿大国庆日",
    "Children's Day": "儿童节",
    "Chinese New Year": "农历新年",
    "Christmas Day": "圣诞节",
    "Chuseok": "秋夕（韩国中秋）",
    "Columbus Day": "哥伦布日",
    "Coming of Age Day": "成人节",
    "Constitution Day": "制宪节",
    "Constitution Memorial Day": "宪法纪念日",
    "Culture Day": "文化日",
    "Deepavali": "屠妖节",
    "Early May Bank Holiday": "五月银行假日",
    "Easter Monday": "复活节星期一",
    "Foundation Day": "开天节",
    "German Unity Day": "德国统一日",
    "Good Friday": "耶稣受难日",
    "Greenery Day": "绿之日",
    "Hangul Day": "韩文日",
    "Hari Raya Haji": "哈芝节（古尔邦节）",
    "Hari Raya Puasa": "开斋节",
    "Independence Day": "独立日",
    "Independence Movement Day": "三一节",
    "Juneteenth National Independence Day": "六月节",
    "Labour Day": "劳动节",
    "Labour Thanksgiving Day": "勤劳感谢日",
    "Liberation Day": "光复节",
    "Local Election Day": "地方选举日",
    "Lunar New Year": "农历新年",
    "Marine Day": "海之日",
    "Martin Luther King, Jr. Day": "马丁·路德·金纪念日",
    "Memorial Day": "阵亡将士纪念日",
    "Mountain Day": "山之日",
    "National Day": "国庆日",
    "National Day for Truth and Reconciliation": "真相与和解日",
    "National Foundation Day": "建国纪念日",
    "New Year's Day": "元旦",
    "Presidents Day": "总统日",
    "Respect for the Aged Day": "敬老日",
    "Shōwa Day": "昭和之日",
    "Sports Day": "体育日",
    "Spring Bank Holiday": "春季银行假日",
    "St. Stephen's Day": "圣斯德望日",
    "Thanksgiving": "感恩节",
    "Thanksgiving Day": "感恩节",
    "The Emperor's Birthday": "天皇诞辰",
    "Vernal Equinox Day": "春分日",
    "Vesak Day": "卫塞节",
    "Veterans Day": "退伍军人节",
    "Victoria Day": "维多利亚日",
    "Victory in Europe Day": "欧洲胜利日",
    "Whit Monday": "圣灵降临节星期一",
}
# 额外补充的知名国际节日（非公共假期）
EXTRA_INTL = [
    ("2026-02-14", "情人节", "Valentine's Day"),
    ("2027-02-14", "情人节", "Valentine's Day"),
    ("2026-04-01", "愚人节", "April Fools' Day"),
    ("2027-04-01", "愚人节", "April Fools' Day"),
    ("2026-10-31", "万圣节", "Halloween"),
    ("2027-10-31", "万圣节", "Halloween"),
    ("2026-12-24", "平安夜", "Christmas Eve"),
    ("2027-12-24", "平安夜", "Christmas Eve"),
]


def ensure_data():
    """下载缺失的数据文件（幂等）"""
    for y in YEARS:
        fn = f"{y}.json"
        if not os.path.exists(fn):
            url = f"https://raw.githubusercontent.com/NateScarlet/holiday-cn/master/{y}.json"
            urllib.request.urlretrieve(url, fn)
    for c in COUNTRIES:
        for y in YEARS:
            fn = f"{c}_{y}.json"
            if not os.path.exists(fn):
                url = f"https://date.nager.at/api/v3/PublicHolidays/{y}/{c}"
                urllib.request.urlretrieve(url, fn)


def parse_date(s):
    return datetime.date.fromisoformat(s)


def ics_escape(s):
    return (s.replace("\\", "\\\\").replace(";", "\\;")
             .replace(",", "\\,").replace("\n", "\\n"))


def fold(line):
    """RFC 5545 折行：每行不超过 75 个 UTF-8 字节，续行以空格开头"""
    out, cur, n = [], "", 0
    for ch in line:
        b = len(ch.encode("utf-8"))
        if n + b > 75:
            out.append(cur)
            cur = " " + ch
            n = 1 + b
        else:
            cur += ch
            n += b
    out.append(cur)
    return "\r\n".join(out)


def uid(kind, key):
    h = hashlib.md5(key.encode("utf-8")).hexdigest()[:16]
    return f"{kind}-{h}@minis-holidays"


def vevent(uid_str, date_start, date_end, summary, description, categories=None):
    lines = [
        "BEGIN:VEVENT",
        f"UID:{uid_str}",
        f"DTSTAMP:{STAMP}",
        f"DTSTART;VALUE=DATE:{date_start.strftime('%Y%m%d')}",
        f"DTEND;VALUE=DATE:{date_end.strftime('%Y%m%d')}",
        f"SUMMARY:{ics_escape(summary)}",
    ]
    if description:
        lines.append(f"DESCRIPTION:{ics_escape(description)}")
    if categories:
        lines.append(f"CATEGORIES:{ics_escape(categories)}")
    lines.append("TRANSP:TRANSPARENT")
    lines.append("END:VEVENT")
    return lines


def build_cn_events(events, seen):
    for y in YEARS:
        d = json.load(open(f"{y}.json", encoding="utf-8"))
        days = d["days"]
        i = 0
        while i < len(days):
            cur = days[i]
            d0 = parse_date(cur["date"])
            if not cur["isOffDay"]:
                # 调休上班单日事件
                summary = f"【调休上班】{cur['name']}"
                desc = f"中国法定节假日调休安排：{cur['name']}调休补班，记得上班。来源：国务院办公厅 {y} 年节假日安排"
                key = f"cn-work-{cur['date']}-{cur['name']}"
                if key not in seen:
                    seen.add(key)
                    events.append((d0, 1, vevent(
                        uid("cn-work", key), d0, d0 + datetime.timedelta(days=1),
                        summary, desc, "中国·调休上班")))
                i += 1
                continue
            # 连续的同名放假日合并为一个多日事件
            j = i
            while (j + 1 < len(days) and days[j + 1]["isOffDay"]
                   and days[j + 1]["name"] == cur["name"]
                   and parse_date(days[j + 1]["date"]) == parse_date(days[j]["date"]) + datetime.timedelta(days=1)):
                j += 1
            start = parse_date(days[i]["date"])
            end = parse_date(days[j]["date"]) + datetime.timedelta(days=1)
            n = (end - start).days
            summary = f"{cur['name']}假期 · {n}天" if n > 1 else f"{cur['name']}假期"
            desc = (f"中国法定节假日：{cur['name']}放假 {n} 天"
                    f"（{start.strftime('%-m/%-d')}–{(end - datetime.timedelta(days=1)).strftime('%-m/%-d')}）"
                    f"\n来源：国务院办公厅 {y} 年部分节假日安排")
            key = f"cn-off-{start.isoformat()}-{cur['name']}"
            if key not in seen:
                seen.add(key)
                events.append((start, n, vevent(
                    uid("cn-off", key), start, end, summary, desc, "中国·法定节假日")))
            i = j + 1


def build_intl_events(events, seen):
    groups = {}  # (date, cn_name) -> {"english": set(), "countries": set()}
    for c in COUNTRIES:
        for y in YEARS:
            d = json.load(open(f"{c}_{y}.json", encoding="utf-8"))
            for h in d:
                if not h.get("global"):
                    continue
                name = h["name"]
                cn = TRANS.get(name, name)
                key = (h["date"], cn)
                g = groups.setdefault(key, {"english": set(), "countries": set()})
                g["english"].add(name)
                g["countries"].add(c)
    for (date_s, cn), g in sorted(groups.items()):
        d0 = parse_date(date_s)
        codes = [c for c in CN_ORDER if c in g["countries"]]
        tags = "/".join(COUNTRIES[c] for c in codes)
        summary = f"{cn}（{tags}）"
        desc = f"国际公共假期：{cn}\n英文名：{' / '.join(sorted(g['english']))}\n国家/地区：" + "、".join(
            {"US": "美国", "GB": "英国", "JP": "日本", "DE": "德国", "FR": "法国",
             "KR": "韩国", "CA": "加拿大", "AU": "澳大利亚", "SG": "新加坡"}[c] for c in codes)
        key = f"intl-{date_s}-{cn}"
        if key in seen:
            continue
        seen.add(key)
        events.append((d0, 1, vevent(
            uid("intl", key), d0, d0 + datetime.timedelta(days=1),
            summary, desc, "国际·公共假期")))
    for date_s, cn, en in EXTRA_INTL:
        d0 = parse_date(date_s)
        key = f"intl-extra-{date_s}-{cn}"
        if key in seen:
            continue
        seen.add(key)
        events.append((d0, 1, vevent(
            uid("intl", key), d0, d0 + datetime.timedelta(days=1),
            f"{cn}（国际）", f"国际知名节日：{cn} / {en}", "国际·节日")))


def main():
    global STAMP
    STAMP = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    ensure_data()
    events, seen = [], set()
    build_cn_events(events, seen)
    build_intl_events(events, seen)
    events.sort(key=lambda e: (e[0], e[2][4]))

    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Minis//Holiday Calendar CN+Intl//ZH",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "X-WR-CALNAME:国内外节假日",
        "X-WR-CALDESC:中国法定节假日（含调休）＋ 国际主要公共节假日（美英日德法韩加澳新）",
        "X-WR-TIMEZONE:Asia/Shanghai",
        "REFRESH-INTERVAL;VALUE=DURATION:PT12H",
        "X-PUBLISHED-TTL:PT12H",
    ]
    for _, _, ev in events:
        lines.extend(ev)
    lines.append("END:VCALENDAR")
    content = "\r\n".join(fold(l) for l in lines) + "\r\n"
    with open("holidays.ics", "w", encoding="utf-8", newline="") as f:
        f.write(content)
    print(f"已生成 holidays.ics：{len(events)} 个事件，{len(content)} 字节")
    # 统计
    cn_off = sum(1 for e in events if any("中国·法定节假日" in x for x in e[2]))
    cn_work = sum(1 for e in events if any("中国·调休上班" in x for x in e[2]))
    intl = sum(1 for e in events if any("国际·" in x for x in e[2]))
    print(f"中国放假 {cn_off} 段 / 调休上班 {cn_work} 天 / 国际 {intl} 天")


if __name__ == "__main__":
    main()
