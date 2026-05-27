"""
stock-chart.py - Professional K-Line Chart Generator
Generates A4-landscape K-line charts with MA120, volume, RSI, support/resistance levels.

Usage:
    python stock-chart.py NOK
    python stock-chart.py NOK --period 1y --output nok-chart.png
    python stock-chart.py MU --period 6mo --ma 20,50,120

Author: WorkBuddy AI | Watermark: Cʜɛɴ9.cc
"""

import argparse
import sys
from pathlib import Path

import pandas as pd
import yfinance as yf
import mplfinance as mpf
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.patches import FancyBboxPatch
import numpy as np
from datetime import datetime, timedelta


# ─── Chinese market convention: RED=up, GREEN=down ───
COLOR_UP = '#D32F2F'       # Red for bullish (Chinese convention)
COLOR_DOWN = '#2E7D32'      # Green for bearish
COLOR_UP_LIGHT = '#FFCDD2'  # Light red for volume bars
COLOR_DOWN_LIGHT = '#C8E6C9'  # Light green for volume bars
COLOR_MA20 = '#FF9800'      # Orange
COLOR_MA50 = '#2196F3'      # Blue
COLOR_MA120 = '#9C27B0'     # Purple - Lifeline
COLOR_RSI = '#607D8B'
COLOR_BG = '#FAFAFA'
COLOR_GRID = '#E0E0E0'
COLOR_TEXT = '#333333'
COLOR_WATERMARK = '#BDBDBD'
COLOR_SUPPORT = '#FF5722'
COLOR_RESISTANCE = '#1565C0'
COLOR_52HIGH = '#E91E63'
COLOR_52LOW = '#009688'


def fetch_data(ticker: str, period: str = '1y') -> pd.DataFrame:
    """Fetch OHLCV data from Yahoo Finance."""
    stock = yf.Ticker(ticker)
    df = stock.history(period=period, auto_adjust=True)
    if df.empty:
        print(f"Error: No data returned for {ticker}")
        sys.exit(1)
    df.index = df.index.tz_localize(None)
    return df


