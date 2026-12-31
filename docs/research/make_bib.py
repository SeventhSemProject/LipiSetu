"""Write references.bib from papers.csv. Rows marked UNVERIFIED are left out."""

import csv
import re
from pathlib import Path

HERE = Path(__file__).parent


def tex(s):
    return re.sub(r"([&%#_$])", r"\\\1", s)


out = []
with open(HERE / "papers.csv", encoding="utf-8", newline="") as f:
    for r in csv.DictReader(f):
        if "UNVERIFIED" in r["notes"]:
            continue
        model_card = "account)" in r["authors"]
        names = r["authors"].split("; ")
        author = "{" + names[0].split(" (")[0] + "}" if model_card else " and ".join(names)
        arxiv = re.search(r"arXiv:([\d.]+)", r["doi_or_arxiv"])
        doi = re.search(r"10\.\d{4,}/\S+", r["doi_or_arxiv"])
        fields = {
            "title": "{" + tex(r["title"]) + "}",
            "author": tex(author),
            "year": r["year"],
            "howpublished": tex(r["venue"]),
            "url": r["url"],
        }
        if arxiv:
            fields.update(eprint=arxiv[1], archiveprefix="arXiv")
        if doi:
            fields["doi"] = doi[0]
        body = ",\n".join(f"  {k} = {{{v}}}" for k, v in fields.items())
        out.append(f"@misc{{{r['id']},\n{body}\n}}\n")

(HERE / "references.bib").write_text("\n".join(out), encoding="utf-8")
print(len(out), "entries")
