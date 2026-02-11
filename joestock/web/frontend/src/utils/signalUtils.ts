/**
 * 买卖信号工具 - 与后端基本信号逻辑一致（add_basic_signals）
 * 供股票详情、股票追踪等视图共用，确保显示逻辑统一
 */

export type KlineRow = { date: string; open: number; high: number; low: number; close: number };

/** 用于 ECharts markPoint 的买卖点格式 */
export interface SignalPoint {
  name: string;
  coord: [string, number];
  value: string;
  itemStyle: { color: string };
  /** 动量三线用 diamond，基本信号用 triangle/circle */
  symbol?: 'triangle' | 'circle' | 'diamond';
  symbolRotate?: number;
}

/** 原始信号点（供转换为 Signal 等格式） */
export interface RawSignalPoint {
  date: string;
  value: number;
  name: string;
  type: 'buy' | 'sell';
  signal_type: 'basic';
}

/** 计算均线（供 getBuySellSignals 使用） */
export function calculateMA(period: number, closes: number[]): (number | null)[] {
  const result: (number | null)[] = [];
  for (let i = 0; i < closes.length; i++) {
    if (i < period - 1) {
      result.push(null);
    } else {
      const slice = closes.slice(i - period + 1, i + 1);
      result.push(slice.reduce((a, b) => a + b, 0) / period);
    }
  }
  return result;
}

/** 计算 RSI（period 默认 14） */
export function calculateRSI(closes: number[], period = 14): (number | null)[] {
  const n = closes.length;
  const out: (number | null)[] = [];
  for (let i = 0; i < n; i++) {
    if (i < period) {
      out.push(null);
      continue;
    }
    let gainSum = 0;
    let lossSum = 0;
    for (let j = i - period + 1; j <= i; j++) {
      const d = closes[j]! - closes[j - 1]!;
      if (d > 0) gainSum += d;
      else lossSum -= d;
    }
    const avgGain = gainSum / period;
    const avgLoss = lossSum / period;
    const rs = avgLoss === 0 ? 100 : avgGain / avgLoss;
    out.push(100 - 100 / (1 + rs));
  }
  return out;
}

/** 计算 EMA */
export function calculateEMA(closes: number[], span: number): (number | null)[] {
  const out: (number | null)[] = [];
  if (!closes?.length) return out;
  const k = 2 / (span + 1);
  for (let i = 0; i < closes.length; i++) {
    if (i === 0) {
      out.push(closes?.length ? (closes[0] ?? null) : null);
      continue;
    }
    const prev = out[i - 1];
    if (prev == null) {
      out.push(closes[i]);
      continue;
    }
    out.push(closes[i]! * k + prev * (1 - k));
  }
  return out;
}

/** 计算 MACD 与信号线（fast=12, slow=26, signal=9） */
export function calculateMACD(
  closes: number[],
  fast = 12,
  slow = 26,
  signalPeriod = 9
): { macd: (number | null)[]; signalLine: (number | null)[] } {
  const emaFast = calculateEMA(closes, fast);
  const emaSlow = calculateEMA(closes, slow);
  const macd: (number | null)[] = [];
  for (let i = 0; i < closes.length; i++) {
    const f = emaFast[i];
    const s = emaSlow[i];
    if (f == null || s == null) macd.push(null);
    else macd.push(f - s);
  }
  const signalLine: (number | null)[] = [];
  let prevSig: number | null = null;
  const k = 2 / (signalPeriod + 1);
  for (let i = 0; i < macd.length; i++) {
    const m = macd[i];
    if (m == null) {
      signalLine.push(null);
      continue;
    }
    if (prevSig == null) {
      prevSig = m;
      signalLine.push(m);
      continue;
    }
    const s = m * k + prevSig * (1 - k);
    signalLine.push(s);
    prevSig = s;
  }
  return { macd, signalLine };
}

/**
 * 基于 6 类技术指标与 K 线形态生成买卖信号（与后端 add_basic_signals 逻辑一致）
 * 1. MA 金叉/死叉（5/10、20/60）
 * 2. RSI 超卖回升/超买回落
 * 3. MACD 金叉/死叉
 * 4. 看涨/看跌吞没
 * 5. 锤子线/上吊线
 * 6. 十字星反转（蜻蜓/墓碑）
 */
