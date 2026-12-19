# 国内外节假日 · iOS 日历订阅

一个 ICS 订阅日历，包含：

- **中国法定节假日**（2026–2027，含放假区间与调休上班提醒）
- **国际公共假期**：美国、英国、日本、德国、法国、韩国、加拿大、澳大利亚、新加坡 9 国（同一天多国共有的节日会合并显示，如 `圣诞节（美/英/德/法/韩/加/澳/新）`）
- **国际知名节日**：情人节、愚人节、万圣节、平安夜

## 订阅链接

```
webcal://98cy.github.io/holidays/holidays.ics
```

在 iPhone 上：用 Safari 打开上面的 `webcal://` 链接 → 点「订阅」即可。
或：设置 → 日历 → 账户 → 添加账户 → 其他 → 添加已订阅的日历，粘贴 `https://98cy.github.io/holidays/holidays.ics`。

## 数据来源

- 中国：国务院办公厅节假日安排，经 [NateScarlet/holiday-cn](https://github.com/NateScarlet/holiday-cn) 整理
- 国外：[Nager.Date](https://date.nager.at/) 公共假期 API

## 更新

每年国务院公布下一年安排后，更新数据并重新生成：

```bash
python3 gen_holiday_ics.py
```

然后把新的 `holidays.ics` 提交到本仓库即可（iOS 会按 `REFRESH-INTERVAL` 自动重新拉取）。
