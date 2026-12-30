# 0004: Transliterator for Method A

**Status:** accepted, 30 December 2026

**Decision.** Use AI4Bharat's IndicXlit (MIT) in a CTranslate2 int8 conversion,
`manasdutta04/indicxlit-en-indic-ct2`, pinned to one revision. Re-rank its five best spellings
with word counts from our passages, and use a fixed list for common grammar words.

**Why**
- The official package, `ai4bharat-transliteration`, needs `fairseq`, which has no ready-made
  build for Python 3.11. The conversion is 13 MB and needs only `ctranslate2`.
- IndicXlit alone often puts a rare spelling first: "sagarmatha" gave सागरमाथा before सगरमाथा.
  Re-ranking raised top-1 accuracy on Aksharantar's Nepali test words from 68.2% to 71.5%.
  The weight was chosen on the validation words.
  (`results/components/transliteration.json`)
- Short grammar words are often typed in ways the model does not know. "cha" gave चा and "xa"
  gave क्सा; both mean छ. `lipisetu/text/function_words.tsv` lists these words. It was written
  by hand from general knowledge of Nepali, not from any query.

**Considered**

| Option | Why not |
|---|---|
| Original IndicXlit checkpoint | Needs `fairseq` |
| `Sagar32/LipiMix` | On Hugging Face, but with no model card or licence, and 1.2 to 3.6 GB per file |
| NepaliXlit | No model found on Hugging Face under that name, and no licence in its [GitHub repo](https://github.com/Supriya090/NepaliXlit) (checked by Barosh, issue 10) |
| `nirdeshacharya/nepali-translit-0.5b` | Suggested in issue 10. Not tested; its reported score comes from messages written by a language model |

**Consequences**
- The conversion is by a third party. It has **not** been compared with the original
  checkpoint; the accuracy above was measured on the conversion itself.
- The model reads one word at a time and does not see the sentence. We keep the top 3
  spellings per word, so BM25 can match any of them.
- The word list and the re-ranking are part of Method A and must be described with its results.
- English words are searched as typed and also in Devanagari (`english_policy: both`). Issue 10
  reports a study where converting every word hurt retrieval, so the three policies must be
  compared in the ablation (E4) before we settle on one.
- A Nepali speaker should check `function_words.tsv`.
