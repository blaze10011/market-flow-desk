#!/usr/bin/env python3
"""
Convert the daily stock-brief markdown to Word and email it.
Reuses the same Gmail app-password used by the world-briefing routine.

Usage:  python3 scripts/send_stock_brief.py [YYYY-MM-DD]   (defaults to today)
"""
import os, re, sys, smtplib
from datetime import date
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email.mime.text import MIMEText
from email import encoders
from docx import Document
from docx.shared import Pt, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH

BRIEF_DIR = os.environ.get("BRIEF_DIR", os.path.join(os.path.dirname(__file__), "..", "reports", "briefs"))
PW_FILE = os.environ.get("GMAIL_APP_PASSWORD_FILE", "")  # path to a file containing a Gmail app password
EMAIL = os.environ.get("BRIEF_EMAIL", "")


def color(run, hx):
    run.font.color.rgb = RGBColor(int(hx[0:2],16), int(hx[2:4],16), int(hx[4:6],16))


def inline(p, text):
    for part in re.split(r"(\*\*[^*]+\*\*)", text):
        r = p.add_run(part[2:-2] if part.startswith("**") and part.endswith("**") else part)
        if part.startswith("**") and part.endswith("**"): r.bold = True


def md_to_docx(md, out):
    doc = Document()
    for s in doc.sections:
        s.top_margin = s.bottom_margin = Inches(1); s.left_margin = s.right_margin = Inches(1.1)
    for line in open(md, encoding="utf-8"):
        line = line.rstrip()
        if line.startswith("# "):
            p = doc.add_paragraph(); r = p.add_run(line[2:]); r.bold = True; r.font.size = Pt(20)
            color(r, "1a1a2e"); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif line.startswith("## "):
            p = doc.add_paragraph(); r = p.add_run(line[3:]); r.bold = True; r.font.size = Pt(15)
            color(r, "16213e"); p.paragraph_format.space_before = Pt(14)
        elif line.startswith("### "):
            p = doc.add_paragraph(); r = p.add_run(line[4:]); r.bold = True; r.font.size = Pt(12.5)
            color(r, "0f3460"); p.paragraph_format.space_before = Pt(9)
        elif line.startswith("> "):
            p = doc.add_paragraph(); r = p.add_run(line[2:]); r.italic = True; r.font.size = Pt(10)
            color(r, "555555")
        elif line.startswith("---"):
            doc.add_paragraph("_" * 60).paragraph_format.space_after = Pt(6)
        elif line.startswith("- ") or line.startswith("* "):
            inline(doc.add_paragraph(style="List Bullet"), line[2:])
        elif line == "":
            pass
        else:
            inline(doc.add_paragraph(), line)
    doc.save(out)


def send(docx_path, d):
    with open(PW_FILE) as f: pw = f.read().strip()
    msg = MIMEMultipart()
    msg["From"] = msg["To"] = EMAIL
    msg["Subject"] = f"📈 Morning Stock Brief — {d}"
    msg.attach(MIMEText(
        f"Hi,\n\nYour morning stock brief for {d} is attached.\n\n"
        "Analyzes the overnight US session: your 10 positions + watchlist names in play —\n"
        "basket (sector) read, signal scan (divergence/ADX/rel-strength/MFI/earnings-gap),\n"
        "news that concerns you, and short-term (1-3d) & long-term (14-20d) leans.\n\n"
        "Decision support, not financial advice. Data is final EOD for the overnight session.\n\n— Stock Brief Bot", "plain"))
    with open(docx_path, "rb") as f:
        part = MIMEBase("application", "octet-stream"); part.set_payload(f.read())
    encoders.encode_base64(part)
    part.add_header("Content-Disposition", f'attachment; filename="{os.path.basename(docx_path)}"')
    msg.attach(part)
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as srv:
        srv.login(EMAIL, pw); srv.sendmail(EMAIL, EMAIL, msg.as_string())
    print("Email sent to", EMAIL)


if __name__ == "__main__":
    d = sys.argv[1] if len(sys.argv) > 1 else date.today().strftime("%Y-%m-%d")
    md = os.path.join(BRIEF_DIR, f"stock-brief-{d}.md")
    if not os.path.exists(md):
        print("ERROR: brief not found:", md); sys.exit(1)
    docx = os.path.join(BRIEF_DIR, f"stock-brief-{d}.docx")
    md_to_docx(md, docx); print("Word saved:", docx)
    send(docx, d); print("Done.")
