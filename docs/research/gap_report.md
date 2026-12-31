---
title: "LipiSetu research gap report"
subtitle: "Version 1 · searching Nepali text with Romanized, Devanagari and mixed queries"
author: "Shova Gelal and Barosh Manandhar, LipiSetu team"
date: "30 December 2026"
lang: en
bibliography: references.bib
link-citations: true
---

# Summary

**The problem.** Many people type Nepali in English letters: "huncha", "hunchha" or "hunxa" for हुन्छ. Most Nepali documents are in Devanagari. A search engine that matches words finds nothing in common between the two.

**What we asked.** Has anyone already measured this problem for Nepali search, and has anyone already fixed it?

**What we found.** We checked 67 sources by opening them. Four matter most:

1. **The problem is real in related languages.** For Hindi, Tamil and Telugu, keyword search (BM25) fell from 0.320 to 0.007 when queries were in Roman script, and the strongest neural model fell from 0.665 to 0.427 [@chava2026faithful]. That paper appeared on 15 December 2026.
2. **A small public Nepali test already exists.** It has 68 questions and 88 short business documents [@ngo2026bench]. Keyword search collapses on it, but the best neural models score almost perfectly. It is too small and easy to show how large the problem is for real search.
3. **A larger Nepali search benchmark has been proposed, not released.** The proposal does not mention Romanized queries [@acharya2026nepaliir].
4. **Nepali transliteration has improved a lot**, but the papers report spelling accuracy, not whether search gets better [@sapkota2026lipimix; @patel2026nepalixlit].

**The gaps we can fill**, in order of importance:

| | Gap | Question |
|:--|:------------------------------------------|:--------|
| 1 | No Nepali search benchmark of useful size has Romanized queries typed by people | RQ1 |
| 2 | Nobody has tested whether machine-made Roman spelling is a fair stand-in for human typing in search | RQ2 |
| 3 | Nobody has compared the main fixes side by side for Nepali, including what they cost on Devanagari queries | RQ3 |
| 4 | Nobody has measured how much search results change when two people spell the same question differently | RQ1, RQ2 |
| 5 | Nobody has checked whether better transliteration scores mean better Nepali search | RQ3 |
| 6 | Nobody has shown which spelling habits cause Nepali search to fail | RQ4 |

**What this means for us.** The project is still worth doing, but we must describe it carefully. We cannot say that we are the first to study Romanized queries, or that no Nepali test with Romanized queries exists. We can say that, as far as we found by 30 December 2026, nobody has measured these six things for Nepali.

**One risk to our own hypothesis.** On the small public test, strong neural models lost little or nothing on Romanized queries. Our result may be that the gap is large for keyword search and much smaller for the best neural models. That would still be useful, and we should report it.

```{=latex}
\newpage
```

# Background

**Words used in this report**

- **Romanized Nepali:** Nepali written in English letters. There is no standard spelling.
- **Code-mixed:** Nepali and English in one sentence, such as "Mount Everest kati height cha?"
- **BM25:** a standard keyword search method. It needs the same words in the query and the document.
- **Dense or neural retriever:** a model that turns text into numbers and compares meaning. Examples are multilingual E5 [@wang2024me5] and BGE-M3 [@chen2024bgem3].
- **Transliteration:** changing the script but not the language, such as "pani" to पानी.
- **nDCG@10, MRR@10, Recall@10:** scores for the first ten results. Higher is better, and 1.0 is perfect.
- **Kendall's τ (tau):** how well two rankings agree. 1.0 means the same order.
- **Proxy:** a cheap stand-in. Here, machine-made Roman spelling stands in for human typing.

**Why Romanized Nepali is hard.** One word gets many spellings, and one spelling can mean several words. The LipiMix authors give the examples "kala", which can be कला (art) or काला (black), and "bal", which can be बल (strength) or बाल (hair) [@sapkota2026lipimix].

**Our four questions**

- **RQ1:** How much search quality is lost on Romanized and code-mixed queries?
- **RQ2:** Does machine romanization give the same answer as human typing?
- **RQ3:** How much do three fixes recover, and what do they cost? *Method A* transliterates the query and then uses BM25. *Method B* fine-tunes a neural model on both scripts. *Method C* combines the two result lists.
- **RQ4:** Which spelling habits cause the errors that remain?

# How we searched

We searched arXiv, the ACL Anthology, Hugging Face, GitHub, CEUR-WS (for FIRE), university repositories and the open web up to 30 December 2026. We ran separate searches for each theme below, and another for work published since 1 November 2026.

