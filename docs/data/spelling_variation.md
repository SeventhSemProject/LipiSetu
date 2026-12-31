# How people spell Nepali in Roman script

Written 30 December 2026. Numbers come from `data/lexicon/spelling_stats.json` and
`data/interim/lexicon_stats.json`, made by `scripts/data/build_lexicon.py` and
`scripts/data/report_spelling.py`.

## Main findings
- **छ is mostly typed `x`** (73.5% of typed words, for example `xa`, `hunxa`). The
  `ch` of clean ITRANS and uroman is 18.1%, and `chh` 8.4%.
- **Long vowels are rarely marked.** आ is a single `a` in 92.0% of cases.
- **भ is `v` in 65.1% of typed words** (`vayo`), mainly in very common words. Averaged over
  different words it is 43.3%.
- **व is `w` or `b` more often than `v`**, and फ is nearly always `f`.
- **Aspiration is kept**: the `h` of ख, घ, झ, थ, ध, ठ, ढ is dropped in only 2.7% of cases.
- Clean uroman matches 43.4% of the words people typed, and clean ITRANS (lowercased, long vowels
  merged) 67.0%. With noise this rises to 82.2% and 86.6%. This bears on RQ2, but it is about
  spelling only. It does not measure search quality.

## Data and method
1. **Source.** Nepali-Flow-Roman, 307,999 public YouTube comments. We kept the 111,219 that have
   at least two different common Romanized Nepali words and fewer than two Hindi ones.
2. **Matching.** Each spelling seen at least 5 times is looked up with IndicXlit. A match counts
   only if the consonants and the ending agree, the Devanagari word occurs at least 20 times in
   our Wikipedia passages, and it is at least 3 times as common there as any other word that fits.
   6,016 of 17,982 spellings passed, covering 55.8% of the typed words.
3. **Check.** On 6,386 hand-typed Roman spellings from Aksharantar, the same method accepted 2,833
   and was right for 2,676 (94.5%). These are dictionary-style spellings, so the figure for
   comments may be lower. Nobody has checked the comment matches by hand.
4. **Counting.** A spelling is lined up with its word sound by sound; 93.3% of typed words line up.

"Typed words" counts every use, so a few very common words weigh most. "Average over words" gives
each Devanagari word the same weight; the noise generator uses these values.

`data/lexicon/roman_variants.tsv` has 9,988 rows for 7,890 words: the comment spellings plus
hand-typed pairs from Aksharantar (train and valid only). Of the 4,220 words seen in comments,
1,146 have several spellings.

## Observed and synthetic spelling
Synthetic columns are averages over the same 4,220 words, with 20 noisy spellings per word.
"Noise" uses the rules only: no spellings copied from the lexicon.

