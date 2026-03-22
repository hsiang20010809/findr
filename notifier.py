"""
Line Messaging API 推播模組
"""

import requests
from datetime import datetime
from config import LINE_CHANNEL_ACCESS_TOKEN, LINE_GROUP_IDS


def send_line_message(stocks: list[dict]):
    """推播每日行情至所有 Line 群組。"""
    if not LINE_CHANNEL_ACCESS_TOKEN or not LINE_GROUP_IDS:
        print("[LINE] 缺少 LINE_CHANNEL_ACCESS_TOKEN 或 LINE_GROUP_IDS，跳過推播")
        return

    url = "https://api.line.me/v2/bot/message/push"
    headers = {
        "Authorization": f"Bearer {LINE_CHANNEL_ACCESS_TOKEN}",
        "Content-Type": "application/json",
    }
    messages = [
        _build_header_text(),
        _build_flex_carousel(stocks),
        _build_disclaimer(),
    ]

    for group_id in LINE_GROUP_IDS:
        try:
            payload = {"to": group_id, "messages": messages}
            resp = requests.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            print(f"[LINE] 推播成功 → {group_id}，共 {len(stocks)} 檔")
        except Exception as e:
            print(f"[LINE] 推播失敗 → {group_id}: {e}")


# ── 訊息建構 ─────────────────────────────────────────────


def _build_header_text() -> dict:
    today = datetime.now().strftime("%Y/%m/%d")
    return {
        "type": "text",
        "text": f"\U0001f4ca Findr 每日台股報告 {today}\n以下為觀察清單個股今日行情摘要。",
    }


def _build_flex_carousel(stocks: list[dict]) -> dict:
    return {
        "type": "flex",
        "altText": f"每日台股報告 {len(stocks)} 檔",
        "contents": {
            "type": "carousel",
            "contents": [_build_stock_bubble(s) for s in stocks],
        },
    }


def _build_stock_bubble(stock: dict) -> dict:
    change = stock["change_pct"]
    color = "#27AE60" if change >= 0 else "#E74C3C"
    arrow = "\u25b2" if change >= 0 else "\u25bc"

    return {
        "type": "bubble",
        "size": "kilo",
        "header": {
            "type": "box",
            "layout": "vertical",
            "backgroundColor": color,
            "contents": [
                {
                    "type": "text",
                    "text": f"{stock['code']} {stock['name']}",
                    "color": "#FFFFFF",
                    "weight": "bold",
                    "size": "md",
                },
                {
                    "type": "text",
                    "text": f"{arrow} {abs(change):.1f}%",
                    "color": "#FFFFFF",
                    "size": "sm",
                },
            ],
        },
        "body": {
            "type": "box",
            "layout": "vertical",
            "spacing": "sm",
            "contents": [
                _kv_row("\u6536\u76e4", f"${stock['close']:,}"),
                _kv_row("\u6700\u9ad8", f"${stock['high']:,}"),
                _kv_row("\u6700\u4f4e", f"${stock['low']:,}"),
                _kv_row("\u6210\u4ea4\u91cf", _format_volume(stock["volume"])),
                _section_divider(),
                _kv_row("RSI", str(stock["rsi"])),
                _kv_row("MA20", f"${stock['ma20']:,}"),
                _kv_row("MACD", f"{stock['dif']:.2f} / {stock['dea']:.2f}"),
            ],
        },
        "footer": {
            "type": "box",
            "layout": "vertical",
            "contents": [
                {
                    "type": "button",
                    "action": {
                        "type": "uri",
                        "label": "\u770b\u66f4\u591a",
                        "uri": f"https://tw.stock.yahoo.com/quote/{stock['code']}",
                    },
                    "style": "link",
                    "height": "sm",
                }
            ],
        },
    }


def _kv_row(label: str, value: str) -> dict:
    return {
        "type": "box",
        "layout": "horizontal",
        "contents": [
            {"type": "text", "text": label, "size": "sm", "color": "#888888", "flex": 2},
            {"type": "text", "text": value, "size": "sm", "align": "end", "flex": 3, "wrap": True},
        ],
    }


def _section_divider() -> dict:
    return {"type": "separator", "margin": "md"}


def _format_volume(vol: int) -> str:
    if vol >= 100_000_000:
        return f"{vol / 100_000_000:.1f} 億"
    if vol >= 10_000:
        return f"{vol / 10_000:.0f} 萬"
    return f"{vol:,}"


def _build_disclaimer() -> dict:
    return {
        "type": "text",
        "text": "\u26a0\ufe0f 以上資訊僅供參考，不構成投資建議。投資有風險，請自行判斷。",
    }
