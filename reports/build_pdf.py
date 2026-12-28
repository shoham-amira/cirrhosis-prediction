"""Render reports/report.md to PDF with a locally installed Chrome or Edge.

    python reports/build_pdf.py
"""

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import markdown

FOLDER = Path(__file__).resolve().parent
CANDIDATES = [
    "google-chrome", "chromium", "chromium-browser", "chrome", "msedge",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
]
STYLE = """
@page { size: A4; margin: 20mm 18mm; }
body { font: 10.5pt/1.45 Georgia, serif; color: #191919; }
h1 { font-size: 19pt; line-height: 1.2; } h2 { font-size: 14pt; margin-top: 1.5em; }
h3 { font-size: 11.5pt; } h1, h2, h3 { font-family: Arial, sans-serif; break-after: avoid; }
table { border-collapse: collapse; width: 100%; font: 8.5pt/1.35 Arial, sans-serif; margin: 1em 0; }
th, td { padding: 4px 6px; border-bottom: 1px solid #ddd; text-align: left; vertical-align: top; }
th { border-bottom: 1.5px solid #191919; } tr { break-inside: avoid; }
img { display: block; max-width: 100%; max-height: 105mm; margin: 0.6em auto; }
p:has(img) { break-inside: avoid; break-after: avoid; }
p:has(+ table) { break-after: avoid; } thead { break-after: avoid; }
"""


def main():
    browser = next((p for p in map(shutil.which, CANDIDATES) if p), None)
    if browser is None:
        sys.exit("Chrome, Chromium or Edge is required to build the PDF.")
    body = markdown.markdown((FOLDER / "report.md").read_text(encoding="utf-8"), extensions=["tables"])
    page = FOLDER / "report.tmp.html"  # beside report.md so image paths resolve
    page.write_text(
        f'<!doctype html><html lang="en"><meta charset="utf-8"><title>Mortality in primary '
        f"biliary cholangitis</title><style>{STYLE}</style><body>{body}</body></html>",
        encoding="utf-8",
    )
    output = FOLDER / "report.pdf"
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
            subprocess.run(
                [browser, "--headless", "--disable-gpu", f"--user-data-dir={profile}",
                 "--no-pdf-header-footer", f"--print-to-pdf={output}", page.as_uri()],
                check=True, capture_output=True, timeout=60,
            )
    finally:
        page.unlink()
    print(output)


if __name__ == "__main__":
    main()
