# Status: Shova (retrieval, answers, evaluation)

## 31 December 2026

**Done**
- BM25 with three kinds of terms, e5-small search with saved vectors, and rank fusion. The engine
  loads them with `load_retrievers()`. Methods are switched in `configs/retrieval.yaml`.
- Method A works on all 44,490 passages.
- Nepali answers with citations through any OpenAI-style server, with a sentence from the top
  passage as the fallback. Off by default.
- Leakage check. The training pairs had 406 leaks, all from our own development set.
  `--clean` removes them.
- Development set (200 questions, synthetic), metrics, significance tests, and tables E1–E4.
- Method B training script and Kaggle notebook. Tested only on a CPU with 32 pairs.
- Search takes at most 66 ms on all passages, CPU only.
- 20 answers each from Gemma 4 E2B and Qwen3-4B, with a blank scoring sheet.
- Error analysis sheet for RQ4, ready for the labels.
- `docs/eval/RESULTS.md` and `docs/eval/MODEL_CARD.md`.

**Main findings (development set, not the benchmark)**
- Romanized queries almost stop BM25 and e5-small: nDCG@10 is about 0.04.
- Method A with 4-character pieces reaches 0.61 on noisy Romanized queries, and 0.69 on Devanagari.
- Fusing A with e5-small on the typed query makes it worse (0.42). With the transliterated query
  it is better (0.68), so the demo uses that until Method B exists.
- Gemma 4 E2B answers in 3.4 s (median) on our CPU, and Qwen3-4B in 53 s. The limit is 15 s.
  Nobody has checked the quality of the answers yet.

**Waiting for a merge:** pull request 20.

**Blocked**
- E1–E5: need the human queries, then judgements (8–10 January).
- Method B results: need a person to run the notebook.

**Needs a person**
1. **Run the Method B notebook** on Kaggle around 6 January: `notebooks/train_method_b_kaggle.ipynb`.
   Steps are at the top. This PC also has an RTX 3080 Ti. If you want to train here, decide that
   as a team, because `CLAUDE.md` says Kaggle or Colab.
2. **Decide how the final demo makes answers.** Gemma 4 E2B is the only one tested
   that is fast enough without a GPU, so I suggest it if the scores are good. The demo also needs a
   llama.cpp server next to the backend.
3. **Two people score the generator answers** by 9 January. It can start now: copy
   `results/bakeoff/sheet.tsv` to `sheet_<initials>.tsv` and fill in the last three columns with
   1 to 3. Do not open `key.json` before both are finished.
4. **Gemma 3 4B** needs someone to accept its terms on Hugging Face. Skip it if you choose Gemma 4.
5. **A Nepali speaker:** check the prompt in `lipisetu/rag/prompt.py` and the word endings in
   `lipisetu/retrieval/analyzers.py`.
6. **Keep about 50 of the draft needs that are not chosen** for choosing settings. Our
   development questions are machine-translated, and real ones would be better.

**Requests to teammates**
- Manish: issue 18 (pipeline steps, architecture document)
- Bhawana: issue 19 (real search in the demo)

**Next**
- Measure search speed in the full demo with Docker, once Bhawana's pull request is merged.
- Run every system on the benchmark queries and make the judging pools (8 January).
- Sheet of failed queries for the error analysis (E5).
