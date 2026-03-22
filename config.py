import os
from dotenv import load_dotenv

load_dotenv()

LINE_CHANNEL_ACCESS_TOKEN = os.getenv("LINE_CHANNEL_ACCESS_TOKEN", "")
# 支援多群組：用逗號分隔，例如 "Cxxxx,Cyyyy,Czzzz"
LINE_GROUP_IDS = [
    gid.strip()
    for gid in os.getenv("LINE_GROUP_IDS", os.getenv("LINE_GROUP_ID", "")).split(",")
    if gid.strip()
]

# 硬寫觀察清單（股票代號，不含 .TW 後綴）
WATCHLIST = [
    "2330",  # 台積電
    "2454",  # 聯發科
    "2317",  # 鴻海
    "2382",  # 廣達
    "2881",  # 富邦金
    "2891",  # 中信金
    "2303",  # 聯電
    "3711",  # 日月光投控
    "2412",  # 中華電
    "2308",  # 台達電
]

# 技術指標參數
RSI_PERIOD = 14
RSI_LOW = 30
RSI_HIGH = 60
MA_SHORT = 20

# 排程設定（Asia/Taipei）
SCHEDULE_HOUR = 14
SCHEDULE_MINUTE = 5

# 資料庫
DB_PATH = os.getenv("DB_PATH", "findr.db")
