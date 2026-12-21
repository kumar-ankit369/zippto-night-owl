"""Execute the 12-question SQL file and print results (used by run_answers.py)."""
import re, os, json
import duckdb
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)


def parse_blocks(path):
    text = open(path, encoding="utf-8").read()
    blocks = []
    for m in re.finditer(r"^-- @(Q\w+|\w+)\s*\|\s*(.*)$", text, flags=re.M):
        qid, question = m.group(1), m.group(2).strip()
        start = m.end()
        nxt = re.search(r"^-- @", text[start:], flags=re.M)
        sql = text[start:start + nxt.start()] if nxt else text[start:]
        sql = sql.strip().rstrip(";").strip()
        blocks.append(dict(id=qid, question=question, sql=sql))
    return blocks


if __name__ == "__main__":
    con = duckdb.connect("data/processed/zippto.duckdb", read_only=True)
    for p in ["sql/03_twelve_questions.sql"]:
        for b in parse_blocks(p):
            try:
                df = con.execute(b["sql"]).fetchdf()
                print("\n=== @%s | %s" % (b["id"], b["question"]))
                print(df.round(3).to_string(index=False))
            except Exception as e:
                print("\n!!! @%s FAILED: %s" % (b["id"], e))