For each source we opened the paper, model card or data files, and recorded the title, authors, year and exact numbers. All of this is in `papers.csv`. Four older papers could not be opened. They are marked UNVERIFIED there and are not used in this report.

**Limits of this search.** We did not use Google Scholar, and we did not read all papers from start to finish. "We found none" means only that. Model cards are written by the people who made the models and are not peer reviewed. We say so each time we use one.

# Related work

## The script gap in search

The closest method paper is by @chari2025lost, on Chinese and Russian. Romanized queries made BGE-M3 fall from 0.234 to 0.008 MRR@10 for Chinese and from 0.244 to 0.124 for Russian. Training on a half-and-half mix of native and romanized queries raised the romanized scores to 0.138 and 0.263. It kept native scores on the same dataset, but on a second dataset native scores fell (for Russian from 0.437 to 0.392). All romanization was done by a tool, uroman [@hermjakob2018uroman].

The closest paper in languages related to Nepali is by @chava2026faithful. It has 421 questions in Hindi, Tamil and Telugu. With the neural models, Romanized queries did worse than *English* queries in every language. The fixes gave very different results:

| Fix, with BGE-M3 | nDCG@10 |
|:---------------------------------------------|------:|
| Native-script query (the target) | 0.665 |
| Romanized query, no fix | 0.427 |
| Convert every word with fixed rules | 0.090 |
| Convert only some words with fixed rules | 0.385 |
| Translate to English with a language model | 0.476 |
| Combine Romanized, converted and English results | 0.509 |

Most single fixes were worse than doing nothing. Converting every word was the most harmful, because about 38–44% of the words in those queries were English. Skipping the English words helped, but fixed rules still did worse than no fix. A neural transliterator was not tested.

Other studies see a similar loss outside search. Health messages in Nepali showed the largest drop among six languages, often above 15 points [@khullar2026scriptgap]. Language models lost 10.1 points on Roman Sindhi [@nawaz2026balipi]. Greek typed in Latin letters cost two question-answering systems 21 to 32 points [@tantaroudas2026greek]. For Nepali common-sense questions, Gemma 4 31B scored 76.0% in Devanagari and 64.6% in Roman script [@giri2026warnan].

## Mixed-script and code-mixed search

The FIRE shared tasks studied this early. In 2015 the task had 63,334 documents and 25 test queries in Hindi, in Roman or Devanagari script [@sequiera2015msir]. In 2016 a task on code-mixed Hindi–English tweets was so hard that the best score was 0.0377 [@banerjee2016msir]. These tasks came before today's neural retrievers and did not include Nepali. Later work on Romanized Bengali searched documents that were also in Roman script, so there was no script gap to cross [@deroy2024retrievegpt].

A 2026 study of code-switched text built a search benchmark and an 11-task benchmark, where scores dropped by up to 27%. It says that romanization and spelling variation are not its focus [@zeng2026csir]. In a Bangladeshi job search study, BM25 gained from the English words inside Romanized Bengali [@hossain2026jobccc]. That is one more reason to leave English words alone.

## Nepali search and question answering

Work on Nepali search is growing, mostly in single domains and in Devanagari:

- **Passport questions:** 82 test queries. Recall@10 was 0.479 for BM25 and 0.823 to 0.890 for fine-tuned E5 models [@begha2025passport].
- **Law:** in one study BM25 beat E5-large, 91% to 75% at rank 1 [@wagle2026legalrag]. Another built 5,731 queries over 302 laws [@parajuli2026nelsr]. A third built a legal assistant [@thapa2026nepkanun].
- **General text:** a self-published test with 200 queries found 84.0% Recall@1 for BGE-M3 and 77.5% for multilingual-e5-small, our Method B base model [@kadariya2026nepali].

So neither BM25 nor neural search always wins in Nepali. We need both as baselines.

Large multilingual benchmarks help little. MIRACL covers 18 languages without Nepali [@zhang2022miracl]. Hindi-BEIR covers Hindi only [@acharya2024hindibeir]. IndicIRSuite covers 11 Indian languages without Nepali [@haq2023indicir]. MMTEB lists Nepali in only 8 tasks [@enevoldsen2025mmteb]. IndicRAGSuite does include Nepali, in native script [@prasanjith2025indicrag].

Two items matter most for our claims:

