# Rupiah Panic — Data Fetcher
# Fetches USD/IDR exchange rate + Google Trends search data
# Period: January 2026 - June 2026
#
# Run: python fetch_data.py
# Output: data/idr_rate.csv, data/trends.csv

import yfinance as yf
import pandas as pd
import time
import os
from pytrends.request import TrendReq

START_DATE = "2026-01-01"
END_DATE   = "2026-06-17"
DATA_DIR   = "data"
os.makedirs(DATA_DIR, exist_ok=True)

SEARCH_TERMS = [
    "beli dolar",   # panic buying USD
    "kurs dollar",  # checking the rate
    "harga emas",   # fleeing to gold
    "resesi",       # recession fear
    "dolar naik",   # dollar is rising (awareness)
]


# ─────────────────────────────────────────────
# Part 1: USD/IDR rate via Yahoo Finance
# ─────────────────────────────────────────────
def fetch_exchange_rate():
    print("[1/2] Fetching USD/IDR exchange rate...")

    tickers_to_try = ["IDR=X", "USDIDR=X"]

    for ticker_sym in tickers_to_try:
        try:
            print(f"      Trying ticker: {ticker_sym}")
            df = yf.download(
                ticker_sym,
                start=START_DATE,
                end=END_DATE,
                interval="1d",
                progress=False,
                auto_adjust=True,
            )

            if df.empty:
                print(f"      No data for {ticker_sym}, trying next...")
                continue

            # Handle MultiIndex columns from newer yfinance
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)

            df = df[["Close"]].copy()
            df.index = pd.to_datetime(df.index).tz_localize(None)
            df.index.name = "date"
            df.columns = ["usd_idr"]
            df["usd_idr"] = df["usd_idr"].round(0).astype(int)
            df = df.dropna()

            path = f"{DATA_DIR}/idr_rate.csv"
            df.to_csv(path)

            peak      = df["usd_idr"].max()
            peak_date = df["usd_idr"].idxmax().strftime("%B %d, %Y")
            start_val = df["usd_idr"].iloc[0]
            end_val   = df["usd_idr"].iloc[-1]

            print(f"      [OK] {len(df)} trading days")
            print(f"      Jan 2026 open : Rp {start_val:,}")
            print(f"      Peak          : Rp {peak:,} on {peak_date}")
            print(f"      Latest        : Rp {end_val:,}")
            print(f"      Saved         : {path}")
            return df

        except Exception as e:
            print(f"      Error with {ticker_sym}: {e}")
            continue

    print("      [FAIL] All tickers failed.")
    return None


# ─────────────────────────────────────────────
# Part 2: Google Trends via pytrends
# ─────────────────────────────────────────────
def fetch_google_trends():
    print("\n[2/2] Fetching Google Trends (Indonesia)...")
    print(f"      Terms: {', '.join(SEARCH_TERMS)}")

    # Simple init — no retry params (avoids urllib3 v2 conflict)
    pytrends = TrendReq(hl="id-ID", tz=420)

    timeframe = f"{START_DATE} {END_DATE}"

    try:
        pytrends.build_payload(
            kw_list=SEARCH_TERMS,
            cat=0,
            timeframe=timeframe,
            geo="ID",
            gprop=""
        )

        df = pytrends.interest_over_time()

        if df.empty:
            print("      [FAIL] No data returned from Google Trends.")
            return None

        if "isPartial" in df.columns:
            df = df.drop(columns=["isPartial"])

        df.index = pd.to_datetime(df.index).tz_localize(None)
        df.index.name = "date"

        path = f"{DATA_DIR}/trends.csv"
        df.to_csv(path)

        print(f"      [OK] {len(df)} weekly data points")
        print("\n      Peak week per term:")
        for term in df.columns:
            peak_week = df[term].idxmax().strftime("%b %d, %Y")
            peak_val  = df[term].max()
            print(f"        {term:<15} peak={peak_val:>3}/100  week of {peak_week}")

        return df

    except Exception as e:
        print(f"      [FAIL] {e}")
        return None


# ─────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────
def main():
    print("=" * 55)
    print("  Rupiah Panic — Data Fetcher")
    print(f"  {START_DATE}  to  {END_DATE}")
    print("=" * 55 + "\n")

    rate_df   = fetch_exchange_rate()
    trends_df = fetch_google_trends()

    print("\n" + "=" * 55)
    if rate_df is not None and trends_df is not None:
        print("  Both datasets ready.")
        print("  -> Run: python analysis.py")
    elif rate_df is not None:
        print("  Exchange rate OK. Trends failed — try again.")
    elif trends_df is not None:
        print("  Trends OK. Exchange rate failed.")
    else:
        print("  Both failed. Check internet connection.")
    print("=" * 55)


if __name__ == "__main__":
    main()