export function getBuySellSignals(
  validRows: KlineRow[],
  ma5: (number | null)[],
  ma10: (number | null)[],
  ma20: (number | null)[],
  ma60: (number | null)[]
): { buyPoints: SignalPoint[]; sellPoints: SignalPoint[] } {
  const buyPoints: SignalPoint[] = [];
  const sellPoints: SignalPoint[] = [];
  const n = validRows.length;
  if (n < 3) return { buyPoints, sellPoints };

  const closes = validRows.map(r => r.close);
  const rsi = calculateRSI(closes, 14);
  const { macd, signalLine } = calculateMACD(closes, 12, 26, 9);

  const addBuy = (date: string, value: number, name: string, symbol: 'triangle' | 'circle' = 'triangle') => {
    buyPoints.push({
      name,
      coord: [date, value],
      value: '买',
      itemStyle: { color: '#26a69a' },
      symbol,
      symbolRotate: 0
    });
  };
  const addSell = (date: string, value: number, name: string, symbol: 'triangle' | 'circle' = 'triangle') => {
    sellPoints.push({
      name,
      coord: [date, value],
      value: '卖',
      itemStyle: { color: '#ef5350' },
      symbol,
      symbolRotate: 180
    });
  };

  for (let i = 1; i < n; i++) {
    const row = validRows[i]!;
    const prev = validRows[i - 1]!;
    const date = row.date;
    const { open, high, low, close } = row;
    const range = high - low || 1;
    const body = Math.abs(close - open);
    const upperShadow = high - Math.max(open, close);
    const lowerShadow = Math.min(open, close) - low;

    const p5_0 = ma5[i - 1];
    const p10_0 = ma10[i - 1];
    const p5 = ma5[i];
    const p10 = ma10[i];
    const p20_0 = ma20[i - 1];
    const p20 = ma20[i];
    const p60_0 = ma60[i - 1];
    const p60 = ma60[i];

    // 1. MA 金叉/死叉（5/10、20/60）
    if (p5 != null && p10 != null && p5_0 != null && p10_0 != null) {
      if (p5_0 <= p10_0 && p5 > p10) addBuy(date, low, 'MA金叉');
      if (p5_0 >= p10_0 && p5 < p10) addSell(date, high, 'MA死叉');
    }
    if (p20 != null && p60 != null && p20_0 != null && p60_0 != null) {
      if (p20_0 <= p60_0 && p20 > p60 && !buyPoints.some(b => b.coord?.[0] === date && b.name === 'MA金叉'))
        addBuy(date, low, 'MA20金叉', 'circle');
      if (p20_0 >= p60_0 && p20 < p60 && !sellPoints.some(pt => pt.coord?.[0] === date && pt.name === 'MA死叉'))
        addSell(date, high, 'MA20死叉', 'circle');
    }

    // 2. RSI 超卖回升(买) / 超买回落(卖)
    const r = rsi[i];
    const rPrev = rsi[i - 1];
    if (r != null && rPrev != null) {
      if (r < 30 && r > rPrev) addBuy(date, low, 'RSI超卖');
      if (r > 70 && r < rPrev) addSell(date, high, 'RSI超买');
    }

    // 3. MACD 金叉/死叉
    const m = macd[i];
    const s = signalLine[i];
    const mPrev = macd[i - 1];
    const sPrev = signalLine[i - 1];
    if (m != null && s != null && mPrev != null && sPrev != null) {
      if (mPrev <= sPrev && m > s) addBuy(date, low, 'MACD金叉', 'circle');
      if (mPrev >= sPrev && m < s) addSell(date, high, 'MACD死叉', 'circle');
    }

    // 4. 看涨/看跌吞没
    const prevBear = prev.close < prev.open;
    const prevBull = prev.close > prev.open;
    const currBull = close > open;
    const currBear = close < open;
    if (prevBear && currBull && open < prev.close && close > prev.open)
      addBuy(date, low, '吞没');
    if (prevBull && currBear && open > prev.close && close < prev.open)
      addSell(date, high, '吞没');

    // 5. 锤子线(买) / 上吊线(卖)
    const bodyRatio = body / range;
    const smallBody = bodyRatio < 0.3;
    const longLower = lowerShadow >= 2 * body;
    const shortUpper = upperShadow <= body;
    const ma20Prev = ma20[i - 1];
    const downtrend = ma20Prev != null && close < ma20Prev;
    const uptrend = ma20Prev != null && close > ma20Prev;
    if (smallBody && longLower && shortUpper) {
      if (downtrend) addBuy(date, low, '锤子线', 'circle');
      if (uptrend) addSell(date, high, '上吊线', 'circle');
    }

    // 6. 十字星反转：蜻蜓(买) / 墓碑(卖)
    const doji = range > 0 && body / range < 0.01;
    const isHigh = Math.abs(close - high) < 1e-6;
    const isLow = Math.abs(close - low) < 1e-6;
    if (doji) {
      if (isHigh && lowerShadow >= 2 * body && downtrend) addBuy(date, low, '十字星', 'circle');
      if (isLow && upperShadow >= 2 * body && uptrend) addSell(date, high, '十字星', 'circle');
    }
  }
  return { buyPoints, sellPoints };
}

/**
 * 将 SignalPoint 转为 StockTrackingDetailView 使用的 Signal 格式
 */
export function toTrackingSignal(
  point: SignalPoint,
  type: 'buy' | 'sell'
): { date: string; type: 'buy' | 'sell'; price: number; indicator: string; reason: string; strength: number; signal_type: 'basic' } {
  return {
    date: point.coord[0],
    type,
    price: point.coord[1],
    indicator: point.name,
    reason: point.name,
    strength: 1,
    signal_type: 'basic'
  };
}
