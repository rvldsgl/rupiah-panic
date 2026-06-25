# Rupiah Panic — Analysis
# Merges exchange rate + Google Trends, generates charts
#
# Run: python analysis.py
# Input:  data/idr_rate.csv, data/trends.csv, data/time_series_*.csv
# Output: charts/*.png

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import os, glob

CHART_DIR = "charts"
os.makedirs(CHART_DIR, exist_ok=True)

plt.rcParams.update({
    "font.family":        "serif",
    "font.size":          11,
    "axes.spines.top":    False,
    "axes.spines.right":  False,
    "figure.dpi":         150,
})

C_RATE   = "#E05A4E"   # red for exchange rate
C_SEARCH = "#2C7BB6"   # blue for search terms


# ─────────────────────────────────────────────
# 1. Load exchange rate (daily)
# ─────────────────────────────────────────────
print("=" * 55)
print("  Rupiah Panic - Analysis")
print("=" * 55)

print("\n[1/4] Loading exchange rate...")
rate = pd.read_csv("data/idr_rate.csv", parse_dates=["date"], index_col="date")
rate = rate.sort_index()
rate = rate[rate.index >= "2026-01-01"]

print(f"      {len(rate)} daily rows")
print(f"      Peak: Rp {int(rate['usd_idr'].max()):,} on {rate['usd_idr'].idxmax().strftime('%B %d, %Y')}")


# ─────────────────────────────────────────────
# 2. Merge all Google Trends CSVs (weekly data)
# ─────────────────────────────────────────────
print("\n[2/4] Merging Google Trends data...")

trends_frames = []

# Load manually downloaded weekly CSVs
manual_files = glob.glob("data/time_series_*.csv")
for fpath in sorted(manual_files):
    df_m = pd.read_csv(fpath, parse_dates=["Time"], index_col="Time")
    df_m.index.name = "date"
    trends_frames.append(df_m)
    col = df_m.columns[0]
    peak_week = df_m[col].idxmax().strftime("%b %d")
    print(f"      Loaded: {col:<18} peak={df_m[col].max():>3}/100 on {peak_week}")

# Load harga emas from pytrends (daily) — resample to weekly to match
if os.path.exists("data/trends.csv"):
    df_pt = pd.read_csv("data/trends.csv", parse_dates=["date"], index_col="date")
    df_pt.index = df_pt.index.tz_localize(None)
    # Resample to weekly (Sunday) to match the Google Trends export format
    df_pt_weekly = df_pt.resample("W-SUN").mean().round(0)
    trends_frames.append(df_pt_weekly)
    print(f"      Loaded pytrends (weekly): {list(df_pt.columns)}")

# Combine all into one DataFrame
trends = pd.concat(trends_frames, axis=1)
trends = trends.sort_index()
trends = trends[trends.index >= "2026-01-01"]
print(f"\n      Combined: {trends.shape[1]} terms, {len(trends)} weeks")


# ─────────────────────────────────────────────
# 3. Align weekly rate with trends (for correlation)
# ─────────────────────────────────────────────
rate_weekly = rate["usd_idr"].resample("W-SUN").mean().round(0)
rate_aligned = rate_weekly.reindex(trends.index, method="nearest")


# ─────────────────────────────────────────────
# Chart 1: Exchange rate only — clean headline chart
# ─────────────────────────────────────────────
print("\n[3/4] Generating charts...")

fig, ax = plt.subplots(figsize=(12, 4.5))

ax.plot(rate.index, rate["usd_idr"], color=C_RATE, linewidth=2.5, label="USD/IDR rate")
ax.axhline(18000, color="#aaaaaa", linestyle="--", linewidth=1, label="Rp 18,000 threshold")
ax.fill_between(rate.index, rate["usd_idr"], 16500, alpha=0.08, color=C_RATE)

# Annotate peak
peak_date = rate["usd_idr"].idxmax()
peak_val  = rate["usd_idr"].max()
ax.annotate(
    f"Peak: Rp {int(peak_val):,}\n{peak_date.strftime('%b %d, %Y')}",
    xy=(peak_date, peak_val),
    xytext=(-80, -40),
    textcoords="offset points",
    fontsize=9.5, color=C_RATE,
    arrowprops=dict(arrowstyle="-", color=C_RATE, lw=1.2),
)

ax.set_ylabel("Rp per USD", fontsize=10)
ax.set_ylim(16500, 18400)
ax.set_title("USD/IDR exchange rate — January to June 2026", fontsize=13, pad=10)
ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"Rp {int(x):,}"))
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b '%y"))
ax.xaxis.set_major_locator(mdates.MonthLocator())
ax.legend(frameon=False, fontsize=9)

plt.tight_layout()
path1 = f"{CHART_DIR}/01_overview.png"
plt.savefig(path1, bbox_inches="tight")
plt.close()
print(f"      Saved: {path1}")


# ─────────────────────────────────────────────
# Chart 2: Dual-axis — rate vs "beli dolar"
# (the headline chart for the article)
# ─────────────────────────────────────────────
beli_col = "beli dolar"

fig, ax1 = plt.subplots(figsize=(12, 5))

# Left axis: exchange rate (daily, smooth)
ax1.set_ylabel("Rp per USD", color=C_RATE, fontsize=11)
line1, = ax1.plot(rate.index, rate["usd_idr"], color=C_RATE, linewidth=2.5, label="USD/IDR rate")
ax1.axhline(18000, color="#cccccc", linestyle="--", linewidth=1)
ax1.tick_params(axis="y", labelcolor=C_RATE)
ax1.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"Rp {int(x):,}"))
ax1.set_ylim(16400, 18600)

