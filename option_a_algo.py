import json
import os
import ssl
import time as pytime
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, time
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="V9 Asymmetric Live Paper Trader (NSE + S&P 500)",
    layout="wide",
)

SSL_CTX = ssl.create_default_context()
SSL_CTX.check_hostname = False
SSL_CTX.verify_mode = ssl.CERT_NONE

IST = ZoneInfo("Asia/Kolkata")
EST = ZoneInfo("America/New_York")

# ==============================================================================
# 1. NSE UNIVERSE: 150 NIFTY-500 Sector Stocks + 27 High-Vol Unmapped (^CRSLDX)
# ==============================================================================
NIFTY500_SECTOR_UNIVERSE = {
    "^NSEBANK": [
        "HDFCBANK", "ICICIBANK", "KOTAKBANK", "AXISBANK", "INDUSINDBK",
        "FEDERALBNK", "AUBANK", "BANDHANBNK", "IDFCFIRSTB", "RBLBANK", "KARURVYSYA", "CUB"
    ],
    "^CNXPSUBANK": [
        "SBIN", "BANKBARODA", "PNB", "CANBK", "UNIONBANK", "BANKINDIA", "INDIANB", "MAHABANK"
    ],
    "^CNXFIN": [
        "BAJFINANCE", "BAJAJFINSV", "SHRIRAMFIN", "CHOLAFIN", "JIOFIN",
        "PFC", "RECLTD", "MUTHOOTFIN", "MANAPPURAM", "LICHSGFIN", "SBICARD",
        "HDFCLIFE", "SBILIFE", "ICICIPRULI", "LTF", "IIFL", "ANGELONE", "CGCL",
        "APTUS", "PAYTM", "POLICYBZR", "TFCILTD"
    ],
    "^CNXAUTO": [
        "M&M", "MARUTI", "TATAMOTORS", "BAJAJ-AUTO", "EICHERMOT", "TVSMOTOR",
        "ASHOKLEY", "BHARATFORG", "MOTHERSON", "BALKRISIND", "MRF", "APOLLOTYRE",
        "EXIDEIND", "SONACOMS", "TMPV", "BELRISE"
    ],
    "^CNXPHARMA": [
        "SUNPHARMA", "CIPLA", "DRREDDY", "DIVISLAB", "LUPIN", "AUROPHARMA",
        "TORNTPHARM", "ALKEM", "BIOCON", "ZYDUSLIFE", "GLENMARK", "LAURUSLABS",
        "IPCALAB", "MAXHEALTH", "PPLPHARMA", "APOLLO"
    ],
    "^CNXMETAL": [
        "TATASTEEL", "HINDALCO", "JSWSTEEL", "VEDL", "JINDALSTEL", "NMDC",
        "NATIONALUM", "SAIL", "HINDZINC", "HINDCOPPER", "APLAPOLLO", "JSL", "WELCORP"
    ],
    "^CNXENERGY": [
        "RELIANCE", "NTPC", "POWERGRID", "ONGC", "BPCL", "TATAPOWER",
        "GAIL", "IOC", "HINDPETRO", "COALINDIA", "PETRONET", "OIL", "NHPC",
        "ADANIGREEN", "ADANIPOWER", "MRPL"
    ],
    "^CNXFMCG": [
        "ITC", "HINDUNILVR", "NESTLEIND", "BRITANNIA", "TATACONSUM", "VBL",
        "GODREJCP", "DABUR", "MARICO", "COLPAL", "UBL", "UNITDSPR", "RADICO",
        "TRENT", "TITAN", "NYKAA", "SWIGGY", "ETERNAL", "FIRSTCRY", "KALYANKJIL",
        "CROMPTON", "WELSPUNLIV", "DHAMPURSUG"
    ],
    "^CNXINFRA": [
        "LT", "BEL", "BHEL", "RVNL", "IRFC", "HAL", "ADANIPORTS",
        "SIEMENS", "ABB", "CGPOWER", "CUMMINSIND", "KEC", "SUZLON", "DLF",
        "GODREJPROP", "INDHOTEL", "ITCHOTELS", "BHARTIARTL", "HFCL", "ENGINERSIN",
        "JWL", "AFCONS", "TDPOWERSYS", "GREAVESCOT", "PRAJIND", "TATACHEM"
    ],
    "^CNXIT": [
        "TCS", "INFY", "HCLTECH", "WIPRO", "TECHM", "LTIM", "PERSISTENT",
        "COFORGE", "MPHASIS", "KPITTECH", "HAPPSTMNDS", "QUICKHEAL", "SAKSOFT", "PINELABS"
    ],
    "UNMAPPED_HIGH_VOL": [
        "SHADOWFAX", "URBANCO", "IVALUE", "MEESHO", "CUPID", "ZETWERK",
        "VAML", "TMCV", "JPL", "GROWW", "PFOCUS", "RATNAVEER", "SGMART",
        "LICI", "LENSKART", "BLSPOLY", "MARSONS", "ARIS", "TIMETECHNO",
        "VIKRAMSOLR", "HEGAM", "VEEGALAND", "LALITHAA", "ITI", "EPACKPEB",
        "HUBTOWN", "KITEX"
    ],
}

