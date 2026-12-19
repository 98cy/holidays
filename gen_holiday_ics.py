#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成「国内外节假日」iOS 订阅日历 (holidays.ics)

内容（2026–2027）：
  - 中国法定节假日 & 调休上班（holiday-cn / 国务院办公厅）
  - 中国二十四节气（精确到分钟，北京时间）
  - 中国传统节日（除夕、元宵、龙抬头、寒食、上巳、七夕、中元、重阳、寒衣、下元、腊八、小年）
  - 中国公历节日 / 纪念日（妇女节、青年节、教师节…）
  - 国外知名节日（情人节、复活节、母亲节、父亲节、万圣节、感恩节、黑色星期五、平安夜、圣诞节、愚人节）

依赖：pip install lunar_python
用法：python3 gen_holiday_ics.py
"""
import json, os, hashlib, datetime, urllib.request

YEARS = ["2026", "2027"]
START = datetime.date(int(YEARS[0]), 1, 1)
END = datetime.date(int(YEARS[-1]), 12, 31)

# ---------- 二十四节气 ----------
JIEQI_ORDER = ["立春", "雨水", "惊蛰", "春分", "清明", "谷雨", "立夏", "小满",
               "芒种", "夏至", "小暑", "大暑", "立秋", "处暑", "白露", "秋分",
               "寒露", "霜降", "立冬", "小雪", "大雪", "冬至", "小寒", "大寒"]
JIEQI_DESC = {
    "立春": "春季开始，万物复苏", "雨水": "降雨开始，雨量渐增", "惊蛰": "春雷始鸣，蛰虫惊醒",
    "春分": "昼夜平分，春季过半", "清明": "气清景明，踏青祭祖", "谷雨": "雨生百谷，春季最后一个节气",
    "立夏": "夏季开始，万物繁茂", "小满": "麦粒渐满，夏熟作物开始饱满", "芒种": "有芒作物成熟，忙种忙收",
    "夏至": "北半球白昼最长的一天", "小暑": "天气开始炎热", "大暑": "一年中最热的时期",
    "立秋": "秋季开始，暑去凉来", "处暑": "暑气结束，天气转凉", "白露": "露凝而白，天气转凉",
    "秋分": "昼夜平分，秋季过半", "寒露": "露水更凉，将要结霜", "霜降": "初霜出现，秋季最后一个节气",
    "立冬": "冬季开始，万物收藏", "小雪": "开始降雪，雪量不大", "大雪": "降雪增多，天气更冷",
    "冬至": "北半球白昼最短的一天", "小寒": "天气开始寒冷", "大寒": "一年中最冷的时期",
}

# ---------- 中国传统节日（来自 lunar_python 的 getFestivals） ----------
TRAD_FEST = {
    "除夕": ("除夕", "农历年的最后一天，辞旧迎新、阖家守岁"),
    "春节": ("春节（正月初一）", "农历新年，中国最重要的传统节日"),
    "元宵节": ("元宵节（正月十五）", "赏花灯、吃元宵，春节年俗的收尾"),
    "龙头节": ("龙抬头（二月初二）", "又称春耕节、农事节，剃龙头、吃龙食"),
    "寒食节": ("寒食节", "清明前一日，禁烟火、吃冷食，纪念介子推"),
    "上巳节": ("上巳节（三月初三）", "踏青游春、祓禊祈福的传统节日"),
    "端午节": ("端午节（五月初五）", "吃粽子、赛龙舟，纪念屈原"),
    "七夕节": ("七夕节（七月初七）", "中国情人节，牛郎织女鹊桥相会"),
    "中元节": ("中元节（七月十五）", "祭祖、放河灯，又称七月半"),
    "中秋节": ("中秋节（八月十五）", "赏月、吃月饼，团圆的节日"),
    "重阳节": ("重阳节（九月初九）", "登高赏菊、敬老爱老，又称老人节"),
    "寒衣节": ("寒衣节（十月初一）", "祭祖送寒衣，又称十月朝"),
    "下元节": ("下元节（十月十五）", "祭水官、解厄祈福"),
    "腊八节": ("腊八节（腊月初八）", "喝腊八粥，拉开过年的序幕"),
    "祭灶日": ("小年（腊月廿四）", "祭灶王、扫尘，南方小年多在腊月廿四（北方腊月廿三）"),
}
# 法定假期已有同名标题的传统节日，不再重复添加
SKIP_TRAD_DUP = {"春节", "端午节", "中秋节"}

# ---------- 中国公历节日 / 纪念日 ----------
CN_OBSERVANCES = [
    ("03-08", "妇女节", "国际劳动妇女节（妇女放假半天）"),
    ("03-12", "植树节", "中国植树节"),
    ("03-15", "消费者权益日", "国际消费者权益日（3·15）"),
    ("05-04", "青年节", "五四青年节（14–28 周岁青年放假半天）"),
    ("06-01", "儿童节", "六一国际儿童节（不满 14 周岁儿童放假 1 天）"),
    ("07-01", "建党节", "中国共产党成立纪念日"),
    ("08-01", "建军节", "中国人民解放军建军纪念日（现役军人放假半天）"),
    ("09-10", "教师节", "中国教师节"),
    ("09-30", "烈士纪念日", "中国烈士纪念日"),
    ("12-04", "国家宪法日", "12·4 国家宪法日"),
    ("12-13", "国家公祭日", "南京大屠杀死难者国家公祭日"),
]

# ---------- 国外知名节日 ----------
FIXED_FOREIGN = [
    ("02-14", "情人节", "Valentine's Day，西方传统情人节"),
    ("04-01", "愚人节", "April Fools' Day"),
    ("10-31", "万圣节", "Halloween，万圣节前夜"),
    ("12-24", "平安夜", "Christmas Eve"),
    ("12-25", "圣诞节", "Christmas Day，基督教与西方最重要的节日"),
]


def ensure_cn_data():
    for y in YEARS:
        fn = f"{y}.json"
        if not os.path.exists(fn):
            url = f"https://raw.githubusercontent.com/NateScarlet/holiday-cn/master/{y}.json"
            urllib.request.urlretrieve(url, fn)


def ics_escape(s):
    return (s.replace("\\", "\\\\").replace(";", "\\;")
             .replace(",", "\\,").replace("\n", "\\n"))


def fold(line):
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


STAMP = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def vevent(uid_str, d0, d1, summary, description, categories):
    lines = [
        "BEGIN:VEVENT",
        f"UID:{uid_str}",
        f"DTSTAMP:{STAMP}",
        f"DTSTART;VALUE=DATE:{d0.strftime('%Y%m%d')}",
        f"DTEND;VALUE=DATE:{d1.strftime('%Y%m%d')}",
        f"SUMMARY:{ics_escape(summary)}",
        f"DESCRIPTION:{ics_escape(description)}",
        f"CATEGORIES:{ics_escape(categories)}",
        "TRANSP:TRANSPARENT",
        "END:VEVENT",
    ]
    return lines


def nth_weekday(year, month, weekday, n):
    """某月第 n 个星期几（weekday: Mon=0 … Sun=6）"""
    d = datetime.date(year, month, 1)
    offset = (weekday - d.weekday()) % 7
    return d + datetime.timedelta(days=offset + 7 * (n - 1))


def easter(year):
    a = year % 19; b = year // 100; c = year % 100
    d = b // 4; e = b % 4; f = (b + 8) // 25; g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i = c // 4; k = c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month = (h + l - 7 * m + 114) // 31
    day = ((h + l - 7 * m + 114) % 31) + 1
    return datetime.date(year, month, day)


def add_event(events, seen, kind, key, d0, days, summary, desc, cat):
    if key in seen:
        return
    seen.add(key)
    d1 = d0 + datetime.timedelta(days=days)
    events.append((d0, days, vevent(uid(kind, key), d0, d1, summary, desc, cat)))


def build_cn_statutory(events, seen):
    for y in YEARS:
        days = json.load(open(f"{y}.json", encoding="utf-8"))["days"]
        i = 0
        while i < len(days):
            cur = days[i]
            d0 = datetime.date.fromisoformat(cur["date"])
            if not cur["isOffDay"]:
                add_event(events, seen, "cn-work", f"cn-work-{cur['date']}-{cur['name']}",
                          d0, 1, f"【调休上班】{cur['name']}",
                          f"中国法定节假日调休安排：{cur['name']}调休补班，记得上班。\n来源：国务院办公厅 {y} 年部分节假日安排",
                          "中国·法定节假日")
                i += 1
                continue
            j = i
            while (j + 1 < len(days) and days[j + 1]["isOffDay"]
                   and days[j + 1]["name"] == cur["name"]
                   and datetime.date.fromisoformat(days[j + 1]["date"])
                   == datetime.date.fromisoformat(days[j]["date"]) + datetime.timedelta(days=1)):
                j += 1
            start = datetime.date.fromisoformat(days[i]["date"])
            end = datetime.date.fromisoformat(days[j]["date"]) + datetime.timedelta(days=1)
            n = (end - start).days
            summary = f"{cur['name']}假期 · {n}天" if n > 1 else f"{cur['name']}假期"
            desc = (f"中国法定节假日：{cur['name']}放假 {n} 天"
                    f"（{start.month}/{start.day}–{(end - datetime.timedelta(days=1)).month}/{(end - datetime.timedelta(days=1)).day}）"
                    f"\n来源：国务院办公厅 {y} 年部分节假日安排")
            add_event(events, seen, "cn-off", f"cn-off-{start.isoformat()}-{cur['name']}",
                      start, n, summary, desc, "中国·法定节假日")
            i = j + 1


def build_lunar(events, seen):
    """节气 + 传统节日（依赖 lunar_python）"""
    from lunar_python import Solar
    d = START
    while d <= END:
        # 2026-01-01 之前的节气/农历不受影响；逐日扫描
        solar = Solar.fromYmd(d.year, d.month, d.day)
        lunar = solar.getLunar()
        # ---- 节气 ----
        jq_name = lunar.getJieQi()
        if jq_name:
            # 取精确交节时间：前一天往后顺推的下一个节气就是它
            prev = d - datetime.timedelta(days=1)
            nxt = Solar.fromYmd(prev.year, prev.month, prev.day).getLunar().getNextJieQi()
            ts = nxt.getSolar()
            if nxt.getName() == jq_name and (ts.getYear(), ts.getMonth(), ts.getDay()) == (d.year, d.month, d.day):
                tstr = f"{ts.getHour():02d}:{ts.getMinute():02d}"
            else:
                tstr = "—"
            idx = JIEQI_ORDER.index(jq_name) + 1 if jq_name in JIEQI_ORDER else 0
            desc = (f"二十四节气 · {jq_name}（第 {idx} 个节气）\n{JIEQI_DESC.get(jq_name, '')}"
                    f"\n交节时间：{d.year}-{d.month:02d}-{d.day:02d} {tstr}（北京时间）")
            add_event(events, seen, "jq", f"jq-{d.isoformat()}-{jq_name}",
                      d, 1, f"节气 · {jq_name}", desc, "中国·二十四节气")
        # ---- 传统节日 ----
        for f in list(lunar.getFestivals()) + list(lunar.getOtherFestivals()):
            if f in TRAD_FEST and f not in SKIP_TRAD_DUP:
                cn, desc = TRAD_FEST[f]
                lunar_s = f"{lunar.getYearInChinese()}年{lunar.getMonthInChinese()}月{lunar.getDayInChinese()}"
                add_event(events, seen, "trad", f"trad-{d.isoformat()}-{f}",
                          d, 1, cn, f"中国传统节日：{cn}\n农历：{lunar_s}\n{desc}", "中国·传统节日")
        d += datetime.timedelta(days=1)


def build_cn_observances(events, seen):
    for y in YEARS:
        for md, name, desc in CN_OBSERVANCES:
            m, dd = map(int, md.split("-"))
            d0 = datetime.date(int(y), m, dd)
            add_event(events, seen, "cn-day", f"cn-day-{d0.isoformat()}-{name}",
                      d0, 1, name, f"{desc}\n（{y}年{m}月{dd}日）", "中国·节日/纪念日")


def build_foreign(events, seen):
    for y in YEARS:
        for md, name, desc in FIXED_FOREIGN:
            m, dd = map(int, md.split("-"))
            d0 = datetime.date(int(y), m, dd)
            add_event(events, seen, "intl", f"intl-{d0.isoformat()}-{name}",
                      d0, 1, name, f"国外知名节日：{name}\n{desc}", "国外·知名节日")
        # 复活节（春分后第一个满月后的第一个星期日，匿名格里高利算法）
        e = easter(int(y))
        add_event(events, seen, "intl", f"intl-{e.isoformat()}-easter", e, 1, "复活节",
                  "国外知名节日：复活节（Easter Sunday）\n西方基督教最重要的节日之一，日期为春分后第一个星期日（按教会历法计算）",
                  "国外·知名节日")
        # 母亲节：5 月第二个星期日
        md = nth_weekday(int(y), 5, 6, 2)  # Sunday=6
        add_event(events, seen, "intl", f"intl-{md.isoformat()}-mother", md, 1, "母亲节",
                  "国外知名节日：母亲节（Mother's Day）\n5 月的第二个星期日（美国等多数国家）", "国外·知名节日")
        # 父亲节：6 月第三个星期日
        fd = nth_weekday(int(y), 6, 6, 3)
        add_event(events, seen, "intl", f"intl-{fd.isoformat()}-father", fd, 1, "父亲节",
                  "国外知名节日：父亲节（Father's Day）\n6 月的第三个星期日（美国等多数国家）", "国外·知名节日")
        # 感恩节：11 月第四个星期四（美国）
        tg = nth_weekday(int(y), 11, 3, 4)  # Thursday=3
        add_event(events, seen, "intl", f"intl-{tg.isoformat()}-thanksgiving", tg, 1, "感恩节（美国）",
                  "国外知名节日：感恩节（Thanksgiving）\n美国：11 月第四个星期四（加拿大为 10 月第二个星期一）",
                  "国外·知名节日")
        # 黑色星期五：感恩节次日
        bf = tg + datetime.timedelta(days=1)
        add_event(events, seen, "intl", f"intl-{bf.isoformat()}-blackfriday", bf, 1, "黑色星期五",
                  "国外知名节日：黑色星期五（Black Friday）\n感恩节次日，欧美年末购物季开始", "国外·知名节日")


def main():
    ensure_cn_data()
    events, seen = [], set()
    build_cn_statutory(events, seen)
    build_lunar(events, seen)
    build_cn_observances(events, seen)
    build_foreign(events, seen)
    events.sort(key=lambda e: (e[0], e[2][4]))

    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Minis//Holiday Calendar CN+Intl//ZH",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "X-WR-CALNAME:国内外节假日",
        "X-WR-CALDESC:中国法定节假日（含调休）、二十四节气、传统节日 ＋ 国外知名节日",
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

    def count(cat):
        return sum(1 for e in events if any(l == f"CATEGORIES:{cat}" for l in e[2]))
    print(f"已生成 holidays.ics：{len(events)} 个事件，{len(content.encode('utf-8'))} 字节")
    for c in ["中国·法定节假日", "中国·二十四节气", "中国·传统节日", "中国·节日/纪念日", "国外·知名节日"]:
        print(f"  {c}: {count(c)}")


if __name__ == "__main__":
    main()