# Right axis: beli dolar search (weekly)
ax2 = ax1.twinx()
ax2.set_ylabel('Google searches: "beli dolar" (Indonesia)', color=C_SEARCH, fontsize=11)
line2, = ax2.plot(trends.index, trends[beli_col], color=C_SEARCH, linewidth=2.5,
                  linestyle="--", label=f'"{beli_col}" searches', alpha=0.9, marker="o", markersize=4)
ax2.fill_between(trends.index, trends[beli_col], alpha=0.08, color=C_SEARCH)
ax2.tick_params(axis="y", labelcolor=C_SEARCH)
ax2.set_ylim(0, 120)

# Annotate: search peak
peak_search_date = trends[beli_col].idxmax()
peak_search_val  = trends[beli_col].max()
ax2.annotate(
    f'Searches peak\n({peak_search_date.strftime("%b %d")})',
    xy=(peak_search_date, peak_search_val),
    xytext=(12, -40),
    textcoords="offset points",
    fontsize=9, color=C_SEARCH,
    arrowprops=dict(arrowstyle="-", color=C_SEARCH, lw=1),
)

# Annotate: rate peak
rate_peak_date = rate["usd_idr"].idxmax()
rate_peak_val  = rate["usd_idr"].max()
ax1.annotate(
    f"Rate peaks\n({rate_peak_date.strftime('%b %d')})",
    xy=(rate_peak_date, rate_peak_val),
    xytext=(-80, -40),
    textcoords="offset points",
    fontsize=9, color=C_RATE,
    arrowprops=dict(arrowstyle="-", color=C_RATE, lw=1),
)

ax1.xaxis.set_major_formatter(mdates.DateFormatter("%b '%y"))
ax1.xaxis.set_major_locator(mdates.MonthLocator())
ax1.set_title(
    'When the rupiah fell, Indonesians searched "beli dolar" — before it hit rock bottom',
    fontsize=12, pad=12
)

lines  = [line1, line2]
labels = [l.get_label() for l in lines]
ax1.legend(lines, labels, frameon=False, fontsize=9, loc="upper left")

plt.tight_layout()
path2 = f"{CHART_DIR}/02_beli_dolar_vs_rate.png"
plt.savefig(path2, bbox_inches="tight")
plt.close()
print(f"      Saved: {path2}")


# ─────────────────────────────────────────────
# Chart 3: All search terms — panel chart
# Uses connected line + fill (weekly data plotted as steps)
# ─────────────────────────────────────────────

# Select key terms to feature (skip harga emas for now — it's an outlier with different behavior)
feature_terms = [c for c in trends.columns if c != "harga emas"]
n_terms = len(feature_terms)

colors_panel = ["#2C7BB6", "#E05A4E", "#4DAC26", "#F46D43", "#A6D96A", "#D7191C"]

fig, axes = plt.subplots(n_terms + 1, 1,
                          figsize=(12, 2.4 * (n_terms + 1)),
                          sharex=True)

# First panel: exchange rate
axes[0].plot(rate.index, rate["usd_idr"], color=C_RATE, linewidth=2)
axes[0].axhline(18000, color="#cccccc", linestyle="--", linewidth=0.8)
axes[0].fill_between(rate.index, rate["usd_idr"], 16500, alpha=0.08, color=C_RATE)
axes[0].set_ylabel("USD/IDR", fontsize=9)
axes[0].set_ylim(16500, 18400)
axes[0].yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"Rp {int(x):,}"))
axes[0].set_title("Rupiah crash vs Indonesian search behavior — Jan to Jun 2026",
                   fontsize=12, pad=10)

# One panel per search term
for i, col in enumerate(feature_terms):
    ax = axes[i + 1]
    c  = colors_panel[i % len(colors_panel)]
    # Use step-style for weekly data so there are no gaps
    ax.fill_between(trends.index, trends[col], step="mid", alpha=0.30, color=c)
    ax.step(trends.index, trends[col], where="mid", color=c, linewidth=1.8)
    ax.set_ylabel(col, fontsize=9, rotation=0, ha="right", labelpad=100)
    ax.set_ylim(0, 110)
    ax.set_yticks([0, 50, 100])
    ax.tick_params(axis="y", labelsize=8)
    # Annotate peak
    peak_d = trends[col].idxmax()
    peak_v = trends[col].max()
    ax.annotate(
        f"{peak_d.strftime('%b %d')}",
        xy=(peak_d, peak_v),
        xytext=(6, -6),
        textcoords="offset points",
        fontsize=7.5, color=c,
    )

axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%b '%y"))
axes[-1].xaxis.set_major_locator(mdates.MonthLocator())

plt.tight_layout()
path3 = f"{CHART_DIR}/03_all_terms_panel.png"
plt.savefig(path3, bbox_inches="tight")
plt.close()
print(f"      Saved: {path3}")


# ─────────────────────────────────────────────
# 4. Print correlation summary
# ─────────────────────────────────────────────
print("\n[4/4] Correlation with exchange rate:")
print("      (higher = stronger relationship with rupiah weakness)")
print()

for col in trends.columns:
    corr = rate_aligned.corr(trends[col])
    peak_week = trends[col].idxmax().strftime("%b %d, %Y")
    print(f"      {col:<20}  r={corr:+.3f}  peak week: {peak_week}")

print()
print("=" * 55)
print("  Done. Charts saved to charts/")
print("  -> Next: review charts, then write article")
print("=" * 55)
