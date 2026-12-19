# 国内外节假日 · iOS 日历订阅

一个 ICS 订阅日历，2026–2027 年，包含：

- **中国法定节假日**（放假区间 + 调休上班提醒，国务院办公厅安排）
- **中国二十四节气**（24 个/年，精确到分钟，含节气简介）
- **中国传统节日**（除夕、小年、腊八、元宵、龙抬头、寒食、上巳、七夕、中元、重阳、寒衣、下元）
- **中国公历节日 / 纪念日**（妇女节、植树节、3·15、青年节、儿童节、建党节、建军节、教师节、烈士纪念日、国家宪法日、国家公祭日）
- **国外知名节日**（情人节、愚人节、复活节、母亲节、父亲节、万圣节、感恩节、黑色星期五、平安夜、圣诞节）

## 订阅链接

```
webcal://98cy.github.io/holidays/holidays.ics
```

在 iPhone 上：用 Safari 打开上面的 `webcal://` 链接 → 点「订阅」即可。
或：设置 → 日历 → 账户 → 添加账户 → 其他 → 添加已订阅的日历，粘贴 `https://98cy.github.io/holidays/holidays.ics`。

订阅后使用中若没看到新内容，可在「日历」App 里下拉刷新，或在 设置 → 日历 → 账户 → 已订阅的日历 → 获取新数据 中刷新。

## 数据来源

- 中国法定节假日：[NateScarlet/holiday-cn](https://github.com/NateScarlet/holiday-cn)（整理自国务院办公厅公告）
- 农历 / 二十四节气：[lunar_python](https://github.com/6tail/lunar-python)
- 国外节日：固定日期 + 教会历法 / 第 N 个星期几计算

## 更新

每年国务院公布下一年安排后，把 `YEARS` 加上新年份，然后：

```bash
pip install lunar_python
python3 gen_holiday_ics.py
```

把新生成的 `holidays.ics` 提交到本仓库即可（iOS 按 `REFRESH-INTERVAL` 自动重新拉取）。