def compute_indicators(df: pd.DataFrame, ma_list: list[int]) -> pd.DataFrame:
    """Add moving averages and RSI to DataFrame."""
    for period in ma_list:
        col_name = f'MA{period}'
        df[col_name] = df['Close'].rolling(window=period).mean()

    # RSI(14)
    delta = df['Close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / loss
    df['RSI'] = 100 - (100 / (1 + rs))

    # Average volume for highlighting
    df['AvgVol20'] = df['Volume'].rolling(window=20).mean()

    return df


def get_52wk_levels(df: pd.DataFrame) -> tuple[float, float]:
    """Return 52-week high and low."""
    high_52 = df['High'].max()
    low_52 = df['Low'].min()
    return high_52, low_52


def get_key_levels(df: pd.DataFrame, ma_list: list[int]) -> dict:
    """Identify key support/resistance levels."""
    levels = {}

    # MA levels
    for period in ma_list:
        ma_col = f'MA{period}'
        if ma_col in df.columns and not df[ma_col].iloc[-1] != df[ma_col].iloc[-1]:
            levels[f'MA{period}'] = round(df[ma_col].iloc[-1], 2)

    # 52-week high/low
    h52, l52 = get_52wk_levels(df)
    levels['52W High'] = round(h52, 2)
    levels['52W Low'] = round(l52, 2)

    # Recent swing highs/lows (last 60 trading days)
    recent = df.tail(60)
    levels['Recent High'] = round(recent['High'].max(), 2)
    levels['Recent Low'] = round(recent['Low'].min(), 2)

    # Current price
    levels['Current'] = round(df['Close'].iloc[-1], 2)

    return levels


def make_custom_style():
    """Create custom mplfinance style with Chinese convention colors."""
    # Create a base style and modify
    s = mpf.make_mpf_style(
        base_mpf_style='default',
        marketcolors=mpf.make_marketcolors(
            up=COLOR_UP,
            down=COLOR_DOWN,
            edge='inherit',
            wick='inherit',
            volume={
                'up': COLOR_UP_LIGHT,
                'down': COLOR_DOWN_LIGHT,
            },
        ),
        facecolor=COLOR_BG,
        figcolor=COLOR_BG,
        gridcolor=COLOR_GRID,
        gridstyle='--',
        gridaxis='both',
        rc={
            'axes.labelcolor': COLOR_TEXT,
            'xtick.color': COLOR_TEXT,
            'ytick.color': COLOR_TEXT,
            'axes.edgecolor': COLOR_GRID,
            'font.size': 10,
        },
    )
    return s


def generate_chart(
    ticker: str,
    df: pd.DataFrame,
    ma_list: list[int],
    output: str = None,
    show_support: bool = True,
    show_52wk: bool = True,
    dpi: int = 200,
):
    """Generate the full K-line chart with subplots."""
    levels = get_key_levels(df, ma_list)

    # ─── Prepare additional plots ───
    add_plots = []

    # Moving averages
    ma_colors = {20: COLOR_MA20, 50: COLOR_MA50, 120: COLOR_MA120}
    for period in ma_list:
        ma_col = f'MA{period}'
        if ma_col in df.columns:
            add_plots.append(
                mpf.make_addplot(
                    df[ma_col],
                    width=1.5 if period == 120 else 1.0,
                    color=ma_colors.get(period, '#666666'),
                    panel=0,
                    label=f'MA{period}',
                )
            )

    # Volume with highlight (panel 1)
    # We'll handle volume in the main plot and add avg volume line
    add_plots.append(
        mpf.make_addplot(
            df['AvgVol20'],
            width=1.0,
            color='#888888',
            panel=1,
            label='AvgVol20',
            linestyle='--',
        )
    )

    # RSI (panel 2)
    add_plots.append(
        mpf.make_addplot(
            df['RSI'],
            width=1.5,
            color=COLOR_RSI,
            panel=2,
            label='RSI(14)',
        )
    )

    # ─── Figure setup ───
    # A4 landscape at 200dpi: 297mm x 210mm = 11693 x 8268 pixels
    # We use slightly smaller to leave margins
    fig_width = 14.0  # inches
    fig_height = 8.5

    style = make_custom_style()

    # ─── Create figure with extra panels ───
    fig, axes = mpf.plot(
        df,
        type='candle',
        style=style,
        volume=True,
        addplot=add_plots,
        figsize=(fig_width, fig_height),
        returnfig=True,
        panel_ratios=(4, 1.2, 1.2),
        tight_layout=True,
    )

    ax_main, ax_vol, ax_rsi = axes[0], axes[2], axes[3] if len(axes) > 3 else axes[2]

    # ─── Add RSI overbought/oversold bands ───
    ax_rsi.axhline(y=70, color=COLOR_UP, linewidth=0.8, linestyle='--', alpha=0.7)
    ax_rsi.axhline(y=30, color=COLOR_DOWN, linewidth=0.8, linestyle='--', alpha=0.7)
    ax_rsi.axhline(y=50, color=COLOR_GRID, linewidth=0.5, linestyle=':', alpha=0.5)
    ax_rsi.set_ylim(0, 100)
    ax_rsi.set_ylabel('RSI(14)', fontsize=9)

    # Shade RSI zones
    ax_rsi.axhspan(70, 100, alpha=0.08, color=COLOR_UP)
    ax_rsi.axhspan(0, 30, alpha=0.08, color=COLOR_DOWN)
    ax_rsi.text(
        ax_rsi.get_xlim()[1], 75, 'Overbought',
        fontsize=7, color=COLOR_UP, alpha=0.7,
        ha='right', va='bottom'
    )
    ax_rsi.text(
        ax_rsi.get_xlim()[1], 25, 'Oversold',
        fontsize=7, color=COLOR_DOWN, alpha=0.7,
        ha='right', va='top'
    )

    # ─── Add support/resistance lines ───
    if show_support:
        price_min = df['Low'].min()
        price_max = df['High'].max()
        y_range = price_max - price_min

        # MA120 (lifeline)
        if 'MA120' in df.columns:
            ma120_val = df['MA120'].iloc[-1]
            if not np.isnan(ma120_val):
                ax_main.axhline(
                    y=ma120_val, color=COLOR_MA120,
                    linewidth=1.2, linestyle='-.', alpha=0.8
                )
                ax_main.text(
                    ax_main.get_xlim()[0], ma120_val,
                    f' MA120={ma120_val:.2f} (Lifeline)',
                    fontsize=7, color=COLOR_MA120,
                    va='bottom', fontweight='bold'
                )

        # 52-week high
        if show_52wk:
            ax_main.axhline(
                y=levels['52W High'], color=COLOR_52HIGH,
                linewidth=1.0, linestyle=':', alpha=0.7
            )
            ax_main.text(
                ax_main.get_xlim()[1], levels['52W High'],
                f' 52W High={levels["52W High"]:.2f} ',
                fontsize=7, color=COLOR_52HIGH,
                ha='right', va='bottom'
            )

            # 52-week low
            ax_main.axhline(
                y=levels['52W Low'], color=COLOR_52LOW,
                linewidth=1.0, linestyle=':', alpha=0.7
            )
            ax_main.text(
                ax_main.get_xlim()[1], levels['52W Low'],
                f' 52W Low={levels["52W Low"]:.2f} ',
                fontsize=7, color=COLOR_52LOW,
                ha='right', va='top'
            )

        # Current price line
        current = levels['Current']
        ax_main.axhline(
            y=current, color='#333333',
            linewidth=0.6, linestyle='-', alpha=0.4
        )

    # ─── Add MA legend ───
    legend_handles = []
    for period in ma_list:
        if f'MA{period}' in df.columns:
            from matplotlib.lines import Line2D
            legend_handles.append(
                Line2D([0], [0], color=ma_colors.get(period, '#666'), linewidth=1.5, label=f'MA{period}')
            )
    if legend_handles:
        ax_main.legend(
            handles=legend_handles,
            loc='upper left',
            fontsize=8,
            framealpha=0.8,
        )

    # ─── Watermark ───
    fig.text(
        0.98, 0.02, 'C\u029c\u025b\u05339.cc',
        fontsize=14, color=COLOR_WATERMARK,
        alpha=0.4, ha='right', va='bottom',
        fontweight='bold'
    )

    # ─── Info box (top-right) ───
    info_text = (
        f"Current: ${levels['Current']:.2f}\n"
        f"52W Range: ${levels['52W Low']:.2f} - ${levels['52W High']:.2f}\n"
        f"RSI(14): {df['RSI'].iloc[-1]:.1f}"
    )
    if 'MA120' in df.columns:
        ma120 = df['MA120'].iloc[-1]
        if not np.isnan(ma120):
            bias = ((levels['Current'] - ma120) / ma120) * 100
            info_text += f"\nMA120: ${ma120:.2f} ({bias:+.1f}%)"

    props = dict(boxstyle='round,pad=0.5', facecolor='white', alpha=0.85, edgecolor=COLOR_GRID)
    ax_main.text(
        0.99, 0.99, info_text,
        transform=ax_main.transAxes,
        fontsize=8, verticalalignment='top', horizontalalignment='right',
        bbox=props, family='monospace'
    )

    # ─── Title with date ───
    last_date = df.index[-1].strftime('%Y-%m-%d')
    ax_main.set_title(
        f'{ticker} Daily Chart | {last_date} | {df.shape[0]} trading days',
        fontsize=14, fontweight='bold', color=COLOR_TEXT, pad=10
    )

    # ─── Save ───
    if output is None:
        output = f'{ticker.lower()}_chart_{datetime.now().strftime("%Y%m%d")}.png'

    plt.savefig(
        output,
        dpi=dpi,
        bbox_inches='tight',
        facecolor=COLOR_BG,
        edgecolor='none',
        pad_inches=0.3,
    )
    plt.close()

    print(f"Chart saved: {output}")
    return output


def main():
    parser = argparse.ArgumentParser(
        description='Generate professional K-line chart for US stocks'
    )
    parser.add_argument('ticker', type=str, help='Stock ticker (e.g. NOK, MU, AAPL)')
    parser.add_argument(
        '--period', type=str, default='1y',
        choices=['1mo', '3mo', '6mo', '1y', '2y', '5y', 'max'],
        help='Data period (default: 1y)'
    )
    parser.add_argument('--output', type=str, default=None, help='Output file path')
    parser.add_argument(
        '--ma', type=str, default='20,50,120',
        help='Comma-separated MA periods (default: 20,50,120)'
    )
    parser.add_argument('--dpi', type=int, default=200, help='Output DPI (default: 200)')
    parser.add_argument('--no-support', action='store_true', help='Hide support/resistance lines')
    parser.add_argument('--no-52wk', action='store_true', help='Hide 52-week levels')

    args = parser.parse_args()

    ma_list = [int(x.strip()) for x in args.ma.split(',')]

    print(f"Fetching {args.ticker} data ({args.period})...")
    df = fetch_data(args.ticker, args.period)

    print(f"Computing indicators (MA: {ma_list}, RSI:14)...")
    df = compute_indicators(df, ma_list)

    print("Generating chart...")
    generate_chart(
        ticker=args.ticker,
        df=df,
        ma_list=ma_list,
        output=args.output,
        show_support=not args.no_support,
        show_52wk=not args.no_52wk,
        dpi=args.dpi,
    )

    # Quick stats
    print(f"\n--- Quick Stats ---")
    print(f"Period: {df.index[0].strftime('%Y-%m-%d')} to {df.index[-1].strftime('%Y-%m-%d')}")
    print(f"Current Price: ${df['Close'].iloc[-1]:.2f}")
    if 'MA120' in df.columns:
        ma120 = df['MA120'].iloc[-1]
        if not np.isnan(ma120):
            print(f"MA120: ${ma120:.2f} (bias: {((df['Close'].iloc[-1] - ma120)/ma120)*100:+.1f}%)")
    if 'RSI' in df.columns:
        print(f"RSI(14): {df['RSI'].iloc[-1]:.1f}")
    print(f"Avg Volume (20d): {df['AvgVol20'].iloc[-1]:,.0f}")
    print(f"52W High: ${df['High'].max():.2f}")
    print(f"52W Low: ${df['Low'].min():.2f}")


if __name__ == '__main__':
    main()
