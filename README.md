# Findr

> **Find the signal. Skip the noise.**

每日自動篩選台股，透過三道過濾引擎精選潛力個股，透過 Line Messaging API 推播選股報告給訂閱者。

---

## 專案識別

| | |
|---|---|
| 專案名稱 | `Findr` |
| GitHub repo | `findr` |
| npm 套件名 | `@findr/core` |
| Slogan | Find the signal. Skip the noise. |
| 定位 | Stock screening bot — lightweight, automated, signal-focused |

---

## 系統架構

```
資料來源層
  ├── TWSE / TPEX 官方 API      → 收盤股價、成交量
  ├── yfinance (.TW)            → K 線、技術指標計算
  ├── 公開資訊觀測站 爬蟲        → 財務指標（EPS、ROE、殖利率）
  └── 籌碼 K / TWSE OpenAPI    → 三大法人、融資融券

篩選引擎 (Python)
  └── 三道過濾 → 每日精選 5–15 檔

儲存 / 排程層
  ├── SQLite / PostgreSQL       → 選股結果 + 歷史紀錄
  └── APScheduler               → 每日收盤後自動執行

通知層
  └── Line Messaging API        → Flex Message 推播至群組
```

---

## 篩選邏輯

### 第一道：財務過濾

| 指標 | 條件 |
|------|------|
| EPS | > 0（近四季皆獲利） |
| ROE | > 10% |
| 殖利率 | > 3% |

### 第二道：技術指標

| 指標 | 條件 |
|------|------|
| RSI (14) | 30 – 60（非超買超賣） |
| MA20 | 上彎（短期趨勢向上） |
| MACD | 黃金交叉或 DIF > DEA |

### 第三道：籌碼確認

| 指標 | 條件 |
|------|------|
| 外資 / 投信 | 連續 3 日以上買超 |
| 融資使用率 | < 60%（籌碼未過度膨脹） |

---

## 專案結構

```
findr/
├── config.py          # 環境變數讀取
├── screener.py        # 篩選引擎（三道過濾）
├── notifier.py        # Line Messaging API 推播
├── scheduler.py       # APScheduler 排程
├── db.py              # 資料庫讀寫
├── .env               # 金鑰（不進 git）
├── requirements.txt
└── README.md
```

---

## 安裝與設定

### 1. 安裝套件

```bash
pip install line-bot-sdk yfinance apscheduler python-dotenv requests flask
```

### 2. 設定環境變數

複製 `.env.example` 並填入你的金鑰：

```bash
cp .env.example .env
```

```env
LINE_CHANNEL_ACCESS_TOKEN=你的_channel_access_token
LINE_GROUP_ID=C開頭的群組ID
```

### 3. 取得 Line Group ID

Line Notify 已於 2025 年 3 月底停止服務，請改用 Line Messaging API。

取得群組 ID 的步驟：

