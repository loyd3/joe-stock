#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Lightweight stock recommender module.

Features:
- Aggregate data from project's DB tables (spot, indicators, fund flow).
- Build normalized features automatically from available numeric columns.
- Compute a weighted score (configurable weights) to rank stocks.
- Optional news sentiment integration (vaderSentiment if available) or accept a DataFrame of sentiments.
- Export ranked recommendations to an Excel or CSV (fallback) file in a timestamped folder.

Design notes:
- This is a baseline, rule-weighted recommender that is transparent and easy to tune.
- You can optionally plug an LLM or ML model to re-weight features or provide natural-language rationale.
"""

import os
import datetime
import logging
from typing import Dict, Optional

import numpy as np
import pandas as pd

from instock.lib import database as mdb


try:
    from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
    _HAS_VADER = True
except Exception:
    _HAS_VADER = False


DEFAULT_WEIGHTS: Dict[str, float] = {
    # positive features
    'change_rate': 0.30,
    'fund_net_amount': 0.25,
    'macd': 0.15,
    # negative features (higher is worse)
    'rsi': -0.15,
    'volatility': -0.10,
}


def ensure_dir(path: str):
    if not os.path.exists(path):
        os.makedirs(path, exist_ok=True)


def fetch_table_by_date(table_name: str, date: Optional[str] = None) -> pd.DataFrame:
    """Fetch rows for given date if date column exists, otherwise fetch entire table.

    Returns empty DataFrame on error.
    """
    try:
        # try date-filtered select; fall back to full table
        sql = None
        if date is not None:
            try:
                sql = f"SELECT * FROM `{table_name}` WHERE `date` = '{date}'"
                rows = mdb.executeSqlFetch(sql)
                if rows:
                    # fetch columns
                    conn = mdb.get_connection()
                    with conn.cursor() as cur:
                        cur.execute(f"SELECT * FROM `{table_name}` LIMIT 1")
                        cols = [d[0] for d in cur.description]
                    return pd.DataFrame(rows, columns=cols)
            except Exception:
                # fall through to full table
                pass
        # fallback full-table read via pandas if engine available
        try:
            df = pd.read_sql(sql=f"SELECT * FROM `{table_name}`", con=mdb.engine())
            return df
        except Exception:
            # last fallback: attempt fetch with executeSqlFetch
            rows = mdb.executeSqlFetch(f"SELECT * FROM `{table_name}`")
            if not rows:
                return pd.DataFrame()
            conn = mdb.get_connection()
            with conn.cursor() as cur:
                cur.execute(f"SELECT * FROM `{table_name}` LIMIT 1")
                cols = [d[0] for d in cur.description]
            return pd.DataFrame(rows, columns=cols)
    except Exception as e:
        logging.error(f"recommender.fetch_table_by_date error for {table_name}: {e}")
        return pd.DataFrame()


def build_feature_table(date: Optional[str] = None) -> pd.DataFrame:
    """Aggregate available tables into a wide DataFrame keyed by `code`.

    - Tries `cn_stock_spot`, `cn_stock_fund_flow`, `cn_stock_indicators`.
    - Keeps `code` as join key.
    """
    from instock.core import tablestructure as tbs

    spot = fetch_table_by_date(tbs.TABLE_CN_STOCK_SPOT['name'], date)
    etf = fetch_table_by_date(tbs.TABLE_CN_ETF_SPOT['name'], date)
    fund_flow = fetch_table_by_date(tbs.TABLE_CN_STOCK_FUND_FLOW['name'], date)
    indicators = fetch_table_by_date(tbs.TABLE_CN_STOCK_INDICATORS['name'], date)

    # prefer spot; join with indicators and fund_flow on `code`
    if spot is None or spot.empty:
        base = pd.DataFrame()
    else:
        base = spot.copy()

    def _merge_on_code(left: pd.DataFrame, right: pd.DataFrame) -> pd.DataFrame:
        if right is None or right.empty:
            return left
        key = 'code'
        if key not in left.columns:
            return left
        if key not in right.columns:
            return left
        return left.merge(right, on=key, how='left', suffixes=(None, '_r'))

    if not base.empty:
        base = _merge_on_code(base, indicators)
        base = _merge_on_code(base, fund_flow)
    else:
        # if spot is missing, try indicators as base
        if indicators is not None and not indicators.empty:
            base = indicators.copy()
            base = _merge_on_code(base, fund_flow)

    if base is None:
        return pd.DataFrame()

    # Normalize column names (lowercase)
    base.columns = [c.lower() if isinstance(c, str) else c for c in base.columns]

    return base


def _normalize_series(s: pd.Series) -> pd.Series:
    if s.dtype.kind in 'biufc':
        # numeric
        # avoid division by zero
        mean = s.mean()
        std = s.std()
        if std == 0 or np.isnan(std):
            return s - mean
        return (s - mean) / std
    return pd.Series([0] * len(s), index=s.index)


def compute_scores(df: pd.DataFrame, weights: Optional[Dict[str, float]] = None) -> pd.DataFrame:
    """Compute a weighted score for each stock based on available columns.

    The function maps default weights to the closest existing columns. It is forgiving if some
    expected columns do not exist: it will only use available features.
    """
    if df is None or df.empty:
        return pd.DataFrame()

    w = dict(DEFAULT_WEIGHTS)
    if weights:
        w.update(weights)

    # Lowercase keys
    cols = set(df.columns)

    # candidate column name mapping
    mapping = {
        'change_rate': ['change_rate', 'chg', 'quote_change', 'change_rate_x', 'change_rate_y'],
        'fund_net_amount': ['fund_amount', 'fund_net_amount', 'fund_amount_3', 'fund_amount_5'],
        'macd': ['macd', 'macdh', 'macds'],
        'rsi': ['rsi', 'rsi_6', 'rsi_12'],
        'volatility': ['amplitude', 'volatility', 'atr'],
    }

    feature_series = {}
    used_features = {}

    for fname, candidates in mapping.items():
        chosen = None
        for c in candidates:
            if c in cols:
                chosen = c
                break
        if chosen is not None:
            s = df[chosen].astype('float', errors='ignore')
            feature_series[fname] = _normalize_series(s)
            used_features[fname] = chosen

    if not feature_series:
        logging.info('No numeric features found for scoring.')
        return pd.DataFrame()

    # construct score
    score = pd.Series(0.0, index=df.index)
    for fname, series in feature_series.items():
        weight = w.get(fname, 0.0)
        score = score + series.fillna(0) * weight

    result = df.copy()
    result['score'] = score
    result['used_features'] = ','.join([f"{k}:{v}" for k, v in used_features.items()])
    return result.sort_values('score', ascending=False)


def analyze_news_sentiment(news_texts: pd.Series) -> float:
    """Return average sentiment score for a series of texts (compound score between -1 and 1).

    Uses VADER if available; otherwise returns 0.
    """
    if news_texts is None or len(news_texts) == 0:
        return 0.0
    if not _HAS_VADER:
        logging.warning('vaderSentiment not available; news sentiment will be ignored.')
        return 0.0
    analyzer = SentimentIntensityAnalyzer()
    scores = []
    for t in news_texts.dropna().astype(str):
        try:
            vs = analyzer.polarity_scores(t)
            scores.append(vs.get('compound', 0.0))
        except Exception:
            continue
    if not scores:
        return 0.0
    return float(np.mean(scores))


def integrate_news(df: pd.DataFrame, news_df: pd.DataFrame, news_code_col: str = 'code', news_text_col: str = 'text', weight: float = 0.1) -> pd.DataFrame:
    """Integrate news sentiment into scores.

    news_df: DataFrame with columns for `news_code_col` and `news_text_col`.
    The function computes average sentiment per code and adjusts score by (sentiment * weight).
    """
    if df is None or df.empty:
        return df
    if news_df is None or news_df.empty:
        return df

    # compute sentiment per code
    sentiments = {}
    for code, group in news_df.groupby(news_code_col):
        sentiments[code] = analyze_news_sentiment(group[news_text_col])

    df = df.copy()
    df['news_sentiment'] = df['code'].map(sentiments).fillna(0.0)
    df['score'] = df['score'] + df['news_sentiment'] * weight
    return df.sort_values('score', ascending=False)


def recommend(date: Optional[str] = None, top_n: int = 50, weights: Optional[Dict[str, float]] = None,
              news_df: Optional[pd.DataFrame] = None, outdir: Optional[str] = None) -> pd.DataFrame:
    """Run end-to-end recommendation for a date and return ranked DataFrame.

    If outdir is provided, export results to `outdir/<timestamp>/recommend_<timestamp>.xlsx` (xlsx if possible, else CSVs).
    """
    df = build_feature_table(date)
    if df is None or df.empty:
        logging.info('No data available to recommend.')
        return pd.DataFrame()

    scored = compute_scores(df, weights=weights)
    if scored is None or scored.empty:
        logging.info('Scoring produced no results.')
        return pd.DataFrame()

    if news_df is not None:
        scored = integrate_news(scored, news_df, weight=0.1)

    ts = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    if outdir is None:
        outdir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'export')
    folder = os.path.join(outdir, ts)
    ensure_dir(folder)

    try:
        filename = os.path.join(folder, f'recommend_{ts}.xlsx')
        with pd.ExcelWriter(filename, engine='openpyxl') as writer:
            scored.head(top_n).to_excel(writer, sheet_name='recommend', index=False)
        logging.info(f'Recommendations written to {filename}')
    except Exception as e:
        logging.error(f'Failed writing xlsx recommendations: {e}. Falling back to CSV.')
        try:
            csv_path = os.path.join(folder, f'recommend_{ts}.csv')
            scored.head(top_n).to_csv(csv_path, index=False)
            logging.info(f'Recommendations written to {csv_path}')
        except Exception as e2:
            logging.error(f'Failed writing fallback CSV recommendations: {e2}')

    return scored.head(top_n)


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    # example run: recommend today's data
    today = datetime.datetime.now().date().isoformat()
    rec = recommend(date=today, top_n=100)
    print(rec.head(10))
