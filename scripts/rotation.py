"""Market Pulse engine: rank sectors + thematic baskets by relative
strength vs the benchmark, with volatility and RSI, to show where money
is rotating IN vs OUT and what is 'in play' (volatile) right now.

Run: python3 scripts/rotation.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import load_yaml, fetch_close, ret_over, rsi, ann_vol, fnum


def main():
    uni = load_yaml("universe.yaml")
    bench = uni["benchmark"]
    groups = {**uni["sector_etfs"], **uni.get("thematic_etfs", {})}

    tickers = [bench] + list(groups.values())
    close = fetch_close(tickers, period="6mo")

    r5, r21, r63 = ret_over(close, 5), ret_over(close, 21), ret_over(close, 63)
    vol, rs14 = ann_vol(close, 20), rsi(close)
    b5, b21, b63 = r5[bench], r21[bench], r63[bench]

    rows = []
    for label, tk in groups.items():
        if tk not in close.columns:
            continue
        rs21 = r21[tk] - b21
        rs63 = r63[tk] - b63
        score = 0.6 * rs21 + 0.4 * rs63  # composite relative-strength score
        rows.append((label, tk, r5[tk], r21[tk], rs21, rs63, score, vol[tk], rs14[tk]))

    rows.sort(key=lambda x: (x[6] if x[6] == x[6] else -999), reverse=True)
    med_vol = sorted(v[7] for v in rows if v[7] == v[7])[len(rows) // 2]

    print("=" * 78)
    print(f"  MARKET PULSE — sector & thematic rotation vs {bench}")
    print(f"  prices: yfinance, ~15-min delayed / EOD (free tier)")
    print("=" * 78)
    print(f"  {bench} benchmark:  5d {b5:+.1f}%   1m {b21:+.1f}%   3m {b63:+.1f}%\n")
    print(f"  {'GROUP':<18}{'ETF':<6}{'5d':>7}{'1m':>7}{'RS_1m':>8}{'RS_3m':>8}"
          f"{'SCORE':>8}{'VOL':>7}{'RSI':>6}  FLAG")
    print("  " + "-" * 74)
    for label, tk, x5, x21, rs21, rs63, score, v, ri in rows:
        flag = []
        if score > 0:
            flag.append("IN" if score < 3 else "IN++")
        elif score < 0:
            flag.append("OUT" if score > -3 else "OUT--")
        if v == v and v > med_vol and score > 0:
            flag.append("inPLAY")
        if ri == ri and ri > 75:
            flag.append("extended")
        elif ri == ri and ri < 30:
            flag.append("oversold")
        print(f"  {label:<18}{tk:<6}{fnum(x5)}{fnum(x21)}{fnum(rs21)}{fnum(rs63)}"
              f"{fnum(score)}{fnum(v,pct=False)}{fnum(ri,w=6,pct=False)}  {' '.join(flag)}")

    print("  " + "-" * 74)
    print("  Read: SCORE>0 = money rotating IN (leaders at top), <0 = OUT.")
    print("        inPLAY = above-median volatility + positive = where the action is.")
    print("        RSI>75 extended (pullback risk), <30 oversold. VOL = annualized %.")
    print("=" * 78)


if __name__ == "__main__":
    main()