# ==============================================================================
# 2. US S&P / NASDAQ UNIVERSE: 156 Liquid Stocks Mapped to 9 SPDR Sector ETFs
# ==============================================================================
US_SECTOR_UNIVERSE = {
    "XLK": [  # Technology & Semiconductors
        "NVDA", "AAPL", "MSFT", "AMD", "AVGO", "MU", "INTC", "QCOM", "CRM",
        "ORCL", "CSCO", "AMAT", "LRCX", "PANW", "CRWD", "FTNT", "PLTR",
        "DELL", "HPE", "STX", "WDC", "SNDK", "ARM", "MRVL", "ADBE", "ANET"
    ],
    "XLF": [  # Financials
        "JPM", "BAC", "WFC", "C", "GS", "MS", "V", "MA", "PYPL", "SQ",
        "COIN", "HOOD", "SOFI", "SCHW", "BLK", "AXP", "USB", "PNC"
    ],
    "XLY": [  # Consumer Discretionary
        "AMZN", "TSLA", "HD", "LOW", "NKE", "SBUX", "MCD", "BKNG", "ABNB",
        "UBER", "DASH", "SHOP", "TGT", "BBY", "GM", "F", "RIVN", "LCID"
    ],
    "XLC": [  # Communication Services
        "META", "GOOGL", "GOOG", "NFLX", "DIS", "CMCSA", "T", "VZ",
        "TMUS", "SNAP", "ROKU", "SPOT", "RBLX", "APP"
    ],
    "XLV": [  # Healthcare & Biotech
        "LLY", "UNH", "JNJ", "MRK", "ABBV", "PFE", "MRNA", "AMGN", "GILD",
        "VRTX", "REGN", "ISRG", "HUM", "CNC", "CVS", "BMY", "BIIB"
    ],
    "XLE": [  # Energy
        "XOM", "CVX", "COP", "SLB", "EOG", "MPC", "VLO", "PSX", "OXY",
        "HAL", "BKR", "DVN", "APA", "TRGP"
    ],
    "XLI": [  # Industrials & Defense
        "BA", "CAT", "GE", "HON", "UNP", "UPS", "FDX", "LMT", "RTX",
        "NOC", "GD", "DE", "CSX", "DAL", "UAL", "AAL", "BE", "GNRC"
    ],
    "XLP": [  # Consumer Staples
        "WMT", "COST", "PG", "KO", "PEP", "PM", "MO", "MDLZ", "CL",
        "KMB", "KR", "MNST", "EL"
    ],
    "XLB": [  # Materials & Metals
        "LIN", "FCX", "NEM", "NUE", "AA", "CLF", "ALB", "DOW", "CF", "MOS"
    ],
}


# ==============================================================================
# 3. MARKET DATA & 15-MINUTE INDICATOR ENGINE
# ==============================================================================
def fetch_15m_candles(ticker: str, tz: ZoneInfo, range_str: str = "10d") -> pd.DataFrame:
    encoded = ticker.replace("^", "%5E")
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{encoded}?interval=15m&range={range_str}"
    for attempt in range(2):
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)",
                "Accept": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(req, context=SSL_CTX, timeout=8) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
            res = payload["chart"]["result"][0]
            q = res["indicators"]["quote"][0]
            df = pd.DataFrame({
                "Time": pd.to_datetime(res["timestamp"], unit="s", utc=True),
                "Open": q["open"],
                "High": q["high"],
                "Low": q["low"],
                "Close": q["close"],
                "Volume": q["volume"],
            }).dropna()
            if df.empty:
                return df
            df["LocalTime"] = df["Time"].dt.tz_convert(tz)
            df["Date"] = df["LocalTime"].dt.date
            df["Clock"] = df["LocalTime"].dt.time
            return df
        except Exception:
            pytime.sleep(0.2 * (attempt + 1))
    return pd.DataFrame()


