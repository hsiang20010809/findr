"""
排程器 — 每個交易日收盤後自動播報台股行情
"""

import logging
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger

from config import SCHEDULE_HOUR, SCHEDULE_MINUTE
from screener import fetch_daily_report
from notifier import send_line_message
from db import save_results

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)

scheduler = BlockingScheduler(timezone="Asia/Taipei")


@scheduler.scheduled_job(
    CronTrigger(day_of_week="mon-fri", hour=SCHEDULE_HOUR, minute=SCHEDULE_MINUTE)
)
def daily_job():
    logging.info("開始擷取今日台股行情...")
    try:
        stocks = fetch_daily_report()
        if stocks:
            save_results(stocks)
            send_line_message(stocks)
        else:
            logging.info("今日無法取得任何個股資訊")
    except Exception as e:
        logging.error(f"執行失敗：{e}")


def run_once():
    """手動執行一次（測試用）。"""
    logging.info("手動擷取台股行情...")
    stocks = fetch_daily_report()
    if stocks:
        save_results(stocks)
        send_line_message(stocks)
        for s in stocks:
            change = s["change_pct"]
            arrow = "\u25b2" if change >= 0 else "\u25bc"
            logging.info(
                f"  {s['code']} {s['name']} | ${s['close']} {arrow}{abs(change)}% "
                f"| Vol {s['volume']:,} | RSI {s['rsi']}"
            )
    else:
        logging.info("無法取得任何個股資訊")
    return stocks


if __name__ == "__main__":
    import sys

    if "--once" in sys.argv:
        run_once()
    else:
        logging.info(
            f"排程啟動，等待每個交易日 {SCHEDULE_HOUR}:{SCHEDULE_MINUTE:02d} 執行"
        )
        scheduler.start()
