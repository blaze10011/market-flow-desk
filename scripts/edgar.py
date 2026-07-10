#!/usr/bin/env python3
"""
SEC EDGAR Filings Radar — the primary source, before the news writes it up.

Yahoo headlines are second-hand; filings are where company news actually
lands first. This engine pulls each name's recent SEC filings straight from
EDGAR's official (free) API:
  - 8-K   material events, annotated by item (2.02 earnings, 5.02 officer
          change, 4.02 restatement, 1.05 cyber incident, ...)
  - 4     insider transactions, parsed for open-market BUYs vs SALEs
          (grants/withholding are labeled as routine comp noise)
  - plus 10-K/Q, 13D/G stakes, offerings, and other forms in the window.

SEC asks for a declared User-Agent and ≤10 req/s; both respected below.

Usage:
  python3 scripts/edgar.py                  # all 10 traded names, last 3 days
  python3 scripts/edgar.py MU INTC --days 7
"""
import os
import json
import sys
import time
import warnings
import xml.etree.ElementTree as ET
from datetime import date, timedelta
from pathlib import Path

warnings.filterwarnings("ignore")
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import DATA, TRADED

UA = {"User-Agent": os.environ.get("EDGAR_USER_AGENT", "market-flow-desk your-email@example.com")}  # SEC requires a UA with contact info
CIK_CACHE = DATA / "cik_map.json"
MAX_FORM4_FETCH = 12          # detail-parse at most this many Form 4s per run

FORM_LABELS = {
    "8-K": "MATERIAL EVENT", "4": "insider transaction", "3": "new insider",
    "5": "annual insider summary", "10-Q": "quarterly report", "10-K": "annual report",
    "144": "notice of intent to sell", "SC 13D": "activist stake >5%",
    "SC 13G": "passive stake >5%", "SC 13G/A": "passive stake update",
    "S-8": "employee-stock registration", "424B5": "share offering (dilution)",
    "S-3": "shelf registration (future dilution)", "S-3ASR": "shelf registration (future dilution)",
    "DEF 14A": "proxy statement",
    "SCHEDULE 13G": "passive stake >5%", "SCHEDULE 13G/A": "passive stake update",
    "SCHEDULE 13D": "activist stake >5%", "SCHEDULE 13D/A": "activist stake update",
}

ITEM_8K = {
    "1.01": "entered material agreement", "1.02": "terminated material agreement",
    "1.05": "material CYBERSECURITY incident", "2.01": "completed acquisition/disposition",
    "2.02": "results of operations (earnings)", "2.05": "exit/restructuring costs",
    "2.06": "material impairment", "3.01": "listing non-compliance notice",
    "4.02": "NON-RELIANCE on past financials (restatement)",
    "5.02": "officer/director departure or appointment",
    "5.03": "articles/bylaws amendment", "5.07": "shareholder vote results",
    "7.01": "Reg FD disclosure", "8.01": "other events",
    "9.01": "exhibits", "3.03": "modification to shareholder rights",
}


def _get(url):
    r = requests.get(url, headers=UA, timeout=20)
    r.raise_for_status()
    time.sleep(0.15)          # stay far under SEC's 10 req/s ceiling
    return r


def cik_map(tickers):
    if CIK_CACHE.exists():
        cached = json.loads(CIK_CACHE.read_text())
        if all(t in cached for t in tickers):
            return cached
    raw = _get("https://www.sec.gov/files/company_tickers.json").json()
    m = {row["ticker"].upper(): f"{row['cik_str']:010d}" for row in raw.values()}
    CIK_CACHE.write_text(json.dumps(m))
    return m


def parse_form4(cik, accn, primary_doc):
    """One-line summary of a Form 4: who, and net open-market buy/sale."""
    doc = primary_doc.split("/")[-1]
    url = (f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/"
           f"{accn.replace('-', '')}/{doc}")
    root = ET.fromstring(_get(url).content)

    owner = root.findtext(".//reportingOwner/reportingOwnerId/rptOwnerName") or "insider"
    title = (root.findtext(".//reportingOwnerRelationship/officerTitle")
             or ("director" if root.findtext(".//reportingOwnerRelationship/isDirector") == "1" else ""))
    who = f"{owner.title()}{f' ({title})' if title else ''}"

    bought = sold = routine = 0.0
    for txn in root.iter("nonDerivativeTransaction"):
        code = txn.findtext(".//transactionCoding/transactionCode") or "?"
        shares = float(txn.findtext(".//transactionAmounts/transactionShares/value") or 0)
        if code == "P":
            bought += shares
        elif code == "S":
            sold += shares
        else:
            routine += shares

    parts = []
    if bought:
        parts.append(f"open-market BUY {bought:,.0f} sh")
    if sold:
        parts.append(f"open-market SALE {sold:,.0f} sh")
    if not parts:
        parts.append("routine comp activity (grant/exercise/withholding only)")
    return f"{who}: " + " · ".join(parts)


def analyze(ticker, cik, cutoff, form4_budget):
    sub = _get(f"https://data.sec.gov/submissions/CIK{cik}.json").json()
    rec = sub.get("filings", {}).get("recent", {})
    rows = list(zip(rec.get("form", []), rec.get("filingDate", []),
                    rec.get("accessionNumber", []), rec.get("primaryDocument", []),
                    rec.get("items", [""] * len(rec.get("form", [])))))
    fresh = [r for r in rows if r[1] >= cutoff.isoformat()][:10]

    if not fresh:
        print(f"\n  {ticker:5s}  no filings since {cutoff}")
        return form4_budget

    print(f"\n  {ticker:5s}  {len(fresh)} filing(s) since {cutoff}")
    for form, fdate, accn, doc, items in fresh:
        label = FORM_LABELS.get(form, "" if form.startswith("SCHEDULE") else form)
        note = ""
        if form == "8-K" and items:
            decoded = [ITEM_8K.get(i.strip(), i.strip()) for i in items.split(",")]
            note = " — " + "; ".join(decoded)
        elif form == "4":
            if form4_budget > 0:
                try:
                    note = " — " + parse_form4(cik, accn, doc)
                    form4_budget -= 1
                except Exception:
                    note = " — (detail parse failed; see filing)"
            else:
                note = " — (not parsed — per-run detail budget spent; rerun with just this ticker)"
        link = (f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/"
                f"{accn.replace('-', '')}/{doc.split('/')[-1]}") if doc else ""
        print(f"        {fdate}  {form:8s} {label}{note}")
        if link:
            print(f"                  {link}")
    return form4_budget


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("tickers", nargs="*")
    ap.add_argument("--days", type=int, default=3)
    ns = ap.parse_args()
    tickers = [t.upper() for t in ns.tickers] or TRADED
    cutoff = date.today() - timedelta(days=ns.days)

    print("=" * 70)
    print(f"  SEC EDGAR FILINGS RADAR — official primary source   since {cutoff}")
    print("  8-K = material event · Form 4 = insider trade (BUY/SALE vs routine)")
    print("  Free SEC API, ~real-time. Decision support, NOT advice.")
    print("=" * 70)

    try:
        m = cik_map(tickers)
    except Exception as e:
        print(f"\n  EDGAR unreachable ({type(e).__name__}) — no filings data this run.")
        sys.exit(1)

    budget = MAX_FORM4_FETCH
    for t in tickers:
        cik = m.get(t)
        if not cik:
            print(f"\n  {t:5s}  not found in SEC ticker map")
            continue
        try:
            budget = analyze(t, cik, cutoff, budget)
        except Exception as e:
            print(f"\n  {t:5s}  fetch failed ({type(e).__name__}) — skipped")
    print()