def compute_indicators(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    tp = (df["High"] + df["Low"] + df["Close"]) / 3.0
    df["PV"] = tp * df["Volume"]
    df["VWAP"] = df.groupby("Date")["PV"].cumsum() / df.groupby("Date")["Volume"].cumsum().replace(0, np.nan)

    df["EMA9"] = df["Close"].ewm(span=9, adjust=False).mean()
    df["EMA21"] = df["Close"].ewm(span=21, adjust=False).mean()
    df["VolMA20"] = df["Volume"].rolling(20).mean()

    prev_close = df["Close"].shift(1)
    tr = pd.concat([
        df["High"] - df["Low"],
        (df["High"] - prev_close).abs(),
        (df["Low"] - prev_close).abs(),
    ], axis=1).max(axis=1)
    df["ATR"] = tr.rolling(14).mean()
    df["ATR_Pct"] = (df["ATR"] / df["Close"]) * 100.0

    up_move = df["High"].diff()
    down_move = -df["Low"].diff()
    plus_dm = np.where((up_move > down_move) & (up_move > 0), up_move, 0.0)
    minus_dm = np.where((down_move > up_move) & (down_move > 0), down_move, 0.0)
    atr_smooth = tr.ewm(alpha=1 / 14, adjust=False).mean().replace(0, np.nan)
    plus_di = 100 * pd.Series(plus_dm, index=df.index).ewm(alpha=1 / 14, adjust=False).mean() / atr_smooth
    minus_di = 100 * pd.Series(minus_dm, index=df.index).ewm(alpha=1 / 14, adjust=False).mean() / atr_smooth
    dx = (100 * (plus_di - minus_di).abs() / (plus_di + minus_di).replace(0, np.nan)).fillna(0)
    df["ADX"] = dx.ewm(alpha=1 / 14, adjust=False).mean()

    delta = df["Close"].diff()
    gain = delta.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean().replace(0, np.nan)
    df["RSI"] = 100 - (100 / (1 + gain / loss))
    return df


# ==============================================================================
# 4. SIDEBAR CONFIGURATION
# ==============================================================================
st.title("🚀 V9 Asymmetric Live Paper Trader — 15m Engine (NSE + S&P 500)")
st.caption("V9-BUY (Pure Hold) + V9-SHORT (1:2.0 Sniper + 1.3R Fee-BE Shield) • 15-Min Candle Scan • Daily Loss Circuit Breaker")

with st.sidebar:
    st.header("1. Market & Capital Setup")
    market_choice = st.selectbox(
        "Active Market",
        [
            "NSE — NIFTY-500 + High-Vol Unmapped (₹)",
            "NYSE / NASDAQ — S&P Sector Universe ($)",
        ],
    )
    is_nse = market_choice.startswith("NSE")
    curr = "₹" if is_nse else "$"
    market_tz = IST if is_nse else EST
    log_file = "paper_trades_v9_nse.csv" if is_nse else "paper_trades_v9_us.csv"

    # Reset session state cleanly if market switches
    if "v9_active_market" not in st.session_state or st.session_state.v9_active_market != market_choice:
        st.session_state.v9_active_market = market_choice
        st.session_state.open_trades = []
        st.session_state.traded_today = set()
        if os.path.exists(log_file):
            st.session_state.closed_trades = pd.read_csv(log_file).to_dict("records")
        else:
            st.session_state.closed_trades = []

    capital = st.number_input(
        f"Total Capital ({curr})",
        value=60000.0 if is_nse else 5000.0,
        step=5000.0 if is_nse else 500.0,
    )
    leverage = st.slider("Intraday Leverage (x)", 1, 5, 5 if is_nse else 4)
    max_concurrent = st.slider("Max Concurrent Open Trades", 1, 8, 4)
    risk_per_trade = st.number_input(
        f"Risk Unit Per Trade ({curr})",
        value=600.0 if is_nse else 35.0,
        step=50.0 if is_nse else 5.0,
    )
    daily_loss_limit = st.number_input(
        f"Daily Loss Circuit Breaker ({curr})",
        value=1200.0 if is_nse else 70.0,
        step=100.0 if is_nse else 10.0,
        help="Halts new entries for the rest of the day once realized net loss hits this limit.",
    )
    fee_per_cycle = st.number_input(
        f"Round-Trip Brokerage + Taxes ({curr})",
        value=60.0 if is_nse else 2.0,
        step=5.0 if is_nse else 0.5,
    )
    refresh_sec = st.slider("Auto-Scan Interval (Seconds)", 30, 180, 60, step=15)

    st.header("2. Universe & Session Window")
    if is_nse:
        default_sectors = [s for s in NIFTY500_SECTOR_UNIVERSE.keys() if s != "^CNXIT"]
        selected_sectors = st.multiselect(
            "Active NSE Sectors + Unmapped Pool",
            options=list(NIFTY500_SECTOR_UNIVERSE.keys()),
            default=default_sectors,
        )
        unmapped_vol_mult = st.slider("Unmapped Min Volume Surge (x)", 1.0, 3.0, 2.00, step=0.10)
        unmapped_min_avg_vol = st.number_input("Unmapped Min 20-Bar Avg Vol", value=25000, step=5000)
        us_min_price = 0.0
        session_mode = st.selectbox(
            "NSE Entry Window (IST)",
            [
                "Prime Window (10:00 – 11:15 IST) (Recommended)",
                "Extended Morning (10:00 – 11:30 IST)",
                "Full Morning (09:45 – 11:30 IST)",
                "Prime (10:00 – 11:15) + Post-Lunch (13:30 – 14:15 IST)",
            ],
        )
        square_off_clock = time(15, 15)
        min_sector_move = st.slider("Min Sector / ^CRSLDX Move (%)", 0.15, 0.60, 0.25, step=0.05)
    else:
        default_us_sectors = ["XLK", "XLY", "XLV", "XLI", "XLE", "XLB"]
        selected_sectors = st.multiselect(
            "Active S&P SPDR Sector ETFs",
            options=list(US_SECTOR_UNIVERSE.keys()),
            default=default_us_sectors,
        )
        unmapped_vol_mult = 1.0
        unmapped_min_avg_vol = 25000
        us_min_price = st.number_input("US Min Share Price ($)", value=50.0, step=5.0)
        session_mode = st.selectbox(
            "US Entry Window (EST)",
            [
                "US Sweet Spot (10:30 – 11:30 & 13:45 – 14:30 EST) (Recommended)",
                "US Prime Morning (10:30 – 11:30 EST)",
                "US Full Window (10:00 – 11:30 & 13:30 – 14:30 EST)",
            ],
        )
        square_off_clock = time(15, 45)
        min_sector_move = st.slider("Min SPDR Sector Move (%)", 0.10, 0.50, 0.20, step=0.05)

    st.header("3. V9 Asymmetric Rules")
    buy_adx_min = st.slider("V9-BUY Min ADX(14)", 24, 40, 32)
    buy_vol_mult = st.slider("V9-BUY Min Volume Surge (x)", 0.2, 2.0, 0.90, step=0.05)
    buy_exit_mode = st.selectbox(
        "V9-BUY Exit Engine",
        [
            "Pure Hold to Session Close (V9 Winner)",
            "Smart Hold: Lock Net Profit at +1.4R, Hold Rest",
            "Fixed 1:2.0 Net Target (BE Lock at +1.3R)",
        ],
    )

    short_adx_min = st.slider("V9-SHORT Min ADX(14)", 26, 42, 34)
    short_vol_mult = st.slider("V9-SHORT Min Volume Surge (x)", 0.2, 2.5, 1.40, step=0.05)
    short_exit_mode = st.selectbox(
        "V9-SHORT Exit Engine",
        [
            "Fixed 1:2.0 Net Target (BE Lock at +1.3R) (V9 Winner)",
            "Smart Hold: Lock Net Profit at +1.4R, Hold Rest",
            "Pure Hold to Session Close",
        ],
    )

    run_algo = st.toggle("🟢 Start Autonomous V9 Paper Trader", value=False)


def is_in_entry_window(clk: time, mode: str, nse_flag: bool) -> bool:
    if nse_flag:
        if mode.startswith("Prime Window"):
            return time(10, 0) <= clk <= time(11, 15)
        if mode.startswith("Extended Morning"):
            return time(10, 0) <= clk <= time(11, 30)
        if mode.startswith("Full Morning"):
            return time(9, 45) <= clk <= time(11, 30)
        if mode.startswith("Prime (10:00"):
            return (time(10, 0) <= clk <= time(11, 15)) or (time(13, 30) <= clk <= time(14, 15))
        return time(10, 0) <= clk <= time(11, 15)
    else:
        if mode.startswith("US Sweet Spot"):
            return (time(10, 30) <= clk <= time(11, 30)) or (time(13, 45) <= clk <= time(14, 30))
        if mode.startswith("US Prime Morning"):
            return time(10, 30) <= clk <= time(11, 30)
        return (time(10, 0) <= clk <= time(11, 30)) or (time(13, 30) <= clk <= time(14, 30))


def persist_closed_trade(record: dict):
    st.session_state.closed_trades.append(record)
    pd.DataFrame(st.session_state.closed_trades).to_csv(log_file, index=False)


# ==============================================================================
# 5. LIVE CYCLE EXECUTION (15-MIN CANDLES + SECTOR ALIGNMENT + CIRCUIT BREAKER)
# ==============================================================================
now_local = datetime.now(market_tz)
today_date = now_local.date()
now_clock = now_local.time()
today_str = str(today_date)

# Calculate today's realized net P&L for the Daily Circuit Breaker
today_realized_net = sum(
    float(t["Net P&L"])
    for t in st.session_state.closed_trades
    if str(t.get("Date")) == today_str
)
breaker_tripped = today_realized_net <= -float(daily_loss_limit)
in_window = is_in_entry_window(now_clock, session_mode, is_nse)
past_square_off = now_clock >= square_off_clock

# Top Status Banner
st.info(
    f"🕒 **Market Clock:** {now_local.strftime('%Y-%m-%d %H:%M:%S %Z')} | "
    f"**Entry Window:** {'🟢 ACTIVE' if (in_window and not breaker_tripped and not past_square_off) else '⏸️ STANDBY'} | "
    f"**Today Realized Net P&L:** {curr}{today_realized_net:,.2f} / Limit -{curr}{daily_loss_limit:,.2f} "
    f"{'🚨 CIRCUIT BREAKER ACTIVE' if breaker_tripped else ''}"
)

live_quotes = {}
scanner_rows = []

if selected_sectors:
    universe_dict = NIFTY500_SECTOR_UNIVERSE if is_nse else US_SECTOR_UNIVERSE
    suffix = ".NS" if is_nse else ""

    # 1. Fetch Sector Indices + Broad Market Index
    if is_nse:
        sec_tickers = [s for s in selected_sectors if s.startswith("^")] + ["^CRSLDX", "^NSEI"]
    else:
        sec_tickers = list(selected_sectors) + ["SPY"]

    sector_pct_map = {}
    with ThreadPoolExecutor(max_workers=6) as ex:
        sec_futs = {ex.submit(fetch_15m_candles, idx_t, market_tz, "5d"): idx_t for idx_t in set(sec_tickers)}
        for fut, idx_t in sec_futs.items():
            sdf = fut.result()
            if not sdf.empty:
                daily_close = sdf.groupby("Date")["Close"].last()
                if len(daily_close) >= 2:
                    prev_c = float(daily_close.iloc[-2])
                    curr_c = float(sdf.iloc[-1]["Close"])
                    sector_pct_map[idx_t] = ((curr_c - prev_c) / prev_c) * 100.0
                else:
                    open_c = float(sdf.iloc[0]["Open"])
                    curr_c = float(sdf.iloc[-1]["Close"])
                    sector_pct_map[idx_t] = ((curr_c - open_c) / open_c) * 100.0

    broad_pct = sector_pct_map.get("^CRSLDX", sector_pct_map.get("^NSEI", 0.0)) if is_nse else sector_pct_map.get("SPY", 0.0)

    # 2. Fetch 15m data for open trades + selected universe
    open_syms = {p["Symbol"] for p in st.session_state.open_trades}
    scan_syms = list(dict.fromkeys([sym for sec in selected_sectors for sym in universe_dict[sec]] + list(open_syms)))

    def load_live_symbol(sym):
        pytime.sleep(0.02)
        df = fetch_15m_candles(f"{sym}{suffix}", market_tz, "10d")
        if df.empty or len(df) < 25:
            return sym, None
        return sym, compute_indicators(df)

    stock_dfs = {}
    with ThreadPoolExecutor(max_workers=8) as ex:
        for sym, df in ex.map(load_live_symbol, scan_syms):
            if df is not None:
                stock_dfs[sym] = df
                live_quotes[sym] = float(df.iloc[-1]["Close"])

    # 3. Manage Open Positions First (SL, Profit-Lock, Target, Square-Off)
    still_open = []
    for pos in st.session_state.open_trades:
        sym = pos["Symbol"]
        df = stock_dfs.get(sym)
        if df is None or df.empty:
            still_open.append(pos)
            continue

        c0 = df.iloc[-1]
        curr_p = float(c0["Close"])
        high_p = float(c0["High"])
        low_p = float(c0["Low"])
        side_exit_mode = buy_exit_mode if pos["Side"] == "BUY" else short_exit_mode

        # Check +1.3R / +1.4R Breakeven / Profit Lock
        if not pos["Locked"] and "Pure Hold" not in side_exit_mode:
            trigger_r = 1.3 if "Fixed" in side_exit_mode else 1.4
            unrealized = (high_p - pos["Entry"]) * pos["Qty"] if pos["Side"] == "BUY" else (pos["Entry"] - low_p) * pos["Qty"]
            if unrealized >= trigger_r * risk_per_trade:
                cushion = (20.0 if is_nse else 2.0) if "Fixed" in side_exit_mode else (120.0 if is_nse else 10.0)
                lock_gross = fee_per_cycle + cushion
                offset = lock_gross / pos["Qty"]
                pos["SL"] = round(pos["Entry"] + offset, 2) if pos["Side"] == "BUY" else round(pos["Entry"] - offset, 2)
                pos["Locked"] = True

        exit_price, reason = None, None
        if pos["Side"] == "BUY":
            if low_p <= pos["SL"]:
                exit_price, reason = pos["SL"], ("Profit-Lock Stop" if pos["Locked"] else "Stop-Loss")
            elif pos["Target"] and high_p >= pos["Target"]:
                exit_price, reason = pos["Target"], "Target 1:2 Hit"
        else:
            if high_p >= pos["SL"]:
                exit_price, reason = pos["SL"], ("Profit-Lock Stop" if pos["Locked"] else "Stop-Loss")
            elif pos["Target"] and low_p <= pos["Target"]:
                exit_price, reason = pos["Target"], "Target 1:2 Hit"

        if exit_price is None and past_square_off:
            exit_price, reason = curr_p, f"{square_off_clock.strftime('%H:%M')} Square-Off"

        if exit_price is not None:
            gross = (exit_price - pos["Entry"]) * pos["Qty"] if pos["Side"] == "BUY" else (pos["Entry"] - exit_price) * pos["Qty"]
            net = round(gross - fee_per_cycle, 2)
            today_realized_net += net
            persist_closed_trade({
                "Date": today_str,
                "Entry Time": pos["Entry Time"],
                "Exit Time": now_local.strftime("%H:%M"),
                "Symbol": sym,
                "Sector": pos["Sector"],
                "Side": pos["Side"],
                "Engine": pos["Engine"],
                "Qty": pos["Qty"],
                "Invested": pos["Invested"],
                "Entry": pos["Entry"],
                "Exit": round(exit_price, 2),
                "Reason": reason,
                "Gross P&L": round(gross, 2),
                "Net P&L": net,
            })
        else:
            still_open.append(pos)

    st.session_state.open_trades = still_open
    breaker_tripped = today_realized_net <= -float(daily_loss_limit)

    # 4. Scan for New 15m V9 Candidates
    candidates = []
    min_day_move = 0.35 if is_nse else 0.40
    min_atr_pct = 0.30 if is_nse else 0.35
    min_sl_pct = 0.0055 if is_nse else 0.0085

    for sec_idx in selected_sectors:
        is_unmapped = is_nse and (sec_idx == "UNMAPPED_HIGH_VOL")
        sec_pct = broad_pct if is_unmapped else sector_pct_map.get(sec_idx, 0.0)

        for sym in universe_dict[sec_idx]:
            df = stock_dfs.get(sym)
            if df is None or len(df) < 5:
                continue

            today_df = df[df["Date"] == today_date]
            if len(today_df) < 3:
                continue

            day_open = float(today_df.iloc[0]["Open"])
            c0 = today_df.iloc[-1]  # Current 15m bar
            c1 = today_df.iloc[-2]  # Last completed 15m bar

            if np.isnan(c1["ADX"]) or np.isnan(c1["ATR"]) or np.isnan(c1["VolMA20"]):
                continue
            if c1["ATR_Pct"] < min_atr_pct:
                continue
            if is_unmapped and c1["VolMA20"] < unmapped_min_avg_vol:
                continue

            close_p = float(c0["Close"])
            if not is_nse and close_p < us_min_price:
                continue

            vwap_p, ema9_p, ema21_p = float(c0["VWAP"]), float(c0["EMA9"]), float(c0["EMA21"])
            day_move_pct = ((close_p - day_open) / day_open) * 100.0
            vol_ratio = float(c1["Volume"] / c1["VolMA20"]) if c1["VolMA20"] > 0 else 0.0

            req_buy_vol = max(buy_vol_mult, unmapped_vol_mult) if is_unmapped else buy_vol_mult
            req_short_vol = max(short_vol_mult, unmapped_vol_mult) if is_unmapped else short_vol_mult

            side = None
            # V9-BUY Engine
            pulled_long = (
                (float(c1["Low"]) <= float(c1["EMA9"]) * 1.004)
                or (float(c0["Low"]) <= ema9_p * 1.004)
                or (float(c0["Low"]) <= vwap_p * 1.0025)
            )
            if (
                min_day_move <= day_move_pct <= 4.00
                and close_p > vwap_p
                and ema9_p > ema21_p
                and pulled_long
                and close_p > float(c0["Open"])
                and close_p > ema9_p
                and close_p > float(c1["High"])
                and 52 <= float(c1["RSI"]) <= 68
                and float(c1["ADX"]) >= buy_adx_min
                and vol_ratio >= req_buy_vol
                and sec_pct >= min_sector_move
            ):
                side = "BUY"

            # V9-SHORT Engine
            pulled_short = (
                (float(c1["High"]) >= float(c1["EMA9"]) * 0.996)
                or (float(c0["High"]) >= ema9_p * 0.996)
                or (float(c0["High"]) >= vwap_p * 0.9975)
            )
            if (
                side is None
                and -4.00 <= day_move_pct <= -min_day_move
                and close_p < vwap_p
                and ema9_p < ema21_p
                and pulled_short
                and close_p < float(c0["Open"])
                and close_p < ema9_p
                and close_p < float(c1["Low"])
                and 32 <= float(c1["RSI"]) <= 48
                and float(c1["ADX"]) >= short_adx_min
                and vol_ratio >= req_short_vol
                and sec_pct <= -min_sector_move
            ):
                side = "SHORT"

            if abs(day_move_pct) >= 0.40:
                scanner_rows.append({
                    "Symbol": sym,
                    "Sector": sec_idx,
                    f"LTP ({curr})": round(close_p, 2),
                    "Day %": round(day_move_pct, 2),
                    "Sector %": round(sec_pct, 2),
                    "ADX(14)": round(float(c1["ADX"]), 1),
                    "RSI(14)": round(float(c1["RSI"]), 1),
                    "Vol Surge": f"{vol_ratio:.2f}x",
                    "Setup": f"✅ V9-{side}" if side else "Watching",
                })

            if side:
                struct_dist = abs(close_p - ema21_p) + (0.4 * float(c1["ATR"]))
                risk_dist = max(struct_dist, close_p * min_sl_pct)
                candidates.append({
                    "Symbol": sym,
                    "Sector": sec_idx,
                    "Side": side,
                    "Entry": round(close_p, 2),
                    "RiskDist": risk_dist,
                    "VolRatio": vol_ratio,
                })

    # 5. Execute New Entries Ranked by Highest Volume Surge
    candidates = sorted(candidates, key=lambda x: -x["VolRatio"])
    margin_per_slot = capital / max_concurrent
    open_syms = {p["Symbol"] for p in st.session_state.open_trades}

    if run_algo and in_window and not past_square_off and not breaker_tripped:
        for cand in candidates:
            if len(st.session_state.open_trades) >= max_concurrent:
                break
            sym = cand["Symbol"]
            day_key = f"{today_str}_{sym}"
            if sym in open_syms or day_key in st.session_state.traded_today:
                continue

            max_qty = int((margin_per_slot * leverage) // cand["Entry"])
            qty = min(int(risk_per_trade // cand["RiskDist"]), max_qty)
            if qty >= 1:
                side_exit_mode = buy_exit_mode if cand["Side"] == "BUY" else short_exit_mode
                sl = (
                    round(cand["Entry"] - cand["RiskDist"], 2)
                    if cand["Side"] == "BUY"
                    else round(cand["Entry"] + cand["RiskDist"], 2)
                )
                target = None
                if "Fixed" in side_exit_mode:
                    fee_buf = fee_per_cycle / qty
                    target = (
                        round(cand["Entry"] + (2.0 * cand["RiskDist"]) + fee_buf, 2)
                        if cand["Side"] == "BUY"
                        else round(cand["Entry"] - (2.0 * cand["RiskDist"]) - fee_buf, 2)
                    )
                invested_margin = round((qty * cand["Entry"]) / leverage, 2)
                st.session_state.open_trades.append({
                    "Symbol": sym,
                    "Sector": cand["Sector"],
                    "Side": cand["Side"],
                    "Engine": f"V9-{cand['Side']}",
                    "Qty": qty,
                    "Invested": invested_margin,
                    "Entry": cand["Entry"],
                    "SL": sl,
                    "Target": target,
                    "Entry Time": now_local.strftime("%H:%M"),
                    "Locked": False,
                })
                st.session_state.traded_today.add(day_key)
                open_syms.add(sym)


# ==============================================================================
# 6. LIVE PORTFOLIO METRICS, OPEN POSITIONS & MANUAL EXIT CONTROLS
# ==============================================================================
closed_df = pd.DataFrame(st.session_state.closed_trades)
realized_total = float(closed_df["Net P&L"].sum()) if not closed_df.empty else 0.0
open_unrealized_net = 0.0
open_invested_total = 0.0
open_present_total = 0.0

open_display = []
for pos in st.session_state.open_trades:
    ltp = live_quotes.get(pos["Symbol"], pos["Entry"])
    gross = (ltp - pos["Entry"]) * pos["Qty"] if pos["Side"] == "BUY" else (pos["Entry"] - ltp) * pos["Qty"]
    net = round(gross - fee_per_cycle, 2)
    present_val = round(pos["Invested"] + net, 2)
    open_unrealized_net += net
    open_invested_total += pos["Invested"]
    open_present_total += present_val
    open_display.append({
        "Symbol": pos["Symbol"],
        "Sector": pos["Sector"],
        "Engine": pos["Engine"],
        "Qty": pos["Qty"],
        f"Invested ({curr})": pos["Invested"],
        f"Present Val ({curr})": present_val,
        "Entry": pos["Entry"],
        "LTP": round(ltp, 2),
        "SL": pos["SL"],
        "Target": pos["Target"] if pos["Target"] else "3:15 PM Hold",
        f"Net P&L ({curr})": net,
        "Entry Time": pos["Entry Time"],
    })

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Available Margin", f"{curr}{capital - open_invested_total:,.2f}")
c2.metric("Active Slots", f"{len(st.session_state.open_trades)} / {max_concurrent}")
c3.metric("Open Net P&L", f"{curr}{open_unrealized_net:,.2f}")
c4.metric("Today Realized Net", f"{curr}{today_realized_net:,.2f}")
c5.metric("All-Time Closed Net", f"{curr}{realized_total:,.2f}")

st.subheader("📌 Live Open Positions")
if open_display:
    open_df = pd.DataFrame(open_display)

    def color_pnl(val):
        if isinstance(val, (int, float)):
            return "color: #16a34a; font-weight: 600;" if val > 0 else ("color: #dc2626; font-weight: 600;" if val < 0 else "")
        return ""

    st.dataframe(open_df.style.map(color_pnl, subset=[f"Net P&L ({curr})"]), use_container_width=True)

    # Individual & Bulk Manual Exit Controls
    btn_cols = st.columns(len(st.session_state.open_trades) + 1)
    for idx, pos in enumerate(list(st.session_state.open_trades)):
        if btn_cols[idx].button(f"Exit {pos['Symbol']}", key=f"exit_{pos['Symbol']}"):
            ltp = live_quotes.get(pos["Symbol"], pos["Entry"])
            gross = (ltp - pos["Entry"]) * pos["Qty"] if pos["Side"] == "BUY" else (pos["Entry"] - ltp) * pos["Qty"]
            net = round(gross - fee_per_cycle, 2)
            persist_closed_trade({
                "Date": today_str,
                "Entry Time": pos["Entry Time"],
                "Exit Time": now_local.strftime("%H:%M"),
                "Symbol": pos["Symbol"],
                "Sector": pos["Sector"],
                "Side": pos["Side"],
                "Engine": pos["Engine"],
                "Qty": pos["Qty"],
                "Invested": pos["Invested"],
                "Entry": pos["Entry"],
                "Exit": round(ltp, 2),
                "Reason": "Manual Exit",
                "Gross P&L": round(gross, 2),
                "Net P&L": net,
            })
            st.session_state.open_trades = [p for p in st.session_state.open_trades if p["Symbol"] != pos["Symbol"]]
            st.rerun()

    if btn_cols[-1].button("🛑 Exit All Open Trades", type="primary"):
        for pos in list(st.session_state.open_trades):
            ltp = live_quotes.get(pos["Symbol"], pos["Entry"])
            gross = (ltp - pos["Entry"]) * pos["Qty"] if pos["Side"] == "BUY" else (pos["Entry"] - ltp) * pos["Qty"]
            net = round(gross - fee_per_cycle, 2)
            persist_closed_trade({
                "Date": today_str,
                "Entry Time": pos["Entry Time"],
                "Exit Time": now_local.strftime("%H:%M"),
                "Symbol": pos["Symbol"],
                "Sector": pos["Sector"],
                "Side": pos["Side"],
                "Engine": pos["Engine"],
                "Qty": pos["Qty"],
                "Invested": pos["Invested"],
                "Entry": pos["Entry"],
                "Exit": round(ltp, 2),
                "Reason": "Manual Exit All",
                "Gross P&L": round(gross, 2),
                "Net P&L": net,
            })
        st.session_state.open_trades = []
        st.rerun()
else:
    st.caption("No active positions right now.")

st.subheader("📡 Live 15-Minute V9 Market Scanner")
if scanner_rows:
    scan_df = pd.DataFrame(scanner_rows).sort_values(by=["Setup", "ADX(14)"], ascending=[True, False])
    st.dataframe(scan_df, use_container_width=True)
else:
    st.caption("Waiting for market candles or active session data...")

st.subheader("📒 Closed Trade Journal")
if not closed_df.empty:
    st.dataframe(closed_df.iloc[::-1], use_container_width=True)
else:
    st.caption("No closed trades recorded yet in this market journal.")

if run_algo:
    pytime.sleep(refresh_sec)
    st.rerun()
