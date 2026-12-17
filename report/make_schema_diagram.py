#!/usr/bin/env python3
"""Render db/schema.dbml as an entity relationship diagram for the report.

    python report/make_schema_diagram.py

Under the hood: regular expressions read each `Table` block out of the DBML file and collect its
column names, types, primary keys and `ref: >` foreign keys. The script writes those out as a
Graphviz graph (one HTML-style box per table, one edge per foreign key, running from the foreign
key column to the column it references), then calls the `dot` program to lay it out and save
report/figures/00-schema.png. Needs Graphviz installed. Edit the DBML and rerun to update it.
"""
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
src = (ROOT / "db/schema.dbml").read_text()
tables = re.findall(r"^Table (\w+) \[headercolor: (#\w+)\] \{(.*?)^\}", src, re.S | re.M)

out = ['digraph schema {', 'rankdir=LR; nodesep=0.45; ranksep=1.1; pad=0.25; bgcolor=white;',
       'node [shape=plain fontname="Helvetica"];',
       'edge [color="#8a8a8a" arrowsize=0.6 penwidth=0.9];']
edges = []
for name, color, body in tables:
    body = re.sub(r"Note: '''.*?'''", "", body, flags=re.S)
    composite = set()
    for cols in re.findall(r"\(([^)]+)\) \[pk\]", body):
        composite |= {c.strip() for c in cols.split(",")}
    rows = [f'<TR><TD COLSPAN="2" BGCOLOR="{color}" CELLPADDING="6"><FONT COLOR="white"><B>{name}</B></FONT></TD></TR>']
    for line in body.splitlines():
        m = re.match(r"^  (\w+)\s+([a-z]\w*(?:\([\d,]+\))?)(?:\s+\[(.*)\])?\s*$", line)
        if not m:
            continue
        col, typ, attrs = m[1], m[2], m[3] or ""
        ref = re.search(r"ref: > (\w+)\.(\w+)", attrs)
        pk = col in composite or re.search(r"(^|, *)pk\b", attrs)
        tag = " (PK, FK)" if pk and ref else " (PK)" if pk else " (FK)" if ref else ""
        label = f"<B>{col}</B>{tag}" if pk else f"{col}{tag}"
        rows.append(f'<TR><TD ALIGN="LEFT" PORT="{col}">{label}</TD>'
                    f'<TD ALIGN="LEFT" PORT="{col}_r"><FONT COLOR="#666666">{typ}</FONT></TD></TR>')
        if ref:
            edges.append(f'{name}:{col}_r:e -> {ref[1]}:{ref[2]}:w;')
    out.append(f'{name} [label=<<TABLE BORDER="0" CELLBORDER="1" CELLSPACING="0" CELLPADDING="4" COLOR="#d0d0d0">{"".join(rows)}</TABLE>>];')
out += edges + ["}"]

dest = ROOT / "report/figures/00-schema.png"
subprocess.run(["dot", "-Tpng", "-Gdpi=160", "-o", str(dest)], input="\n".join(out), text=True, check=True)
print(f"{len(tables)} tables, {len(edges)} foreign keys -> {dest}")
