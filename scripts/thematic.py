"""Thematic Flow engine: map a catalyst to its value chain and check
which links are actually moving (money confirming the narrative).

Run: python3 scripts/thematic.py              # list available themes
     python3 scripts/thematic.py ai_capex     # map one theme
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import load_yaml, fetch_close, ret_over, fnum


def main():
    uni = load_yaml("universe.yaml")
    themes = uni.get("themes", {})
    key = sys.argv[1] if len(sys.argv) > 1 else None

    if not key or key not in themes:
        print("Available themes (pass one as an argument):\n")
        for k, t in themes.items():
            print(f"  {k:<14} {t['name']}")
        print("\nFor a NEW catalyst not listed, reason out the value chain yourself,")
        print("then offer to add it to data/universe.yaml so it becomes reusable.")
        return

    theme = themes[key]
    chain = theme["chain"]
    all_tk = [t for grp in chain.values() for t in grp]
    close = fetch_close(all_tk, period="3mo")
    r5, r21 = ret_over(close, 5), ret_over(close, 21)

    print("=" * 64)
    print(f"  THEMATIC FLOW — {theme['name']}")
    print("=" * 64)
    if theme.get("note"):
        print(f"  {theme['note']}\n")
    print(f"  {'TICKER':<8}{'5d':>8}{'1m':>8}   momentum")
    for layer, tks in chain.items():
        pretty = layer.split("_", 1)[-1].replace("_", " ").title()
        print(f"\n  [{pretty}]")
        for tk in tks:
            if tk not in close.columns:
                print(f"  {tk:<8}{'   n/a':>8}"); continue
            m21 = r21.get(tk, float("nan"))
            tag = "moving" if (m21 == m21 and m21 > 3) else \
                  "early/flat" if (m21 == m21 and abs(m21) <= 3) else \
                  "fading" if m21 == m21 else ""
            print(f"  {tk:<8}{fnum(r5.get(tk)):>8}{fnum(m21):>8}   {tag}")
    print("\n  " + "-" * 60)
    print("  Read: 'moving' links = money already flowing (narrative confirming).")
    print("        'early/flat' = not yet priced in — where the non-obvious edge is.")
    print("  Reminder: a theme is a thesis, not a guarantee. Verify before acting.")
    print("=" * 64)


if __name__ == "__main__":
    main()