- **A proposal.** @acharya2026nepaliir plan a Nepali benchmark with 50,000 to 100,000 documents and 30 to 40 information needs, with Nepali, English and code-mixed queries. They state that no public Nepali test collection with queries and relevance judgements exists. No data is released yet, and Romanized queries are not mentioned.
- **A small public test.** The company behind `ngo-nepali-embed-v1` published 68 questions over 88 short business documents, each in Devanagari, Roman and English, plus a WhatsApp-style version [@ngo2026bench]. We opened the files. They do not say who typed the queries.

| Model on the small public test (nDCG@10) | Devanagari | Roman | WhatsApp style |
|:------------------------------|------:|------:|------:|
| BM25 | 0.986 | 0.155 | 0.170 |
| Qwen3-Embedding-0.6B | 1.000 | 0.960 | 0.930 |
| BGE-M3 | 1.000 | 0.978 | 0.978 |
| E5-large-instruct | 1.000 | 1.000 | 1.000 |

These are the company's own numbers. With 88 documents and very different topics, a model needs only a few matching clues to be right. The same models do far worse at matching single Roman words to Devanagari, such as 0.592 for BGE-M3 [@ngo2026embed].

## Romanized Nepali tools and data

**Transliteration.** Aksharantar has 26 million word pairs in 21 languages, about 2.4 million of them Nepali, and comes with the IndicXlit model [@madhani2023aksharantar]. NepaliXlit fine-tuned IndicXlit on 2,943 Nepali word pairs and improved top-1 accuracy by 8% [@patel2026nepalixlit]. LipiMix trained on whole code-mixed sentences and reached a word error rate of 21.9%, against 43.7% for NepaliXlit and 60.9% for Google on the same 500 sentences [@sapkota2026lipimix].

**Normalization.** NEPTUN uses rules and a dictionary to standardize Romanized Nepali before sentiment analysis [@chaudhary2025neptun].

**Real user text.** Labelled comments exist for sentiment and abuse [@pahari2023language; @adhikari2024profanity; @rai2025abusive]. They show that people use Devanagari, Roman and mixed forms, and that one word gets several spellings.

**Language models.** Two studies adapted language models to Romanized Nepali, but both made their Romanized text by machine [@pant2026slm; @rimal2026romanized]. That is exactly the shortcut that RQ2 tests.

## Spelling noise and training on it

English search has a similar problem with typos. Typos cause a significant drop, and training on artificial typos recovers part of it [@zhuang2021typos; @sidiropoulos2022robust]. Using several misspelled versions of each question helps further [@sidiropoulos2024multi]. Real misspellings are better training data than artificial ones, but artificial ones still help on real queries [@zhuang2023toroder].

For identifying the language of Romanized text, training text that copied *natural* spelling variation raised the F1 score from 74.7 to 85.4 [@benton2025langid]. This supports adding spelling noise in Method B.

## Is machine-made text a fair stand-in?

The evidence points in both directions:

- **It can look worse than reality.** For Bengali, systems kept their original answer 3.3 to 12.9 points more often when native speakers did the romanizing than when a rule-based tool did. The ranking of systems was nearly the same (τ = 0.89) [@polas2026bengali].
- **It can look better than reality.** For spoken questions, natural speech-recognition errors hurt search more than artificial ones [@sidiropoulos2022asr].
- **Judging matters.** Real and machine-written queries ranked systems similarly with full human judgements (τ = 0.815) but not with sparse ones (τ = 0.157) [@rahmani2024synthetic].

Nobody can therefore guess the answer for Nepali search. It has to be measured.

## How to evaluate fairly

Pooling means that people judge only the top results of each system. New systems can be punished for finding good passages that nobody judged. In BEIR, one neural model rose from 0.654 to 0.735 after those holes were filled [@thakur2021beir]. Very shallow judging is also a known problem [@arabzadeh2021shallow]. We should judge the top ten of *every* system and report how many results were judged. For significance testing, @urbano2019significance compare the common tests on simulated search data.

# Gap matrix

"Yes", "Part" and "No" describe what we found in each source. Read down a column to see what is rare.

- **Typed by people:** were Roman queries written by people? "Part" means a machine wrote them and people checked them, or the source does not say.
- **Proxy tested:** did it compare machine-made and human text?
- **Public test data:** "Part" means the paper describes the data but we did not confirm a download.
- **Fixes compared:** did it compare at least two kinds of fix for the script gap or spelling noise?

::: {.matrix}