| Sound | Spelling | People: typed words | People: average over words | rom_itrans, clean | rom_itrans, noise | rom_uroman, clean | rom_uroman, noise |
|---|---|---|---|---|---|---|---|
| छ | chh | 8.4% | 9.6% | 0.0% | 5.0% | 0.0% | 5.4% |
| छ | ch | 18.1% | 14.3% | 100.0% | 20.3% | 100.0% | 20.0% |
| छ | x | 73.5% | 76.1% | 0.0% | 74.8% | 0.0% | 74.6% |
| भ | bh | 34.7% | 55.0% | 100.0% | 51.0% | 100.0% | 52.1% |
| भ | v | 65.1% | 43.3% | 0.0% | 46.3% | 0.0% | 45.0% |
| भ | b | 0.2% | 1.7% | 0.0% | 2.7% | 0.0% | 3.0% |
| फ | ph | 4.6% | 6.5% | 100.0% | 5.0% | 100.0% | 5.2% |
| फ | f | 95.4% | 93.5% | 0.0% | 94.6% | 0.0% | 94.3% |
| फ | p | 0.0% | 0.0% | 0.0% | 0.4% | 0.0% | 0.4% |
| other aspirates (ख घ झ थ ध ठ ढ) | h kept | 97.3% | 97.1% | 100.0% | 95.3% | 100.0% | 94.6% |
| other aspirates (ख घ झ थ ध ठ ढ) | h dropped | 2.7% | 2.9% | 0.0% | 4.7% | 0.0% | 5.4% |
| श ष | sh | 75.5% | 64.9% | 100.0% | 66.4% | 100.0% | 59.2% |
| श ष | s | 24.5% | 35.1% | 0.0% | 33.6% | 0.0% | 40.8% |
| व | v | 17.4% | 22.5% | 100.0% | 22.9% | 100.0% | 22.6% |
| व | w | 52.5% | 49.4% | 0.0% | 49.5% | 0.0% | 49.6% |
| व | b | 30.1% | 28.1% | 0.0% | 27.6% | 0.0% | 27.8% |
| व | o | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| आ | aa | 8.0% | 8.8% | 0.0% | 3.9% | 100.0% | 9.9% |
| आ | a | 92.0% | 91.2% | 100.0% | 96.1% | 0.0% | 90.1% |
| ई | ee | 17.3% | 2.9% | 0.0% | 0.0% | 0.0% | 0.0% |
| ई | ii | 0.9% | 1.9% | 0.0% | 2.3% | 100.0% | 9.9% |
| ई | i | 80.1% | 92.7% | 100.0% | 97.7% | 0.0% | 90.1% |
| ई | y | 1.7% | 2.5% | 0.0% | 0.0% | 0.0% | 0.0% |
| ऊ | oo | 1.9% | 7.4% | 0.0% | 0.0% | 0.0% | 0.0% |
| ऊ | uu | 0.4% | 2.4% | 0.0% | 4.6% | 100.0% | 10.1% |
| ऊ | u | 97.7% | 90.2% | 100.0% | 95.4% | 0.0% | 89.9% |
| chandrabindu | n | 38.6% | 52.9% | 100.0% | 55.0% | 0.0% | 44.4% |
| chandrabindu | m | 1.8% | 3.6% | 0.0% | 0.0% | 100.0% | 10.2% |
| chandrabindu | (nothing) | 59.6% | 43.4% | 0.0% | 45.0% | 0.0% | 45.4% |
| silent schwa inside the word | a | 63.4% | 64.6% | 100.0% | 65.6% | 100.0% | 68.5% |
| silent schwa inside the word | (nothing) | 36.6% | 35.4% | 0.0% | 34.4% | 0.0% | 31.5% |
| silent schwa at the end | a | 22.8% | 19.8% | 100.0% | 19.6% | 0.0% | 0.0% |
| silent schwa at the end | (nothing) | 77.2% | 80.2% | 0.0% | 80.4% | 100.0% | 100.0% |
| spoken schwa | ah | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |
| spoken schwa | a | 95.4% | 93.4% | 100.0% | 99.6% | 95.6% | 96.0% |
| spoken schwa | (nothing) | 4.6% | 6.6% | 0.0% | 0.4% | 4.4% | 4.0% |

How much of what people typed is among the synthetic spellings:

| Spellings made | Of all typed words | Average over words | Top spelling found |
|---|---|---|---|
| rom_itrans, clean | 67.0% | 47.2% | 47.1% |
| rom_itrans, noise | 86.6% | 79.2% | 79.8% |
| rom_uroman, clean | 43.4% | 21.6% | 21.4% |
| rom_uroman, noise | 82.2% | 71.2% | 71.7% |

The clean columns have one spelling per word and the noise columns up to 20, so part of the gain
comes from having more tries.

## What this means for `configs/noise.yaml`
Probabilities follow the "average over words" column, rounded to 0.05. Two values are choices, not
measurements: `real_variant` (0.3) and `merge_retroflex` (1.0). `drop_medial_schwa` is 0.5 because
words that lose their last vowel can no longer lose the one before it; the result is about 35%
dropped, as observed.

## Limits
- **The noise was set from the same comments it is compared with.** Agreement in the table is
  expected and is not an independent test. The human benchmark queries will be that test.
- YouTube comments are casual. People may type search questions more carefully.
- The consonant rule can only accept spellings it knows, so unusual ones are missing or under-counted. The aspiration figure excludes छ, भ and फ.
- Not covered by the rules: `ee` and `oo` for long vowels, `ye` for य (`yesto`), `o` for अ
  (`swor`), and dropped vowels (`vnne`). The lexicon has some of these.
- English words in Devanagari (`भिडियो`, `video`) are in the lexicon as people typed them.
