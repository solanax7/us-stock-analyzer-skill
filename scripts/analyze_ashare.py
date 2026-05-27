#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
北方铜业 (000737.SZ / A股深交所) 技术分析脚本
用法: python analyze_ashare.py
"""

import yfinance as yf
import pandas as pd
import numpy as np
import sys

symbol = '000737.SZ'
print(f'正在获取 {symbol} 数据...\n')

try:
    ticker = yf.Ticker(symbol)
    df = ticker.history(period='9mo')
    
    print(f'原始数据行数: {len(df)}')
    print(f'列名: {list(df.columns)}')
    print()
    
    # 检查每行Close是否为NaN
    valid_mask = df['Close'].notna()
    df_valid = df[valid_mask].copy()
    
    print(f'有效价格数据行数: {len(df_valid)}')
    if len(df_valid) > 0:
        print(f'数据范围: {df_valid.index[0].strftime("%Y-%m-%d")} ~ {df_valid.index[-1].strftime("%Y-%m-%d")}')
    print()
    
    if len(df_valid) < 20:
        print('❌ 有效数据不足20条，无法计算MA20')
        sys.exit(1)
    
    # 计算均线
    df_valid['MA20'] = df_valid['Close'].rolling(window=20).mean()
    df_valid['MA60'] = df_valid['Close'].rolling(window=60).mean()
    df_valid['MA120'] = df_valid['Close'].rolling(window=120).mean()
    
    # 计算RSI(14)
    delta = df_valid['Close'].diff()
    gain = delta.where(delta > 0, 0).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / loss
    df_valid['RSI'] = 100 - (100 / (1 + rs))
    
    # 计算BIAS(12)
    ma12 = df_valid['Close'].rolling(window=12).mean()
    df_valid['BIAS12'] = (df_valid['Close'] - ma12) / ma12 * 100
    
    # 计算MACD
    ema12 = df_valid['Close'].ewm(span=12, adjust=False).mean()
    ema26 = df_valid['Close'].ewm(span=26, adjust=False).mean()
    df_valid['DIF'] = ema12 - ema26
    df_valid['DEA'] = df_valid['DIF'].ewm(span=9, adjust=False).mean()
    df_valid['MACD'] = (df_valid['DIF'] - df_valid['DEA']) * 2
    
    # 计算ATR(14)
    tr1 = df_valid['High'] - df_valid['Low']
    tr2 = abs(df_valid['High'] - df_valid['Close'].shift(1))
    tr3 = abs(df_valid['Low'] - df_valid['Close'].shift(1))
    df_valid['TR'] = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    df_valid['ATR'] = df_valid['TR'].rolling(window=14).mean()
    
    # 最新数据
    latest = df_valid.iloc[-1]
    prev = df_valid.iloc[-2]
    close_p = float(latest['Close'])
    open_p = float(latest['Open'])
    high_p = float(latest['High'])
    low_p = float(latest['Low'])
    prev_close = float(prev['Close'])
    change_pct = (close_p / prev_close - 1) * 100
    
    # 成交量
    avg_vol = float(df_valid['Volume'].rolling(window=20).mean().iloc[-1])
    vol = float(latest['Volume'])
    vol_ratio = vol / avg_vol if avg_vol > 0 else 0
    
    # 均线
    ma20 = float(latest['MA20'])
    ma60 = float(latest['MA60'])
    ma120_val = float(latest['MA120']) if pd.notna(latest['MA120']) else None
    
    # 均线斜率 (5日)
    ma20_slope = (float(df_valid['MA20'].iloc[-1]) / float(df_valid['MA20'].iloc[-5]) - 1) * 100 if pd.notna(df_valid['MA20'].iloc[-5]) else 0
    ma60_slope = (float(df_valid['MA60'].iloc[-1]) / float(df_valid['MA60'].iloc[-5]) - 1) * 100 if pd.notna(df_valid['MA60'].iloc[-5]) else 0
    ma120_slope = (float(df_valid['MA120'].iloc[-1]) / float(df_valid['MA120'].iloc[-5]) - 1) * 100 if pd.notna(df_valid['MA120'].iloc[-5]) else None
    
    # 技术指标
    rsi = float(latest['RSI'])
    bias = float(latest['BIAS12'])
    dif_val = float(latest['DIF'])
    dea_val = float(latest['DEA'])
    macd_val = float(latest['MACD'])
    atr = float(latest['ATR'])
    
    # 52周区间
    week52 = df_valid if len(df_valid) < 252 else df_valid.last('365D')
    hi52 = float(week52['High'].max())
    lo52 = float(week52['Low'].min())
    pos52 = (close_p - lo52) / (hi52 - lo52) * 100 if (hi52 - lo52) != 0 else 0
    
    # === 输出报告 ===
    date_str = df_valid.index[-1].strftime('%Y-%m-%d')
    
    print('=' * 55)
    print('北方铜业 (000737.SZ) 技术分析报告')
    print('=' * 55)
    print(f'数据日期: {date_str}')
    print()
    
    print('--- 行情数据 ---')
    print(f'收盘价:   {close_p:.2f} 元')
    print(f'开盘价:   {open_p:.2f} 元')
    print(f'最高价:   {high_p:.2f} 元')
    print(f'最低价:   {low_p:.2f} 元')
    print(f'涨跌幅:   {change_pct:+.2f}%')
    print()
    
    print('--- 成交量 ---')
    print(f'成交量:   {vol/1e6:.2f} 百万股')
    print(f'20日均量: {avg_vol/1e6:.2f} 百万股')
    vol_desc = '放量' if vol_ratio > 1.5 else '缩量' if vol_ratio < 0.7 else '正常'
    print(f'量比:     {vol_ratio:.2f}x ({vol_desc})')
    print()
    
    print('--- 均线系统 ---')
    print(f'MA20:  {ma20:.2f} 元 (偏离 {((close_p/ma20)-1)*100:+.2f}%)')
    print(f'MA60:  {ma60:.2f} 元 (偏离 {((close_p/ma60)-1)*100:+.2f}%)')
    if ma120_val is not None:
        print(f'MA120: {ma120_val:.2f} 元 (偏离 {((close_p/ma120_val)-1)*100:+.2f}%)  ⚡生命线')
    else:
        print(f'MA120: 数据不足 (需120个交易日，当前有效{len(df_valid)}条)')
    print()
    
    print('--- 均线斜率 ---')
    ma20_dir = '向上' if ma20_slope > 0.3 else '向下' if ma20_slope < -0.3 else '走平'
    ma60_dir = '向上' if ma60_slope > 0.3 else '向下' if ma60_slope < -0.3 else '走平'
    print(f'MA20斜率(5日): {ma20_slope:+.2f}% ({ma20_dir})')
    print(f'MA60斜率(5日): {ma60_slope:+.2f}% ({ma60_dir})')
    if ma120_slope is not None:
        ma120_dir = '向上' if ma120_slope > 0.3 else '向下' if ma120_slope < -0.3 else '走平'
        print(f'MA120斜率(5日): {ma120_slope:+.2f}% ({ma120_dir})')
    print()
    
    print('--- 技术指标 ---')
    rsi_zone = '超买区(>70)' if rsi > 70 else '超卖区(<30)' if rsi < 30 else '中性区(30-70)'
    print(f'RSI(14): {rsi:.1f} ({rsi_zone})')
    
    bias_zone = '超买(>6%)' if bias > 6 else '超卖(<-6%)' if bias < -6 else '正常(-6%~6%)'
    print(f'BIAS(12): {bias:.2f}% ({bias_zone})')
    
    macd_status = '金叉(DIF>DEA)' if dif_val > dea_val else '死叉(DIF<DEA)'
    print(f'MACD: DIF={dif_val:.3f}, DEA={dea_val:.3f}, MACD={macd_val:.3f} ({macd_status})')
    
    print(f'ATR(14): {atr:.2f} 元 (波动率 {atr/close_p*100:.1f}%)')
    print()
    
    print('--- 52周区间 ---')
    print(f'52周高: {hi52:.2f} 元')
    print(f'52周低: {lo52:.2f} 元')
    print(f'当前位置: {pos52:.1f}% (0%=低点, 100%=高点)')
    print()
    
    # 输出机器可读数据
    print('===MACHINE_DATA===')
    print(f'DATE={date_str}')
    print(f'CLOSE={close_p:.2f}')
    print(f'OPEN={open_p:.2f}')
    print(f'HIGH={high_p:.2f}')
    print(f'LOW={low_p:.2f}')
    print(f'CHANGE_PCT={change_pct:+.2f}')
    print(f'VOLUME={vol:.0f}')
    print(f'VOL_RATIO={vol_ratio:.2f}')
    print(f'MA20={ma20:.2f}')
    print(f'MA60={ma60:.2f}')
    ma120_out = f'{ma120_val:.2f}' if ma120_val is not None else 'N/A'
    print(f'MA120={ma120_out}')
    print(f'MA20_SLOPE={ma20_slope:+.2f}')
    print(f'MA60_SLOPE={ma60_slope:+.2f}')
    ma120_slope_out = f'{ma120_slope:+.2f}' if ma120_slope is not None else 'N/A'
    print(f'MA120_SLOPE={ma120_slope_out}')
    print(f'RSI={rsi:.1f}')
    print(f'BIAS12={bias:.2f}')
    print(f'DIF={dif_val:.3f}')
    print(f'DEA={dea_val:.3f}')
    print(f'MACD={macd_val:.3f}')
    print(f'ATR={atr:.2f}')
    print(f'HI52={hi52:.2f}')
    print(f'LO52={lo52:.2f}')
    print(f'POS52={pos52:.1f}')
    
    # 趋势定性
    if ma120_val is not None:
        price_vs_ma120 = '上方' if close_p > ma120_val else '下方'
        if ma120_slope is not None:
            ma120_dir = '向上' if ma120_slope > 0.3 else '向下' if ma120_slope < -0.3 else '走平'
            print(f'TREND_SIGNAL={price_vs_ma120} / {ma120_dir}')
            
            if price_vs_ma120 == '上方' and ma120_dir == '向上':
                trend = '趋势健康，中期资金盈利'
            elif price_vs_ma120 == '上方' and ma120_dir == '走平':
                trend = '趋势进入震荡期'
            elif price_vs_ma120 == '上方' and ma120_dir == '向下':
                trend = '趋势衰弱，警惕破位'
            elif price_vs_ma120 == '下方' and ma120_dir == '向下':
                trend = '趋势死亡，中期资金亏损'
            elif price_vs_ma120 == '下方' and ma120_dir == '走平':
                trend = '可能构筑底部'
            else:
                trend = '趋势复苏信号'
            print(f'TREND_JUDGE={trend}')
    
    print()
    print('✅ 数据分析完成')
    
except Exception as e:
    print(f'❌ 错误: {e}')
    import traceback
    traceback.print_exc()
    sys.exit(1)