| Source | Nepali | Search task | Roman queries typed by people | Neural search | Proxy tested | Fixes compared | Public test data |
|:----------------------------------|:----|:----|:------|:-----|:-----|:------|:-----|
| @chava2026faithful | No | Yes | Part | Yes | No | Yes | Yes |
| @chari2025lost | No | Yes | No | Yes | No | Part | Part |
| @zeng2026csir | No | Yes | No | Yes | No | Part | Yes |
| @sequiera2015msir | No | Yes | Yes | No | No | Yes | Part |
| @banerjee2016msir | No | Yes | Yes | No | No | Yes | Part |
| @deroy2024retrievegpt | No | Yes | Yes | Part | No | No | Part |
| @hossain2026jobccc | No | Yes | No | Yes | No | No | Yes |
| @tantaroudas2026greek | No | Yes | No | Yes | No | Part | Part |
| @ngo2026bench | Yes | Yes | Part | Yes | No | No | Yes |
| @acharya2026nepaliir (plan) | Yes | Yes | No | Part | No | No | No |
| @begha2025passport | Yes | Yes | No | Yes | No | No | Part |
| @parajuli2026nelsr | Yes | Yes | No | Yes | No | No | Yes |
| @wagle2026legalrag | Yes | Yes | No | Yes | No | No | Part |
| @kadariya2026nepali | Yes | Yes | No | Yes | No | No | Yes |
| @prasanjith2025indicrag | Yes | Yes | No | Yes | No | No | Yes |
| @khullar2026scriptgap | Yes | No | Yes | No | No | Part | No |
| @sapkota2026lipimix | Yes | No | Yes | No | No | No | Yes |
| @patel2026nepalixlit | Yes | No | Yes | No | No | No | Part |
| @chaudhary2025neptun | Yes | No | Yes | No | No | No | Part |
| @polas2026bengali | No | No | Yes | No | Yes | No | Yes |
| @nawaz2026balipi | No | No | Yes | No | No | Part | Yes |
| @zhuang2022characterbert (typos) | No | Yes | No | Yes | Part | Yes | Yes |
| @zhuang2023toroder (typos) | No | Yes | No | Yes | Part | Yes | Part |
| **LipiSetu (planned)** | **Yes** | **Yes** | **Yes** | **Yes** | **Yes** | **Yes** | **Yes** |

:::

**What the matrix shows.** No source in the table has "Yes" for Nepali, search and human-typed Roman queries together. No search study has "Yes" for proxy testing of Roman spelling. The LipiSetu row is a plan, not a result.

# Ranked gaps

## Gap 1. No useful-size Nepali benchmark with human-typed Roman queries (RQ1)

- **Gap:** We found no public Nepali search test that combines a large document collection, Romanized and code-mixed queries typed by people, and relevance judgements.
- **Evidence:** The Nepali search studies we found use Devanagari queries [@begha2025passport; @parajuli2026nelsr; @kadariya2026nepali]. The one planned general benchmark does not mention Romanized queries [@acharya2026nepaliir].
- **Closest work:** The 68-question company test [@ngo2026bench]. It has 88 documents and one correct document per question, and top models already reach 1.0.
- **What LipiSetu does:** 100–150 information needs over Nepali Wikipedia. Each is written in Devanagari, in Roman script by at least two people, and code-mixed, with human judgements from 0 to 2.
- **Risk of being overtaken: high.** Two groups are active, and both could add Romanized queries quickly.

## Gap 2. Nobody has tested the machine-spelling shortcut for search (RQ2)

- **Gap:** We found no study that compares search results on machine-romanized and human-typed versions of the same queries, for any language.
- **Evidence:** The main script-gap paper used only a tool [@chari2025lost]. The closest South Asian paper used machine output checked by people [@chava2026faithful].
- **Closest work:** The Bengali study [@polas2026bengali]. It measures whether classifiers keep the same answer. It does not measure search or correctness.
- **What LipiSetu does:** Scores every system on human, ITRANS and uroman versions of the same needs. Reports the difference (Δproxy) and Kendall's τ. With so few systems, τ is descriptive only.
- **Risk of being overtaken: medium.** The idea is simple, but it needs people to type queries.

## Gap 3. No side-by-side comparison of fixes for Nepali (RQ3)

