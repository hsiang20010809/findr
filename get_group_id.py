"""
一次性腳本 — 搭配 ngrok 取得 Line Group ID
使用方式：
  1. ngrok http 5000
  2. 將 ngrok 網址 + /webhook 填入 LINE Developers Webhook URL
  3. python get_group_id.py
  4. 在群組中發送任意訊息，即可在 terminal 看到 Group ID
"""

from flask import Flask, request

app = Flask(__name__)


@app.route("/webhook", methods=["POST"])
def webhook():
    body = request.json
    for event in body.get("events", []):
        src = event.get("source", {})
        if src.get("type") == "group":
            print(f"\n{'='*50}")
            print(f"  GROUP ID: {src['groupId']}")
            print(f"{'='*50}\n")
    return "OK"


if __name__ == "__main__":
    print("等待 webhook 事件... 請在群組中發送訊息")
    app.run(port=5000)
