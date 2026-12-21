#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成「国内外节假日」iOS 订阅日历 (holidays.ics)

内容（2026–2027）：
  - 生日（每年阳历 10 月 18 日 + 农历八月廿八）
  - 中国二十四节气（标题直接是节气名，详情含交节时间与简介）
  - 中国法定节假日 & 调休上班（holiday-cn / 国务院办公厅）
  - 中国传统节日（除夕、小年、腊八、元宵、龙抬头、寒食、上巳、七夕、中元、重阳、寒衣、下元）
  - 中国节日 / 纪念日（妇女节、植树节、3·15、青年节、儿童节、建党节、建军节、教师节、烈士纪念日、国家宪法日、国家公祭日）
  - 国外知名节日（情人节、愚人节、复活节、母亲节、父亲节、万圣节、感恩节、黑色星期五、平安夜、圣诞节）

同一天多个条目会合并成一条，顺序：
  生日 → 二十四节气 → 中国法定节假日 → 中国传统节日 → 中国节日/纪念日 → 国外知名节日

依赖：pip install lunar_python
用法：python3 gen_holiday_ics.py
"""
import json, os, hashlib, datetime, urllib.request

YEARS = ["2026", "2027"]
START = datetime.date(int(YEARS[0]), 1, 1)
END = datetime.date(int(YEARS[-1]), 12, 31)

CAT_ORDER = ["生日", "中国·二十四节气", "中国·法定节假日", "中国·传统节日",
             "中国·节日/纪念日", "国外·知名节日"]

# ---------- 生日 ----------
BIRTHDAYS = [
    ("solar", 10, 18, "生日", "阳历生日：每年 10 月 18 日"),
    ("lunar", 8, 28, "生日（农历八月廿八）", "农历生日：每年农历八月廿八"),
]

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

# ---------- 中国传统节日 ----------
TRAD_FEST = {
    "人日": ("人日（正月初七）", "传说女娲第七日造人，是“人的生日”，吃七宝羹、登高赋诗"),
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
# 法定假期已有同名的传统节日，不再重复添加
SKIP_TRAD_DUP = {"春节", "端午节", "中秋节"}

# ---------- 中国节日 / 纪念日 ----------
CN_OBSERVANCES = [
    ("01-10", "中国人民警察节", "中国人民警察节（1·10）"),
    ("03-05", "学雷锋纪念日", "学雷锋纪念日（3·5）"),
    ("03-08", "妇女节", "国际劳动妇女节（妇女放假半天）"),
    ("03-12", "植树节", "中国植树节"),
    ("03-15", "消费者权益日", "国际消费者权益日（3·15）"),
    ("04-15", "全民国家安全教育日", "全民国家安全教育日（4·15）"),
    ("04-24", "中国航天日", "中国航天日（4·24）"),
    ("05-04", "青年节", "五四青年节（14–28 周岁青年放假半天）"),
    ("05-12", "护士节", "国际护士节（5·12）"),
    ("05-12", "全国防灾减灾日", "全国防灾减灾日（5·12）"),
    ("06-01", "儿童节", "六一国际儿童节（不满 14 周岁儿童放假 1 天）"),
    ("06-06", "全国爱眼日", "全国爱眼日（6·6）"),
    ("06-25", "全国土地日", "全国土地日（6·25）"),
    ("07-01", "建党节", "中国共产党成立纪念日"),
    ("07-01", "香港回归纪念日", "香港回归祖国纪念日（1997-07-01）"),
    ("07-11", "中国航海日", "中国航海日（7·11）"),
    ("08-01", "建军节", "中国人民解放军建军纪念日（现役军人放假半天）"),
    ("08-15", "全国生态日", "全国生态日（8·15）"),
    ("08-19", "中国医师节", "中国医师节（8·19）"),
    ("09-03", "抗战胜利纪念日", "中国人民抗日战争胜利纪念日（9·3）"),
    ("09-10", "教师节", "中国教师节"),
    ("09-18", "九一八事变纪念日", "九一八事变纪念日（9·18，勿忘国耻）"),
    ("09-20", "全国爱牙日", "全国爱牙日（9·20）"),
    ("09-30", "烈士纪念日", "中国烈士纪念日"),
    ("10-25", "抗美援朝纪念日", "中国人民志愿军抗美援朝出国作战纪念日（10·25）"),
    ("11-08", "中国记者节", "中国记者节（11·8）"),
    ("11-09", "全国消防日", "全国消防日（11·9）"),
    ("12-02", "全国交通安全日", "全国交通安全日（12·2）"),
    ("12-04", "国家宪法日", "12·4 国家宪法日"),
    ("12-13", "国家公祭日", "南京大屠杀死难者国家公祭日"),
    ("12-20", "澳门回归纪念日", "澳门回归祖国纪念日（1999-12-20）"),
]

# ---------- 国外知名节日 ----------
FIXED_FOREIGN = [
    ("02-14", "情人节", "Valentine's Day，西方传统情人节"),
    ("04-01", "愚人节", "April Fools' Day"),
    ("10-31", "万圣节", "Halloween，万圣节前夜"),
    ("12-24", "平安夜", "Christmas Eve"),
    ("12-25", "圣诞节", "Christmas Day，西方最重要的节日之一"),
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


# 每个条目收集为 dict：{date, summary, desc, cat}
ITEMS = []
SEEN = set()


def add_item(key, d0, summary, desc, cat):
    if key in SEEN:
        return
    SEEN.add(key)
    ITEMS.append({"date": d0, "summary": summary, "desc": desc, "cat": cat})


# ---------- 各分类构建 ----------

def build_birthdays():
    from lunar_python import Lunar
    for kind, m, d, name, desc in BIRTHDAYS:
        if kind == "solar":
            for y in YEARS:
                d0 = datetime.date(int(y), m, d)
                add_item(f"bday-{d0.isoformat()}-{kind}", d0, name,
                         f"{desc}\n公历：{d0.year} 年 {d0.month} 月 {d0.day} 日", "生日")
        else:
            for ly in range(int(YEARS[0]) - 1, int(YEARS[-1]) + 2):
                try:
                    s = Lunar.fromYmd(ly, m, d).getSolar()
                    d0 = datetime.date(s.getYear(), s.getMonth(), s.getDay())
                except Exception:
                    continue
                if START <= d0 <= END:
                    add_item(f"bday-{d0.isoformat()}-{kind}", d0, name,
                             f"{desc}\n农历：{ly} 年八月廿八 → 公历 {d0.year} 年 {d0.month} 月 {d0.day} 日",
                             "生日")


def build_cn_statutory():
    """法定节假日按天展开（便于同日合并），并保留假期第几天说明"""
    for y in YEARS:
        days = json.load(open(f"{y}.json", encoding="utf-8"))["days"]
        i = 0
        while i < len(days):
            cur = days[i]
            d0 = datetime.date.fromisoformat(cur["date"])
            if not cur["isOffDay"]:
                add_item(f"cn-work-{cur['date']}-{cur['name']}", d0,
                         f"【调休上班】{cur['name']}",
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
            end = datetime.date.fromisoformat(days[j]["date"])
            n = (end - start).days + 1
            for k in range(n):
                dk = start + datetime.timedelta(days=k)
                desc = (f"中国法定节假日：{cur['name']}放假 {n} 天"
                        f"（{start.month}/{start.day}–{end.month}/{end.day}）")
                if n > 1:
                    desc += f"，今天第 {k + 1} 天"
                desc += f"\n来源：国务院办公厅 {y} 年部分节假日安排"
                add_item(f"cn-off-{dk.isoformat()}-{cur['name']}", dk,
                         f"{cur['name']}假期", desc, "中国·法定节假日")
            i = j + 1


def build_lunar():
    """节气 + 传统节日（依赖 lunar_python）"""
    from lunar_python import Solar
    d = START
    while d <= END:
        lunar = Solar.fromYmd(d.year, d.month, d.day).getLunar()
        # 节气
        jq_name = lunar.getJieQi()
        if jq_name:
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
            add_item(f"jq-{d.isoformat()}-{jq_name}", d, jq_name, desc, "中国·二十四节气")
        # 传统节日
        for f in list(lunar.getFestivals()) + list(lunar.getOtherFestivals()):
            if f in TRAD_FEST and f not in SKIP_TRAD_DUP:
                cn, desc = TRAD_FEST[f]
                lunar_s = f"{lunar.getYearInChinese()}年{lunar.getMonthInChinese()}月{lunar.getDayInChinese()}"
                add_item(f"trad-{d.isoformat()}-{f}", d, cn,
                         f"中国传统节日：{cn}\n农历：{lunar_s}\n{desc}", "中国·传统节日")
        d += datetime.timedelta(days=1)


def build_cn_observances():
    for y in YEARS:
        for md, name, desc in CN_OBSERVANCES:
            m, dd = map(int, md.split("-"))
            d0 = datetime.date(int(y), m, dd)
            add_item(f"cn-day-{d0.isoformat()}-{name}", d0, name,
                     f"{desc}\n（{y} 年 {m} 月 {dd} 日）", "中国·节日/纪念日")


def build_foreign():
    for y in YEARS:
        y = int(y)
        for md, name, desc in FIXED_FOREIGN:
            m, dd = map(int, md.split("-"))
            d0 = datetime.date(y, m, dd)
            add_item(f"intl-{d0.isoformat()}-{name}", d0, name,
                     f"国外知名节日：{name}\n{desc}", "国外·知名节日")
        e = easter(y)
        add_item(f"intl-{e.isoformat()}-easter", e, "复活节",
                 "国外知名节日：复活节（Easter Sunday）\n西方基督教重要节日，日期为春分后第一个满月后的星期日",
                 "国外·知名节日")
        md = nth_weekday(y, 5, 6, 2)
        add_item(f"intl-{md.isoformat()}-mother", md, "母亲节",
                 "国外知名节日：母亲节（Mother's Day）\n5 月的第二个星期日（美国等多数国家）", "国外·知名节日")
        fd = nth_weekday(y, 6, 6, 3)
        add_item(f"intl-{fd.isoformat()}-father", fd, "父亲节",
                 "国外知名节日：父亲节（Father's Day）\n6 月的第三个星期日（美国等多数国家）", "国外·知名节日")
        tg = nth_weekday(y, 11, 3, 4)
        add_item(f"intl-{tg.isoformat()}-thanksgiving", tg, "感恩节（美国）",
                 "国外知名节日：感恩节（Thanksgiving）\n美国：11 月第四个星期四（加拿大为 10 月第二个星期一）",
                 "国外·知名节日")
        bf = tg + datetime.timedelta(days=1)
        add_item(f"intl-{bf.isoformat()}-blackfriday", bf, "黑色星期五",
                 "国外知名节日：黑色星期五（Black Friday）\n感恩节次日，欧美年末购物季开始", "国外·知名节日")


# ---------- 合并 & 输出 ----------

def merge_by_day(items):
    groups = {}
    for it in items:
        groups.setdefault(it["date"], []).append(it)
    merged = []
    for d in sorted(groups):
        arr = groups[d]
        arr.sort(key=lambda x: CAT_ORDER.index(x["cat"]))
        parts = []
        for x in arr:
            s = x["summary"]
            if s not in parts:
                parts.append(s)
        summary = " · ".join(parts)
        if len(arr) == 1:
            desc = arr[0]["desc"]
        else:
            desc = "\n\n".join(f"▍{x['summary']}\n{x['desc']}" for x in arr)
        cats = []
        for x in arr:
            if x["cat"] not in cats:
                cats.append(x["cat"])
        merged.append({"date": d, "summary": summary, "desc": desc, "cats": cats, "n": len(arr)})
    return merged


def vevent(m):
    d0 = m["date"]
    d1 = d0 + datetime.timedelta(days=1)
    uid = f"day-{d0.strftime('%Y%m%d')}@minis-holidays"
    lines = [
        "BEGIN:VEVENT",
        f"UID:{uid}",
        f"DTSTAMP:{STAMP}",
        f"DTSTART;VALUE=DATE:{d0.strftime('%Y%m%d')}",
        f"DTEND;VALUE=DATE:{d1.strftime('%Y%m%d')}",
        f"SUMMARY:{ics_escape(m['summary'])}",
        f"DESCRIPTION:{ics_escape(m['desc'])}",
        f"CATEGORIES:{ics_escape(','.join(m['cats']))}",
        "TRANSP:TRANSPARENT",
        "END:VEVENT",
    ]
    return lines


STAMP = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def main():
    global STAMP
    STAMP = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    ensure_cn_data()
    build_birthdays()
    build_cn_statutory()
    build_lunar()
    build_cn_observances()
    build_foreign()
    merged = merge_by_day(ITEMS)

    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Minis//Holiday Calendar CN+Intl//ZH",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "X-WR-CALNAME:国内外节假日",
        "X-WR-CALDESC:生日、二十四节气、中国法定节假日、中国传统节日、中国节日纪念日、国外知名节日（同一天合并显示）",
        "X-WR-TIMEZONE:Asia/Shanghai",
        "REFRESH-INTERVAL;VALUE=DURATION:PT12H",
        "X-PUBLISHED-TTL:PT12H",
    ]
    for m in merged:
        lines.extend(vevent(m))
    lines.append("END:VCALENDAR")
    content = "\r\n".join(fold(l) for l in lines) + "\r\n"
    with open("holidays.ics", "w", encoding="utf-8", newline="") as f:
        f.write(content)

    print(f"已生成 holidays.ics：{len(merged)} 天，{len(ITEMS)} 个条目，{len(content.encode('utf-8'))} 字节")
    multi = [m for m in merged if m["n"] > 1]
    print(f"其中合并了多条目日期：{len(multi)} 天")
    print("---- 合并示例（含生日） ----")
    for m in merged:
        if "生日" in m["summary"]:
            print(m["date"], "|", m["summary"])
    print("---- 前 25 个多条目合并 ----")
    for m in multi[:25]:
        print(m["date"], "|", m["summary"])


if __name__ == "__main__":
    main()