- **Gap:** We found no Nepali study that compares transliterating the query, training on both scripts, and combining the two, with the cost on normal Devanagari queries.
- **Evidence:** @chari2025lost tested training only. @chava2026faithful tested query changes and fusion, but no neural transliterator and no retriever trained on both scripts.
- **Closest work:** Those two papers, in other languages. For Nepali, a cross-script model exists [@ngo2026embed], but its card does not compare it with transliteration or fusion.
- **What LipiSetu does:** Tests Methods A, B and C on the same queries and passages, with 95% confidence intervals and a separate Devanagari cost column.
- **Risk of being overtaken: medium to high.** All the parts are public.

## Gap 4. The effect of different spellers is unknown (RQ1, RQ2)

- **Gap:** We found no search study that gives the same need to several people and measures how much results change with their spelling.
- **Evidence:** @chava2026faithful list this as a limitation: each need has a single romanized spelling. LipiMix found 92,700 spelling variants of 15,600 Nepali words, so variation is large [@sapkota2026lipimix].
- **Closest work:** Research on English typos with 60 real mistyped queries [@zhuang2022characterbert].
- **What LipiSetu does:** At least two writers per need. We report the difference between writers as well as the average.
- **Risk of being overtaken: low to medium.** With only a few writers, our result will be a first look, not a general law.

## Gap 5. Better transliteration may not mean better search (RQ3)

- **Gap:** Nepali transliteration papers report character and word errors. We found none that tests the effect on search.
- **Evidence:** LipiMix and NepaliXlit report no search experiment [@sapkota2026lipimix; @patel2026nepalixlit]. A 21.9% word error rate could be harmless or serious, depending on which words are wrong.
- **Closest work:** In other languages, rule-based conversion made search worse, and character error rate did not line up with search quality [@chava2026faithful].
- **What LipiSetu does:** Reports the search score of Method A for each transliterator we can legally use, next to its error rate.
- **Risk of being overtaken: medium.** The LipiMix authors name search as a use for their system.

## Gap 6. No error map for Romanized Nepali search (RQ4)

- **Gap:** We found no analysis that links Nepali spelling habits (vowel length, aspiration, retroflex and dental sounds, dropped schwa, English words, names) to search failures.
- **Evidence:** LipiMix describes confusions between long and short vowels and between nasal marks, but for transliteration only [@sapkota2026lipimix].
- **Closest work:** A study of which English typos hurt neural search [@sidiropoulos2022robust].
- **What LipiSetu does:** Labels the failed queries with the guide in `error_taxonomy.md` and counts failures by type.
- **Risk of being overtaken: low.** It needs Nepali speakers and careful manual work.

# Threats, and how we differ

**LipiMix is about transliteration quality, not search.** LipiMix [@sapkota2026lipimix] takes a Romanized sentence and writes it in Devanagari. It is scored on how many characters and words are wrong. LipiSetu takes a Romanized question and finds the right passage. It is scored on whether the right passage comes near the top. The two can disagree. If LipiMix gets a small word wrong, search may not notice. If it gets one place name wrong, search may fail. For us LipiMix is a possible part of Method A, not a competitor. It would become one if its authors added a search test.

**"Faithful but Wrong" is the strongest overlap** [@chava2026faithful]. It already shows the script gap and tests fusion for three South Asian languages. We differ in four ways: Nepali, queries typed from scratch by people, several spellings per need, and trained models (a neural transliterator and a fine-tuned retriever). We must cite it in our introduction.

**The planned Nepali benchmark** [@acharya2026nepaliir] could become the standard. Our work can add the Romanized part. The team may wish to contact the authors.

**The cross-script Nepali model** [@ngo2026embed] may beat our Method B, because it is newer and larger. It should be one of our baselines. Leaving it out would weaken our paper.

**What we should not claim**

- That we are the first to study Romanized queries.
- That no Nepali test with Romanized queries exists.
- That we have a new method. We apply known methods to Nepali.
- That results on Wikipedia hold for social media, law or health.

# Techniques we can reuse

