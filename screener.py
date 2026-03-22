"""
台股資訊擷取 — 取得觀察清單中所有個股的每日行情
"""

import yfinance as yf
import pandas as pd
from config import WATCHLIST, RSI_PERIOD, MA_SHORT


def fetch_daily_report() -> list[dict]:
    """取得觀察清單所有個股的當日行情資訊。"""
    results = []
    for code in WATCHLIST:
        ticker = f"{code}.TW"
        try:
            stock = _fetch_stock_info(code, ticker)
            if stock:
                results.append(stock)
        except Exception as e:
            print(f"[SKIP] {ticker}: {e}")
    print(f"[Report] 完成擷取 {len(results)}/{len(WATCHLIST)} 檔")
    return results


def _fetch_stock_info(code: str, ticker: str) -> dict | None:
    """擷取單一個股行情。"""
    data = yf.Ticker(ticker)
    hist = data.history(period="3mo")
    if len(hist) < MA_SHORT + 1:
        return None

    close = hist["Close"]
    latest_close = round(float(close.iloc[-1]), 2)
    prev_close = round(float(close.iloc[-2]), 2)
    change_pct = round((latest_close - prev_close) / prev_close * 100, 2)

    volume = int(hist["Volume"].iloc[-1])
    high = round(float(hist["High"].iloc[-1]), 2)
    low = round(float(hist["Low"].iloc[-1]), 2)

    rsi = _calc_rsi(close, RSI_PERIOD)
    ma20 = round(float(close.rolling(MA_SHORT).mean().iloc[-1]), 2)
    dif, dea, _ = _calc_macd(close)

    name = data.info.get("shortName", ticker)

    return {
        "code": code,
        "name": name,
        "close": latest_close,
        "high": high,
        "low": low,
        "change_pct": change_pct,
        "volume": volume,
        "rsi": round(rsi, 1),
        "ma20": ma20,
        "dif": round(float(dif.iloc[-1]), 2),
        "dea": round(float(dea.iloc[-1]), 2),
    }


# ── 技術指標計算 ──────────────────────────────────────────


def _calc_rsi(closes: pd.Series, period: int = 14) -> float:
    delta = closes.diff()
    gain = delta.clip(lower=0).rolling(period).mean()
    loss = (-delta.clip(upper=0)).rolling(period).mean()
    rs = gain / loss
    return float(100 - (100 / (1 + rs.iloc[-1])))


def _calc_macd(
    closes: pd.Series,
    fast: int = 12,
    slow: int = 26,
    signal: int = 9,
) -> tuple[pd.Series, pd.Series, pd.Series]:
    ema_fast = closes.ewm(span=fast, adjust=False).mean()
    ema_slow = closes.ewm(span=slow, adjust=False).mean()
    dif = ema_fast - ema_slow
    dea = dif.ewm(span=signal, adjust=False).mean()
    macd_hist = (dif - dea) * 2
    return dif, dea, macd_hist
