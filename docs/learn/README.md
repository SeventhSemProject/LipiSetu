# Learn LipiSetu

The ideas behind each part of the project, in simple words and with small examples. Everyone reads this page, then
the page for their own part.

| Page | Topics |
|---|---|
| [Barosh](barosh.md) | Research gap, benchmark, typing by people and by machine, consent, why searches fail |
| [Bhawana](bhawana.md) | Frontend, backend and API, one search step by step, database, test set, judging, kappa |
| [Shova](shova.md) | Idea, gap and purpose, embeddings, fine-tuning, leakage, joining lists, nDCG, statistics |
| [Manish](manish.md) | Cleaning text, script of each word, transliteration, BM25, 4-letter pieces, RAG |
| [Bishesh](bishesh.md) | Architecture, engine, contracts, passages, spelling noise, Docker and CI |

## The parts

| Box | Part | Responsible |
|---|---|---|
| 1 | Website | Bhawana |
| 2 | Word reader | Manish |
| 3 | Keyword search | Manish |
| 4 | Meaning search | Shova |
| 5 | Join the lists | Shova |
| 6 | Answer | Manish |
| 7 | Wikipedia passages | Bishesh |
| 8 | Engine, which connects every step | Bishesh |
| 9 | Research | Barosh, Shova |
| 10 | Public form | Barosh |
| 11 | Test set | Bhawana |
| 12 | Scoring | Shova |
| 13 | Why it failed | Barosh |

Boxes 1 to 8 are the search website. Boxes 9 to 13 test it fairly.

Bishesh builds the architecture. On top of it, Manish and Shova, the main RAG engineers, build the RAG system.
Barosh works closely with Manish.
Barosh and Shova study the research gap together. Shova also proposed the
idea and the purpose of the project.

## The script gap

**Information retrieval** means finding the right text in a big collection. It fails when the question and the text
use different letters. How much worse it gets is the **script gap**.

Example with invented numbers: the score is 0.70 with Devanagari questions and 0.10 with the same questions in Roman.

- **Gap** = 0.70 − 0.10 = 0.60. With a fix, Roman reaches 0.55.
- **Recovery** = (0.55 − 0.10) ÷ 0.60 = 0.75. The fix got back 75% of what was lost.

## Research questions

|  | Question | How we answer it |
|---|---|---|
| 1 | How much worse is search with Roman and mixed questions? | Compare scores for the same needs in each form |
| 2 | Is machine-made Roman typing a fair replacement for real people? | Compare scores with people’s and machine’s typing |
| 3 | Which fix works best: A, B or C? Does it hurt Devanagari search? | Test all three on the same questions |
| 4 | Which spelling habits cause the remaining failures? | Label the failed searches |

## The three fixes

|  | Idea | Strong side | Weak side |
|---|---|---|---|
| **A** | Change the question to Devanagari, then keyword search | Good with exact words and names | Fails if the change is wrong |
| **B** | Train the meaning model on both scripts | No change of letters needed | Needs training. May get worse at Devanagari |
| **C** | Join the lists of A and B | One can find what the other misses | A bad list can pull the result down |

A **baseline** is the simple method that you compare with. Ours are plain BM25 and the ready-made meaning model.

## Ready-made and our own

| Made by others | Our own work |
|---|---|
| IndicXlit, which changes Roman to Devanagari | Cleaning rules, word tagger, list of small words, re-ordering of guesses |
| multilingual-e5-small, the meaning model | Training pairs in both scripts, and Method B (not trained yet) |
| The BM25 and RRF formulas | The choice of settings for Nepali |
| Nepali Wikipedia and public word lists | The 44,490 cleaned passages, and spelling rules counted from real comments |
| The nDCG, kappa and statistics formulas | The test set typed and marked by people, and the fair comparison |

We did not make a new search algorithm. The new part is the test and the comparison for Nepali.

**Results:** there are none yet. People must first type the queries and mark the results.
