import yfinance as yf
import pandas as pd
import sys

# 北方铜业 A股代码：000737.SZ（深交所）
symbol = '000737.SZ'
print(f'正在获取 {symbol} 数据...\n')

try:
    ticker = yf.Ticker(symbol)
    df = ticker.history(period='9mo')
    
    if df.empty:
        print(f'❌ Yahoo Finance 未找到 {symbol} 数据')
        print('尝试其他代码格式...')
        # A股在Yahoo的替代格式
        alt_symbols = ['000737.SS', '000737.SZ', '600737.SS', '600737.SZ']
        for alt in alt_symbols:
            t = yf.Ticker(alt)
            d = t.history(period='1mo')
            if not d.empty:
                print(f'✅ 找到数据：{alt}')
                break
        sys.exit(1)
    
    # 计算均线
    df['MA20'] = df['Close'].rolling(window=20).mean()
    df['MA60'] = df['Close'].rolling(window=60).mean()
    df['MA120'] = df['Close'].rolling(window=120).mean()
    
    # 计算RSI(14)
    delta = df['Close'].diff()
    gain = delta.where(delta > 0, 0).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / loss
    df['RSI'] = 100 - (100 / (1 + rs))
    
    latest = df.iloc[-1]
    prev = df.iloc[-2] if len(df) > 1 else None
    
    print('=' * 50)
    print(f'北方铜业 ({symbol}) 技术数据')
    print('=' * 50)
    print(f'数据日期: {df.index[-1].strftime("%Y-%m-%d")}')
    print()
    print(f'收盘价:   {latest["Close"]:.2f} 元')
    print(f'开盘价:   {latest["Open"]:.2f} 元')
    print(f'最高价:   {latest["High"]:.2f} 元')
    print(f'最低价:   {latest["Low"]:.2f} 元')
    print(f'成交量:   {latest["Volume"]/1e6:.2f} 百万股')
    print()
    print('--- 均线系统 ---')
    print(f'MA20:  {latest["MA20"]:.2f} 元 ({(latest["Close"]/latest["MA20"]-1)*100:+.2f}%)')
    print(f'MA60:  {latest["MA60"]:.2f} 元 ({(latest["Close"]/latest["MA60"]-1)*100:+.2f}%)')
    ma120 = latest['MA120']
    if pd.notna(ma120):
        print(f'MA120: {ma120:.2f} 元 ({(latest["Close"]/ma120-1)*100:+.2f}%)')
    else:
        print(f'MA120: 数据不足（需要120个交易日）')
    print()
    print('--- 技术指标 ---')
    rsi = latest['RSI']
    if pd.notna(rsi):
        print(f'RSI(14): {rsi:.1f} ', end='')
        if rsi > 70:
            print('(超买区)')
        elif rsi < 30:
            print('(超卖区)')
        else:
            print('(中性区)')
    else:
        print('RSI(14): 数据不足')
    
    # 52周高低
    if len(df) >= 252:
        week52 = df.last('365D')
    else:
        week52 = df
    print()
    print('--- 52周区间 ---')
    print(f'52周高: {week52["High"].max():.2f} 元')
    print(f'52周低: {week52["Low"].min():.2f} 元')
    print(f'当前位置: {(latest["Close"] - week52["Low"].min()) / (week52["High"].max() - week52["Low"].min()) * 100:.1f}% (0%=低点, 100%=高点)')
    print()
    print('--- 成交量分析 ---')
    avg_vol = df['Volume'].rolling(window=20).mean().iloc[-1]
    vol_ratio = latest['Volume'] / avg_vol if avg_vol > 0 else 0
    print(f'20日均量: {avg_vol/1e6:.2f} 百万股')
    print(f'量比: {vol_ratio:.2f}x ({"放量" if vol_ratio > 1.5 else "缩量" if vol_ratio < 0.7 else "正常"})')
    
    # 输出机器可读的数据行，方便后续解析
    print()
    print('===DATA===')
    print(f'DATE:{df.index[-1].strftime("%Y-%m-%d")}')
    print(f'CLOSE:{latest["Close"]:.2f}')
    print(f'OPEN:{latest["Open"]:.2f}')
    print(f'HIGH:{latest["High"]:.2f}')
    print(f'LOW:{latest["Low"]:.2f}')
    print(f'VOLUME:{latest["Volume"]:.0f}')
    print(f'MA20:{latest["MA20"]:.2f}')
    print(f'MA60:{latest["MA60"]:.2f}')
    ma120_v = latest['MA120']
    print(f'MA120:{ma120_v:.2f}' if pd.notna(ma120_v) else 'MA120:N/A')
    print(f'RSI:{rsi:.2f}' if pd.notna(rsi) else 'RSI:N/A')
    print(f'52W_HIGH:{week52["High"].max():.2f}')
    print(f'52W_LOW:{week52["Low"].min():.2f}')
    
except Exception as e:
    print(f'❌ 错误: {e}')
    import traceback
    traceback.print_exc()
    sys.exit(1)
