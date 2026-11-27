import ccxt
import time
from datetime import datetime

exchange = ccxt.binance({'enableRateLimit': True})

trend_bot = {"usdt": 1000.0, "btc": 0.0, "name": "TREND"}
grid_bot = {"usdt": 1000.0, "btc": 0.0, "name": "GRID"}

def log(msg):
    print(f"{datetime.now().strftime('%H:%M:%S')} | {msg}", flush=True)

def get_data():
    ohlcv = exchange.fetch_ohlcv('BTC/USDT', '15m', limit=250)
    closes = [c[4] for c in ohlcv]
    return closes

def ema(prices, period):
    k = 2 / (period + 1)
    e = prices[0]
    for p in prices[1:]:
        e = p * k + e * (1 - k)
    return e

def rsi(prices, period=14):
    gains = losses = 0
    for i in range(1, period+1):
        d = prices[-i] - prices[-i-1]
        if d > 0: gains += d
        else: losses += -d
    if losses == 0: return 100
    rs = (gains/period)/(losses/period)
    return 100 - (100/(1+rs))

def bollinger(prices, period=20):
    sma = sum(prices[-period:]) / period
    std = (sum((x - sma)**2 for x in prices[-period:]) / period) ** 0.5
    return sma - 2*std, sma + 2*std

log("START - TOP 2 STRATEGIE NA PAPIERZE")

while True:
    try:
        closes = get_data()
        cena = closes[-1]
        r = rsi(closes)
        ema50 = ema(closes, 50)
        ema200 = ema(closes, 200)
        prev_ema50 = ema(closes[:-1], 50)
        prev_ema200 = ema(closes[:-1], 200)
        low_band, high_band = bollinger(closes)

        if prev_ema50 < prev_ema200 and ema50 > ema200 and trend_bot["usdt"] > 10:
            trend_bot["usdt"] -= 100
            trend_bot["btc"] += 100 / cena
            log(f"TREND KUPIL $100 @ ${cena:.0f} | EMA50 {ema50:.0f} > EMA200 {ema200:.0f} RSI {r:.0f}")

        if prev_ema50 > prev_ema200 and ema50 < ema200 and trend_bot["btc"] > 0:
            wart = trend_bot["btc"] * cena
            trend_bot["usdt"] += wart
            trend_bot["btc"] = 0
            log(f"TREND SPRZEDAL wszystko @ ${cena:.0f} | Portfel ${trend_bot['usdt']:.0f}")

        if cena <= low_band and r < 30 and grid_bot["usdt"] >= 50:
            grid_bot["usdt"] -= 50
            grid_bot["btc"] += 50 / cena
            log(f"GRID KUPIL $50 @ ${cena:.0f} | Dolna wstega ${low_band:.0f} RSI {r:.0f}")

        if cena >= high_band and r > 70 and grid_bot["btc"] > 0:
            wart = grid_bot["btc"] * cena
            grid_bot["usdt"] += wart
            grid_bot["btc"] = 0
            log(f"GRID SPRZEDAL wszystko @ ${cena:.0f} | Gorna wstega ${high_band:.0f} RSI {r:.0f}")

        wart_trend = trend_bot["usdt"] + trend_bot["btc"] * cena
        wart_grid = grid_bot["usdt"] + grid_bot["btc"] * cena
        log(f"CENA ${cena:.0f} RSI {r:.0f} | TREND: ${wart_trend:.0f} | GRID: ${wart_grid:.0f} | WYGRYWA: {'TREND' if wart_trend > wart_grid else 'GRID'}")

        time.sleep(300)

    except Exception as e:
        log(f"BLAD: {e}")
        time.sleep(60)
