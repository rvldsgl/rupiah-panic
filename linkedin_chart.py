import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import glob

# Load data
rate = pd.read_csv('data/idr_rate.csv', parse_dates=['date'], index_col='date')
rate = rate.sort_index()
rate = rate[rate.index >= '2026-01-01']

beli_df = None
for f in sorted(glob.glob('data/time_series_*.csv')):
    df = pd.read_csv(f, parse_dates=['Time'], index_col='Time')
    if 'beli dolar' in df.columns:
        beli_df = df
        break

C_RATE   = '#E05A4E'
C_SEARCH = '#2C7BB6'

plt.rcParams.update({
    'font.family': 'DejaVu Sans',
    'axes.spines.top': False,
    'axes.spines.right': False,
})

fig, ax1 = plt.subplots(figsize=(13, 6.5))
fig.patch.set_facecolor('white')

# Left axis: exchange rate
ax1.set_ylabel('Rupiah per 1 USD', color=C_RATE, fontsize=13, labelpad=10)
line1, = ax1.plot(rate.index, rate['usd_idr'], color=C_RATE, linewidth=2.8, label='USD/IDR rate')
ax1.fill_between(rate.index, rate['usd_idr'], 16400, alpha=0.07, color=C_RATE)
ax1.axhline(18000, color='#bbbbbb', linestyle='--', linewidth=1.2)
ax1.text(rate.index[-1], 18025, 'Rp 18,000', fontsize=9, color='#999999', ha='right')
ax1.tick_params(axis='y', labelcolor=C_RATE, labelsize=11)
ax1.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f'Rp {int(x):,}'))
ax1.set_ylim(16400, 18700)

# Right axis: beli dolar searches
ax2 = ax1.twinx()
ax2.spines['top'].set_visible(False)
ax2.set_ylabel('Search interest: "beli dolar"  (0=low, 100=peak)', color=C_SEARCH, fontsize=13, labelpad=10)
line2, = ax2.plot(beli_df.index, beli_df['beli dolar'], color=C_SEARCH, linewidth=2.5,
                  linestyle='--', marker='o', markersize=5, label='"beli dolar" searches', alpha=0.92)
ax2.fill_between(beli_df.index, beli_df['beli dolar'], alpha=0.08, color=C_SEARCH)
ax2.tick_params(axis='y', labelcolor=C_SEARCH, labelsize=11)
ax2.set_ylim(0, 125)

# Annotate search peak
peak_s = beli_df['beli dolar'].idxmax()
ax2.annotate(
    'Searches peak\n(May 31)',
    xy=(peak_s, 100),
    xytext=(-20, 20),
    textcoords='offset points',
    fontsize=10.5, color=C_SEARCH, fontweight='bold',
    arrowprops=dict(arrowstyle='->', color=C_SEARCH, lw=1.5),
    bbox=dict(boxstyle='round,pad=0.3', facecolor='white', edgecolor=C_SEARCH, alpha=0.9)
)

# Annotate rate peak
peak_r = rate['usd_idr'].idxmax()
ax1.annotate(
    'Rupiah hits record low\nRp 18,190  (Jun 9)',
    xy=(peak_r, rate['usd_idr'].max()),
    xytext=(-160, -60),
    textcoords='offset points',
    fontsize=10.5, color=C_RATE, fontweight='bold',
    arrowprops=dict(arrowstyle='->', color=C_RATE, lw=1.5),
    bbox=dict(boxstyle='round,pad=0.3', facecolor='white', edgecolor=C_RATE, alpha=0.9)
)

# X axis
ax1.xaxis.set_major_formatter(mdates.DateFormatter('%b %Y'))
ax1.xaxis.set_major_locator(mdates.MonthLocator())
ax1.tick_params(axis='x', labelsize=11)

# Title + subtitle as suptitle
fig.suptitle(
    'Indonesians searched "beli dolar" 9 days before the rupiah hit rock bottom',
    fontsize=15, fontweight='bold', color='#1a1a1a', y=1.02
)
ax1.set_title(
    'USD/IDR exchange rate vs Google search interest for "beli dolar" (Indonesia) — Jan to Jun 2026',
    fontsize=10.5, color='#666666', pad=8
)

lines  = [line1, line2]
labels = [l.get_label() for l in lines]
ax1.legend(lines, labels, frameon=False, fontsize=11, loc='upper left')

plt.tight_layout()
plt.savefig('charts/linkedin_chart.png', bbox_inches='tight', dpi=180, facecolor='white')
plt.close()
print('Done: charts/linkedin_chart.png')
