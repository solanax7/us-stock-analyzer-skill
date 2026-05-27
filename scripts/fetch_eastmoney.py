#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
东方财富网 API 获取北方铜业(000737)实时行情
用法: python fetch_eastmoney.py
"""

import urllib.request
import urllib.parse
import json
import sys

def fetch_eastmoney(symbol='000737', market='0'):
    """
    market: '0'=深交所, '1'=上交所
    """
    # 东方财富字段代码（常用）
    # f43=收盘价 f44=开盘价 f45=最高价 f46=最低价
    # f47=成交量(手) f48=成交额(元) f60=MA5 f152=MA10 f253=MA20
    # Actually East Money field codes are different. Let me use the known ones:
    # From East Money API docs (reverse-engineered):
    # f43=最新价 f44=今开 f45=最高 f46=最低 f47=成交量(手) f48=成交额 f169=换手率
    # f170=涨跌幅 f171=涨跌额 f116=总市值 f117=流通市值
    # f152=MA5 f153=MA10 f154=MA20 f155=MA60 f156=MA120 f234=RSI(6) f239=MACD
    
    fields = [
        'f43', 'f44', 'f45', 'f46',  # 价格数据
        'f47', 'f48', 'f170', 'f171',  # 成交量、额、涨跌幅
        'f168', 'f169',  # 换手率
        'f116', 'f117',  # 市值
        'f152', 'f153', 'f154', 'f155', 'f156',  # MA5/10/20/60/120
        'f239', 'f240', 'f241',  # MACD相关
        'f234', 'f235',  # RSI
    ]
    
    params = {
        'secid': f'{market}.{symbol}',
        'fields': ','.join(fields),
        'ut': 'fa5fd1943c7b386f172d6893dbfba10b',
    }
    
    url = 'https://push2.eastmoney.com/api/qt/stock/get?' + urllib.parse.urlencode(params)
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Referer': 'https://quote.eastmoney.com/',
        'Accept': 'application/json, text/plain, */*',
        'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
    }
    
    req = urllib.request.Request(url, headers=headers)
    
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode('utf-8'))
            return data
    except Exception as e:
        print(f'❌ 请求失败: {e}')
        return None

def main():
    print('正在从东方财富网获取北方铜业(000737)实时数据...\n')
    
    data = fetch_eastmoney('000737', '0')
    
    if not data:
        print('尝试备用方案...')
        sys.exit(1)
    
    if data.get('rc') != 0:
        print(f'❌ API返回错误: rc={data.get("rc")}')
        print(f'返回内容: {json.dumps(data, ensure_ascii=False, indent=2)[:500]}')
        sys.exit(1)
    
    stock_data = data.get('data', {})
    
    if not stock_data:
        print('❌ 未获取到股票数据')
        print(f'API返回: {json.dumps(data, ensure_ascii=False)[:500]}')
        sys.exit(1)
    
    print('✅ 数据获取成功！')
    print('=' * 50)
    
    # 辅助函数：安全获取
    def g(key, default=None):
        v = stock_data.get(key, default)
        if v is None or v == '-':
            return default
        return v
    
    # 价格数据
    close_p = g('f43')
    open_p = g('f44')
    high_p = g('f45')
    low_p = g('f46')
    change_pct = g('f170')
    change_amt = g('f171')
    vol_shou = g('f47')  # 手
    amount = g('f48')  # 元
    turnover = g('f168') or g('f169')
    
    # 市值
    total_mv = g('f116')  # 总市值（元）
    circ_mv = g('f117')   # 流通市值（元）
    
    # 均线
    ma5 = g('f152')
    ma10 = g('f153')
    ma20 = g('f154')
    ma60 = g('f155')
    ma120 = g('f156')
    
    # 技术指标
    rsi = g('f234') or g('f235')
    macd_dif = g('f239')
    macd_dea = g('f240')
    macd_val = g('f241')
    
    # 输出
    print('【行情数据】')
    if close_p is not None:
        print(f'  收盘价:   {close_p/100:.2f} 元' if close_p > 100 else f'  收盘价:   {close_p:.2f} 元')
    if open_p is not None:
        print(f'  开盘价:   {open_p/100:.2f} 元' if open_p > 100 else f'  开盘价:   {open_p:.2f} 元')
    if high_p is not None:
        print(f'  最高价:   {high_p/100:.2f} 元' if high_p > 100 else f'  最高价:   {high_p:.2f} 元')
    if low_p is not None:
        print(f'  最低价:   {low_p/100:.2f} 元' if low_p > 100 else f'  最低价:   {low_p:.2f} 元')
    if change_pct is not None:
        print(f'  涨跌幅:   {change_pct:+.2f}%')
    if change_amt is not None:
        print(f'  涨跌额:   {change_amt:+.2f} 元')
    print()
    
    if vol_shou is not None:
        vol_shares = vol_shou * 100  # 1手=100股
        print(f'  成交量:   {vol_shares/1e6:.2f} 百万股 ({vol_shou/1e4:.1f} 万手)')
    if amount is not None:
        print(f'  成交额:   {amount/1e8:.2f} 亿元')
    if turnover is not None:
        print(f'  换手率:   {turnover:.2f}%')
    print()
    
    # 均线
    print('【均线系统】')
    prices = {}
    for name, val, key in [('MA5', ma5, 'f152'), ('MA10', ma10, 'f153'), 
                           ('MA20', ma20, 'f154'), ('MA60', ma60, 'f155'), 
                           ('MA120', ma120, 'f156')]:
        if val is not None:
            # 东方财富均线数据单位：分（需要/100）
            val_yuan = val / 100 if val > 100 else val
            prices[name] = val_yuan
            if close_p is not None:
                cp = close_p / 100 if close_p > 100 else close_p
                dev = (cp / val_yuan - 1) * 100
                print(f'  {name}: {val_yuan:.2f} 元 (偏离 {dev:+.2f}%)')
            else:
                print(f'  {name}: {val_yuan:.2f} 元')
        else:
            print(f'  {name}: N/A (字段{key}未返回)')
    print()
    
    # 市值
    if total_mv is not None:
        print('【市值数据】')
        print(f'  总市值:   {total_mv/1e8:.2f} 亿元')
        if circ_mv is not None:
            print(f'  流通市值: {circ_mv/1e8:.2f} 亿元')
        print()
    
    # 技术指标
    print('【技术指标】')
    if rsi is not None:
        print(f'  RSI: {rsi:.1f} ({("超买" if rsi > 70 else "超卖" if rsi < 30 else "中性")})')
    else:
        print('  RSI: N/A')
    if macd_dif is not None:
        print(f'  MACD: DIF={macd_dif:.3f}, DEA={macd_dea:.3f}, MACD={macd_val:.3f}' if macd_dea is not None else f'  MACD: DIF={macd_dif:.3f}')
    else:
        print('  MACD: N/A')
    print()
    
    # 机器可读输出
    print('===EASTMONEY_DATA===')
    if close_p is not None:
        cp = close_p / 100 if close_p > 100 else close_p
        print(f'CLOSE={cp:.2f}')
    if open_p is not None:
        op = open_p / 100 if open_p > 100 else open_p
        print(f'OPEN={op:.2f}')
    if high_p is not None:
        hp = high_p / 100 if high_p > 100 else high_p
        print(f'HIGH={hp:.2f}')
    if low_p is not None:
        lp = low_p / 100 if low_p > 100 else low_p
        print(f'LOW={lp:.2f}')
    if change_pct is not None:
        print(f'CHANGE_PCT={change_pct:+.2f}')
    if vol_shou is not None:
        print(f'VOLUME_SHOU={int(vol_shou)}')  # 手
        print(f'VOLUME_SHARES={int(vol_shou * 100)}')  # 股
    if turnover is not None:
        print(f'TURNOVER={turnover:.2f}')
    for name, val in [('MA5', ma5), ('MA10', ma10), ('MA20', ma20), 
                      ('MA60', ma60), ('MA120', ma120)]:
        if val is not None:
            val_y = val / 100 if val > 100 else val
            print(f'{name}={val_y:.2f}')
    if rsi is not None:
        print(f'RSI={rsi:.1f}')
    if macd_dif is not None:
        print(f'MACD_DIF={macd_dif:.3f}')
        if macd_dea is not None:
            print(f'MACD_DEA={macd_dea:.3f}')
        if macd_val is not None:
            print(f'MACD_VAL={macd_val:.3f}')
    if total_mv is not None:
        print(f'TOTAL_MV={(total_mv/1e8):.2f}')
    if circ_mv is not None:
        print(f'CIRC_MV={(circ_mv/1e8):.2f}')
    
    print()
    print('✅ 东方财富数据获取完成')
    
    # 保存原始JSON供调试
    with open('eastmoney_raw.json', 'w', encoding='utf-8') as f:
        json.dump(stock_data, f, ensure_ascii=False, indent=2)
    print('原始数据已保存: eastmoney_raw.json')

if __name__ == '__main__':
    main()
