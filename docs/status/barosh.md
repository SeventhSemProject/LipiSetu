# Barosh: status

**Last updated:** 30 December 2026

## Done

- `docs/research/papers.csv`: 67 verified sources, plus 4 marked UNVERIFIED that we do not use
- `docs/research/references.bib`: 67 entries, made from the CSV by `make_bib.py`
- `docs/research/gap_report.md` and `gap_report.pdf`: version 1, with 6 ranked gaps linked to RQ1–RQ4
- `docs/research/build_pdf.sh`: builds the PDF and stops if any letter is missing
- `docs/research/watchlist.md`: first check on 30 December
- `docs/research/error_taxonomy.md`: draft guide for RQ4
- Pull request: #7 (waiting for a person to review and merge)
- Notes for teammates: #8 (Bishesh, datasets), #9 (Shova, baselines), #10 (Manish, Method A)

## Main findings for the team

1. A paper from 15 December already measures Romanized queries in Hindi, Tamil and Telugu (arXiv 2612.23682). We must cite it and not claim to be first.
2. A small public Nepali test with Romanized queries exists: 68 questions, 88 documents. Good neural models score almost 1.0 on it, so the gap for neural models may be smaller than we expect.
3. Turning every word into Devanagari made search much worse in that paper. English words should be left alone.
4. We found no licence for the LipiMix or NepaliXlit repositories.

## In progress

- Daily check for new papers, until 14 January

## Blocked

- Nothing

## Next

- Update the report if a relevant paper appears
- Help Shova with RQ4 once there are failed queries to label
- 12–14 January: related work and limitations for the final report

## Needs a person

1. **Read the gap report** and check that you agree with the order of the gaps.
2. **Check the Nepali examples** in `error_taxonomy.md`. A Nepali speaker must do this.
3. **Ask the LipiMix and NepaliXlit authors for a licence.** Until then, use IndicXlit (MIT).
4. **Choose a venue.** CHiPSAL direct submission closes on 15 January, the same day as our own deadline. Later options are SIGIR short papers (abstract 30 January, paper 4 February) and CHiPSAL through ARR (15 February).
5. **Decide whether to contact Praveen Acharya and Bal Krishna Bal**, who proposed a Nepali search benchmark at SIGIR 2026.
