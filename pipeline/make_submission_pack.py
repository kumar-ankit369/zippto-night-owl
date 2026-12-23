"""Bundle the full report and the 1-page CFO memo into one submission PDF (25 pages)."""
import os
import shutil

import pymupdf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)

OUT = "report/Zippto_Night_Owl_Report_and_CFO_Memo.pdf"
src = pymupdf.open("report/Zippto_Night_Owl_Report.pdf")
memo = pymupdf.open("report/CFO_Memo_1page.pdf")

assert len(src) == 24, f"expected 24-page report, got {len(src)}"
assert len(memo) == 1, f"expected 1-page memo, got {len(memo)}"

doc = pymupdf.open()
doc.insert_pdf(src)
doc.insert_pdf(memo)
doc.set_metadata({
    "title": "Zippto Night Owl — Full Report and CFO Memo",
    "author": "Ankit Kumar",
    "subject": "Are late-night orders making or losing money? 24-page report + 1-page CFO memo",
    "keywords": "Zippto Night Owl, unit economics, free delivery experiment, SQL, DuckDB",
})
doc.save(OUT, garbage=4, deflate=True)
doc.close()
src.close()
memo.close()

check = pymupdf.open(OUT)
assert len(check) == 25, f"expected 25 pages, got {len(check)}"
assert "Stop giving away the night" in check[24].get_text(), "page 25 is not the CFO memo"
check.close()

os.makedirs("docs/report", exist_ok=True)
shutil.copyfile(OUT, os.path.join("docs/report", os.path.basename(OUT)))
print("wrote", OUT, os.path.getsize(OUT), "bytes, 25 pages (24-page report + 1-page memo)")
