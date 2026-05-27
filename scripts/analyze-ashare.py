import yfinance as yf
import pandas as pd
import numpy as np

symbol = '000737.SZ'
print(f'正在获取 {symbol} 数据...\n')

ticker = yf.Ticker(symbol)
df = ticker.history(period='9mo')

# 检查数据有效性
print(f'数据总行数: {len(df)}')
print(f'数据列: {list(df.columns)}')
print()

# 找有效价格数据
df_valid = df.dropna(subset=['Close']).copy()
print(f'有效价格数据行数: {len(df_valid)}')
if len(df_valid) > 0:
    print(f'有效数据范围: {df_valid.index[0].strftime("%Y-%m-%d")} 至 {df_valid.index[-1].strftime("%Y-%m-%d")}')
print()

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

latest = df_valid.iloc[-1]
prev = df_valid.iloc[-2]

# === 输出报告数据 ===
print('=' * 50)
print('北方铜业 (000737.SZ) 技术分析报告')
print('=' * 50)
print()

date_str = df_valid.index[-1].strftime('%Y-%m-%d')
print(f'数据日期: {date_str}')
print()

# 价格数据
close_p = latest['Close']
open_p = latest['Open']
high_p = latest['High']
low_p = latest['Low']
change_pct = (close_p / prev['Close'] - 1) * 100

print('--- 行情数据 ---')
print(f'收盘价:   {close_p:.2f} 元')
print(f'开盘价:   {open_p:.2f} 元')
print(f'最高价:   {high_p:.2f} 元')
print(f'最低价:   {low_p:.2f} 元')
print(f'涨跌幅:   {change_pct:+.2f}%')
print()

# 成交量
avg_vol = df_valid['Volume'].rolling(window=20).mean().iloc[-1]
vol_ratio = latest['Volume'] / avg_vol if avg_vol > 0 else 0
print('--- 成交量 ---')
print(f'成交量:   {latest["Volume"]/1e6:.2f} 百万股')
print(f'20日均量: {avg_vol/1e6:.2f} 百万股')
vol_desc = '放量' if vol_ratio > 1.5 else '缩量' if vol_ratio < 0.7 else '正常'
print(f'量比:     {vol_ratio:.2f}x ({vol_desc})')
print()

# 均线系统
ma20 = latest['MA20']
ma60 = latest['MA60']
ma120 = latest['MA120']
print('--- 均线系统 ---')
print(f'MA20:  {ma20:.2f} 元 (偏离 {((close_p/ma20)-1)*100:+.2f}%)')
print(f'MA60:  {ma60:.2f} 元 (偏离 {((close_p/ma60)-1)*100:+.2f}%)')
if pd.notna(ma120):
    print(f'MA120: {ma120:.2f} 元 (偏离 {((close_p/ma120)-1)*100:+.2f}%)  ⚡生命线')
else:
    print(f'MA120: 数据不足 (有效数据{len(df_valid)}条，需120条)')
print()

# 均线斜率
ma20_slope = (df_valid['MA20'].iloc[-1] / df_valid['MA20'].iloc[-5] - 1) * 100
ma60_slope = (df_valid['MA60'].iloc[-1] / df_valid['MA60'].iloc[-5] - 1) * 100
print('--- 均线斜率 ---')
print(f'MA20斜率(5日): {ma20_slope:+.2f}% ({("向上" if ma20_slope > 0 else "向下" if ma20_slope < 0 else "走平")})')
print(f'MA60斜率(5日): {ma60_slope:+.2f}% ({("向上" if ma60_slope > 0 else "向下" if ma60_slope < 0 else "走平")})')
print()

# 技术指标
print('--- 技术指标 ---')
rsi = latest['RSI']
rsi_zone = '超买区(>70)' if rsi > 70 else '超卖区(<30)' if rsi < 30 else '中性区(30-70)'
print(f'RSI(14): {rsi:.1f} ({rsi_zone})')

bias = latest['BIAS12']
bias_zone = '超买(>6%)' if bias > 6 else '超卖(<-6%)' if bias < -6 else '正常(-6%~6%)'
print(f'BIAS(12): {bias:.2f}% ({bias_zone})')

dif = latest['DIF']
dea = latest['DEA']
macd_val = latest['MACD']
macd_status = '金叉' if dif > dea else '死叉'
print(f'MACD: DIF={dif:.3f}, DEA={dea:.3f}, MACD={macd_val:.3f} ({macd_status})')

atr = latest['ATR']
atr_pct = atr / close_p * 100
print(f'ATR(14): {atr:.2f} 元 (波动率 {atr_pct:.1f}%)')
print()