| Need | Use | Licence | Note |
|:-----------|:---------------------------|:----------|:-------------------------|
| Method A | [IndicXlit](https://huggingface.co/ai4bharat/IndicXlit) | MIT | Safest first choice |
| Method A | [nepali-translit-0.5b](https://huggingface.co/nirdeshacharya/nepali-translit-0.5b) | Apache-2.0 | Own test used messages written by a language model [@nirdesh2026translit] |
| Method A | [LipiMix](https://github.com/oceangiri23/Transliteration) | None stated | The paper says "permissive", but we found no licence file. Ask first |
| Method A | [NepaliXlit](https://github.com/Supriya090/NepaliXlit) | None stated | Ask first |
| Method B | [multilingual-e5-small](https://huggingface.co/intfloat/multilingual-e5-small) | MIT | Follow the 50/50 recipe of @chari2025lost |
| Baseline | [ngo-nepali-embed-v1](https://huggingface.co/nepalgetonline/ngo-nepali-embed-v1) | Apache-2.0 | Strong new Nepali model |
| Baseline | [bge-m3](https://huggingface.co/BAAI/bge-m3) | MIT | Used in both closest papers |
| BM25 | [bm25s](https://github.com/xhluca/bm25s) | MIT | Fast Python BM25 [@lu2024bm25s] |
| Method C | Reciprocal rank fusion, k = 60 | None needed | The exact k was "not critical" [@cormack2009rrf] |

**Advice for the build**

1. **Do not transliterate every word.** Detect English words first and leave them alone. Blanket conversion was the worst option in @chava2026faithful. Use a neural transliterator for the rest, because fixed rules were not good enough even with English words skipped.
2. **Test adding the original Romanized query to the fusion.** The best mix in that paper included it.
3. **Give each training question several spellings**, based on real variation [@benton2025langid; @sidiropoulos2024multi].
4. **Always report Devanagari scores next to Romanized ones.** Training on both scripts can lower native scores on new data [@chari2025lost].
5. **Watch for leakage.** `nepali-embedder-v1` was trained on Nepali Wikipedia, the same source as our passages [@premmm2026embedder].

# Public Romanized Nepali data

Licences are as stated on each page on 30 December 2026. "None" means we found no licence, so we should not redistribute the data.

| Data | Size | Licence | Caution |
|:----------------------------|:---------------------|:------------|:------------------------|
| [Aksharantar](https://huggingface.co/datasets/ai4bharat/Aksharantar) | 2.4M Nepali word pairs | CC-BY, CC0 | Words, not sentences |
| [Nepali-Roman-Transliteration](https://huggingface.co/datasets/Saugatkafley/Nepali-Roman-Transliteration) | 2,397,414 rows | MIT | Seems to copy Aksharantar |
| [nepaliflow](https://huggingface.co/datasets/dipeshch71/nepaliflow-romanized-nepali-to-devanagari-dataset) | 19,959 words | MIT | Words only |
| [NGO test sets](https://huggingface.co/nepalgetonline/ngo-nepali-embed-v1/tree/main/eval) | 68 needs, 88 documents | CC-BY-4.0 | Use only for testing |
| [romanized-nepali-corpus-50k](https://huggingface.co/datasets/chhatramani/romanized-nepali-corpus-50k) | about 50K | CC-BY-SA-4.0 | Machine-made spelling |
| [Romanized Nepali Wikipedia](https://huggingface.co/datasets/sabin1234/NEPALI_TO_ROMANIZED_WIKIPEDIA) | 21,282 articles | Apache-2.0 | Machine-made. Overlaps our passages, so leakage risk |
| [Nepali-Flow-Roman](https://huggingface.co/datasets/Boredoom17/Nepali-Flow-Roman) | 307,999 comments | CC-BY-4.0 | YouTube comments. Privacy: do not commit raw text |
| [LipiMix data](https://github.com/oceangiri23/Transliteration) | 20.5K sentence pairs | None | Social media text. Ask the authors |

# Where to publish

Dates were read on the official pages on 30 December 2026.

| Venue | Deadline | Fit |
|:-----------------------------|:-------------------------------|:----------------------------|
| [CHiPSAL–IndoNLP](https://chipsal-indonlp.github.io/call-for-paper/index.html) at COLING 2027 | **15 Jan 2027** direct; 15 Feb through ARR | Best topic fit. Same day as our submission |
| [SIGIR 2027](https://sigir2027.org/pages/submit-short.html) short papers | Abstract 30 Jan, paper 4 Feb | Script-gap work appeared here in 2025 |
| SIGIR 2027 Low Resource Environments | Abstract 4 Feb, proposal 11 Feb | The Nepali benchmark proposal appeared here |
| [SIGIR 2027](https://sigir2027.org/pages/submit-tracks.html) resources and demo | Abstract 4 Feb, paper 11 Feb | Benchmark or web demo |
| [EMNLP 2027](https://2027.emnlp.org/) | ARR 5 Apr 2027 | More time for a full study |
| FIRE 2027 | Not announced | Long history with this topic |

**Suggestion:** aim for CHiPSAL through ARR on 15 February, or SIGIR short papers on 4 February. Both leave time after 15 January. The team decides.

# References
