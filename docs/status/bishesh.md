# Status: Bishesh (data)

## 30 December 2026

**Done**
- Nepali Wikipedia dump of 1 December 2026 downloaded and checked.
- Full corpus: 44,487 passages from 20,580 articles.
- 500-passage sample in `data/samples/passages.jsonl`, valid against contracts v0.

**In progress**
- Public Romanized spelling data, romanization, noise generator.

**Blocked**
- Reddit data: no API access yet. Continuing with public datasets.

**Needs a person**
- Nothing yet.

**How to rebuild the corpus**
```bash
scripts/data/download_wiki.sh
uv run python scripts/data/extract_wiki.py      # 20 s
uv run python scripts/data/build_passages.py    # 5 s
uv run python scripts/data/sample_passages.py
```