# 52周区间
week52 = df_valid if len(df_valid) < 252 else df_valid.last('365D')
hi52 = week52['High'].max()
lo52 = week52['Low'].min()
pos52 = (close_p - lo52) / (hi52 - lo52) * 100
print('--- 52周区间 ---')
print(f'52周高: {hi52:.2f} 元')
print(f'52周低: {lo52:.2f} 元')
print(f'当前位置: {pos52:.1f}% (0%=低点, 100%=高点)')
print()

# 趋势定性（基于120日线）
print('--- 趋势定性 ---')
if pd.notna(ma120):
    price_vs_ma120 = '上方' if close_p > ma120 else '下方'
    ma120_slope = (df_valid['MA120'].iloc[-1] / df_valid['MA120'].iloc[-5] - 1) * 100 if pd.notna(df_valid['MA120'].iloc[-5]) else 0
    ma120_direction = '向上' if ma120_slope > 0.5 else '向下' if ma120_slope < -0.5 else '走平'
    print(f'股价 vs MA120: {price_vs_ma120} (偏离 {((close_p/ma120)-1)*100:+.2f}%)')
    print(f'MA120斜率: {ma120_slope:+.2f}% ({ma120_direction})')
    
    if price_vs_ma120 == '上方' and ma120_direction == '向上':
        trend = '趋势健康，中期资金盈利'
        trend_advice = '寻找回踩买入机会'
    elif price_vs_ma120 == '上方' and ma120_direction == '走平':
        trend = '趋势进入震荡期'
        trend_advice = '观望，等待方向选择'
    elif price_vs_ma120 == '上方' and ma120_direction == '向下':
        trend = '趋势衰弱，警惕破位'
        trend_advice = '不追涨，关注止盈'
    elif price_vs_ma120 == '下方' and ma120_direction == '向下':
        trend = '趋势死亡，中期资金亏损'
        trend_advice = '不参与'
    elif price_vs_ma120 == '下方' and ma120_direction == '走平':
        trend = '可能构筑底部'
        trend_advice = '关注放量突破信号'
    else:
        trend = '趋势复苏信号'
        trend_advice = '确认突破后可轻仓试探'
    print(f'综合判断: {trend}')
    print(f'操作指引: {trend_advice}')
else:
    print('MA120数据不足，无法完整判断趋势')
    trend = 'MA120数据不足'
    trend_advice = '等待更多数据'
print()

# 量价行为判断
print('--- 量价行为 ---')
if vol_ratio > 1.5 and change_pct > 0 and close_p >= open_p:
    vol_price_type = '放量上涨站稳'
    vp_advice = '真突破，可跟进'
elif vol_ratio > 1.5 and change_pct <= 0:
    vol_price_type = '放量不涨/放量下跌'
    vp_advice = '对面有大卖家，必须减仓'
elif vol_ratio < 0.7 and change_pct <= 0 and close_p <= open_p * 0.995:
    vol_price_type = '缩量不跌'
    vp_advice = '供给枯竭，起跑前寂静'
elif vol_ratio > 1.5 and change_pct > 0 and close_p < open_p:
    vol_price_type = '放量上涨回落'
    vp_advice = '诱多后出货，不追'
else:
    vol_price_type = '量价配合正常'
    vp_advice = '正常波动，结合趋势判断'

print(f'量价类型: {vol_price_type}')
print(f'量比: {vol_ratio:.2f}x ({vol_desc})')
print(f'涨跌: {change_pct:+.2f}%')
print(f'操作建议: {vp_advice}')
print()

# 7日趋势惯性
print('--- 7日趋势惯性 ---')
last7_highs = df_valid['High'].iloc[-7:]
last7_lows = df_valid['Low'].iloc[-7:]
prev_high = df_valid['High'].iloc[-8] if len(df_valid) >= 8 else df_valid['High'].iloc[0]
prev_low = df_valid['Low'].iloc[-8] if len(df_valid) >= 8 else df_valid['Low'].iloc[0]
no_new_high = all(h <= prev_high for h in last7_highs)
no_new_low = all(l >= prev_low for l in last7_lows)
print(f'近7日最高: {last7_highs.max():.2f} (前高: {prev_high:.2f}) -> {"未创新高" if no_new_high else "创新高"}')
print(f'近7日最低: {last7_lows.min():.2f} (前低: {prev_low:.2f}) -> {"未破新低" if no_new_low else "破新低"}')
if no_new_low and not no_new_high:
    print('判断: 7日不破新低 -> 后续大概率继续反弹，持有或加仓')
elif no_new_high and not no_new_low:
    print('判断: 7日不创新高 -> 后续大概率继续下跌，减仓或观望')
else:
    print('判断: 正常波动，继续观察')
print()