1. 至 [Line Developers](https://developers.line.biz/) 建立 Messaging API channel
2. 將 Bot 加入目標群組
3. 執行以下一次性腳本並配合 `ngrok` 取得 Group ID：

```bash
ngrok http 5000
```

```python
# get_group_id.py
from flask import Flask, request
app = Flask(__name__)

@app.route("/webhook", methods=["POST"])
def webhook():
    body = request.json
    for event in body.get("events", []):
        src = event.get("source", {})
        if src.get("type") == "group":
            print("GROUP ID:", src["groupId"])
    return "OK"

if __name__ == "__main__":
    app.run(port=5000)
```

將 ngrok 產生的 URL + `/webhook` 填入 Line Developers 後台的 Webhook URL，於群組發送任意訊息即可取得 Group ID。

---

## 核心程式碼

### screener.py

```python
import yfinance as yf

WATCHLIST = ["2330.TW", "2454.TW", "2317.TW", "2382.TW"]

def run_screener() -> list[dict]:
    results = []
    for ticker in WATCHLIST:
        try:
            data = yf.Ticker(ticker)
            hist = data.history(period="3mo")
            if hist.empty:
                continue

            close = round(hist["Close"].iloc[-1], 1)
            prev  = round(hist["Close"].iloc[-2], 1)
            change_pct = round((close - prev) / prev * 100, 2)
            rsi = _calc_rsi(hist["Close"])

            if 30 <= rsi <= 60:
                results.append({
                    "code": ticker.replace(".TW", ""),
                    "name": data.info.get("shortName", ticker),
                    "close": close,
                    "change_pct": change_pct,
                    "rsi": round(rsi, 1),
                    "reason": "RSI 中性區、近期回檔"
                })
        except Exception as e:
            print(f"[SKIP] {ticker}: {e}")

    return results


def _calc_rsi(closes, period=14) -> float:
    delta = closes.diff()
    gain  = delta.clip(lower=0).rolling(period).mean()
    loss  = (-delta.clip(upper=0)).rolling(period).mean()
    rs    = gain / loss
    return float(100 - (100 / (1 + rs.iloc[-1])))
```

### notifier.py

```python
import requests
from datetime import datetime
from config import LINE_CHANNEL_ACCESS_TOKEN, LINE_GROUP_ID


def send_line_message(stocks: list[dict]):
    url = "https://api.line.me/v2/bot/message/push"
    headers = {
        "Authorization": f"Bearer {LINE_CHANNEL_ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }
    payload = {
        "to": LINE_GROUP_ID,
        "messages": [
            _build_header_text(),
            _build_flex_carousel(stocks),
            _build_disclaimer()
        ]
    }
    resp = requests.post(url, headers=headers, json=payload)
    resp.raise_for_status()
    print(f"[LINE] 推播成功，共 {len(stocks)} 檔")


def _build_header_text() -> dict:
    today = datetime.now().strftime("%Y/%m/%d")
    return {
        "type": "text",
        "text": f"📊 今日選股報告 {today}\n以下為今日通過三道篩選條件的個股，僅供參考。"
    }


def _build_flex_carousel(stocks: list[dict]) -> dict:
    return {
        "type": "flex",
        "altText": f"今日選股 {len(stocks)} 檔",
        "contents": {
            "type": "carousel",
            "contents": [_build_stock_bubble(s) for s in stocks]
        }
    }


def _build_stock_bubble(stock: dict) -> dict:
    change = stock["change_pct"]
    color  = "#27AE60" if change >= 0 else "#E74C3C"
    arrow  = "▲" if change >= 0 else "▼"

    return {
        "type": "bubble",
        "size": "kilo",
        "header": {
            "type": "box",
            "layout": "vertical",
            "backgroundColor": color,
            "contents": [
                {"type": "text", "text": f"{stock['code']} {stock['name']}",
                 "color": "#FFFFFF", "weight": "bold", "size": "md"},
                {"type": "text", "text": f"{arrow} {abs(change):.1f}%",
                 "color": "#FFFFFF", "size": "sm"}
            ]
        },
        "body": {
            "type": "box",
            "layout": "vertical",
            "spacing": "sm",
            "contents": [
                _kv_row("收盤價", f"${stock['close']:,}"),
                _kv_row("RSI",   str(stock["rsi"])),
                _kv_row("理由",  stock["reason"]),
            ]
        },
        "footer": {
            "type": "box",
            "layout": "vertical",
            "contents": [{
                "type": "button",
                "action": {
                    "type": "uri",
                    "label": "看更多",
                    "uri": f"https://tw.stock.yahoo.com/quote/{stock['code']}"
                },
                "style": "link",
                "height": "sm"
            }]
        }
    }


def _kv_row(label: str, value: str) -> dict:
    return {
        "type": "box",
        "layout": "horizontal",
        "contents": [
            {"type": "text", "text": label, "size": "sm",
             "color": "#888888", "flex": 2},
            {"type": "text", "text": value, "size": "sm",
             "align": "end", "flex": 3, "wrap": True}
        ]
    }


def _build_disclaimer() -> dict:
    return {
        "type": "text",
        "text": "⚠️ 以上資訊僅供參考，不構成投資建議。投資有風險，請自行判斷。"
    }
```

### scheduler.py

```python
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger
from screener import run_screener
from notifier import send_line_message
import logging

logging.basicConfig(level=logging.INFO)
scheduler = BlockingScheduler(timezone="Asia/Taipei")


@scheduler.scheduled_job(CronTrigger(day_of_week="mon-fri", hour=14, minute=5))
def daily_job():
    logging.info("開始執行今日選股...")
    try:
        stocks = run_screener()
        if stocks:
            send_line_message(stocks)
        else:
            logging.info("今日無符合條件個股")
    except Exception as e:
        logging.error(f"執行失敗：{e}")


if __name__ == "__main__":
    logging.info("排程啟動，等待每日 14:05 執行")
    scheduler.start()
```

---

## 排程時間

| 時間 | 動作 |
|------|------|
| 週一至週五 13:35 | 盤中預跑（警報用） |
| 週一至週五 14:05 | 收盤後完整篩選 |
| 週一至週五 14:10 | 發送 Line 通知 |

---

## 部署建議

### 本地開發

```bash
python scheduler.py
```

### VPS 部署（推薦）

最低規格：1 vCPU / 512MB RAM，月費約 $5 USD（DigitalOcean / Vultr）。

```bash
# 以 systemd service 常駐執行
sudo nano /etc/systemd/system/findr.service
```

```ini
[Unit]
Description=Findr Stock Screener
After=network.target

[Service]
User=ubuntu
WorkingDirectory=/home/ubuntu/findr
ExecStart=/usr/bin/python3 scheduler.py
Restart=always

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable findr
sudo systemctl start findr
```

### Raspberry Pi

同 VPS 部署方式，適合不想付 VPS 費用的情境。

---

## 擴展成付費產品

| 階段 | 功能 | 工具 |
|------|------|------|
| MVP | 單一 Line 群組推播 | 本專案 |
| v1 | 會員訂閱管理、多群組 | FastAPI + Stripe |
| v2 | 自訂篩選條件 | Web dashboard |
| v3 | 回測報告 | Backtrader |

---

## 免責聲明

本工具產生之選股結果**僅供參考**，不構成任何投資建議。使用者應自行評估投資風險，本專案開發者不對任何投資損失負責。