# 13周周期判断
print('--- 13周时间周期 ---')
# 找到最近一次从低点反弹的起始点
# 简化：取最近60日的最低点作为调整起点
last60 = df_valid.last('60D') if len(df_valid) >= 60 else df_valid
lowest_idx = last60['Close'].idxmin()
weeks_from_low = (df_valid.index[-1] - lowest_idx).days / 7
print(f'最近60日最低点: {last60["Close"].min():.2f} 元 ({lowest_idx.strftime("%Y-%m-%d")})')
print(f'距最低点: 约 {weeks_from_low:.1f} 周')
if weeks_from_low < 8:
    week_judge = '不足8周，可能是假反弹，不介入'
    week_action = '❌ 不介入'
elif 8 <= weeks_from_low <= 13:
    week_judge = '第8-13周，进入观察窗口'
    week_action = '👀 关注企稳信号'
elif weeks_from_low > 13:
    week_judge = '第13周+，时间过载，乖离风险加大'
    week_action = '⚠️ 关注止盈'
else:
    week_judge = '数据不足'
    week_action = '等待'
print(f'周期判断: {week_judge}')
print(f'操作建议: {week_action}')
print()

# 17.5%止损线
print('--- 17.5%止损线 ---')
stop_loss = lowest_idx and last60['Close'].min() * (1 - 0.175)
if lowest_idx:
    print(f'参考低点: {last60["Close"].min():.2f} 元 ({lowest_idx.strftime("%Y-%m-%d")})')
    print(f'17.5%止损线: {stop_loss:.2f} 元')
    if close_p > stop_loss:
        print(f'当前价 {close_p:.2f} > 止损线 {stop_loss:.2f} -> 止损线未破')
    else:
        print(f'当前价 {close_p:.2f} < 止损线 {stop_loss:.2f} -> ❌ 止损线已破，坚决止损')
print()

# 主力分歧度打分
print('--- 主力分歧度打分 ---')
# 量价关系
if vol_ratio > 1.5 and change_pct <= 0:
    vpr_score = 2
    vpr_desc = '放量滞涨2天+'
elif vol_ratio > 1.2 and change_pct <= 0:
    vpr_score = 1
    vpr_desc = '放量滞涨1天'
else:
    vpr_score = 0
    vpr_desc = '放量上涨'
print(f'  量价关系: {vpr_desc} -> {vpr_score}分')

# RSI背离（简化：RSI下降但价格上升为顶背离）
if len(df_valid) >= 5:
    price_trend = 'up' if df_valid['Close'].iloc[-1] > df_valid['Close'].iloc[-5] else 'down'
    rsi_trend = 'up' if df_valid['RSI'].iloc[-1] > df_valid['RSI'].iloc[-5] else 'down'
    if price_trend == 'up' and rsi_trend == 'down':
        divergence_score = 2
        divergence_desc = '明显顶背离'
    elif price_trend == 'up' and rsi_trend == 'up' and abs(df_valid['RSI'].iloc[-1] - df_valid['RSI'].iloc[-5]) < 5:
        divergence_score = 1
        divergence_desc = '轻微背离'
    else:
        divergence_score = 0
        divergence_desc = '量价配合'
else:
    divergence_score = 0
    divergence_desc = '数据不足'
print(f'  量价背离: {divergence_desc} -> {divergence_score}分')

# 总分
total_score = vpr_score + divergence_score
print(f'  主力分歧度总分: {total_score}/10')
if total_score >= 3:
    print('  ⚠️ 高度警惕顶部，应大幅减仓或清仓')
elif total_score >= 1:
    print('  ⚠️ 出现分歧信号，保持警惕')
else:
    print('  ✅ 暂无分歧信号，暂时安全')
print()

# === 输出机器可读格式供提取 ===
print('===MACHINE_DATA===')
print(f'DATE={date_str}')
print(f'CLOSE={close_p:.2f}')
print(f'OPEN={open_p:.2f}')
print(f'HIGH={high_p:.2f}')
print(f'LOW={low_p:.2f}')
print(f'CHANGE_PCT={change_pct:+.2f}')
print(f'VOLUME={latest["Volume"]:.0f}')
print(f'VOL_RATIO={vol_ratio:.2f}')
print(f'MA20={ma20:.2f}')
print(f'MA60={ma60:.2f}')
ma120_str = f'{ma120:.2f}' if pd.notna(ma120) else 'N/A'
print(f'MA120={ma120_str}')
print(f'MA20_SLOPE={ma20_slope:+.2f}')
print(f'MA60_SLOPE={ma60_slope:+.2f}')
print(f'RSI={rsi:.1f}')
print(f'BIAS12={bias:.2f}')
print(f'DIF={dif:.3f}')
print(f'DEA={dea:.3f}')
print(f'MACD={macd_val:.3f}')
print(f'ATR={atr:.2f}')
print(f'HI52={hi52:.2f}')
print(f'LO52={lo52:.2f}')
print(f'POS52={pos52:.1f}')
print(f'TREND={trend}')
print(f'VOL_PRICE_TYPE={vol_price_type}')
print(f'WEEK_JUDGE={week_judge}')
print(f'DIVERGENCE_SCORE={total_score}')
