# Error guide for RQ4: which spelling habits break search?

**Draft, 30 December 2026.** A Nepali speaker on the team must check every example before we use this guide. The examples were written for explanation. They are not test queries, so do not copy them into the benchmark.

## Who does what

- **Shova** makes the list of failed queries.
- **A Nepali speaker** labels each one with this guide.
- **A second person** labels at least 20% of them, without seeing the first labels, so that we can measure agreement (Cohen's κ).

## What counts as a failed query

The Devanagari form of a need finds a relevant passage in the top 10, but the Romanized or code-mixed form of the same need does not. If the Devanagari form also fails, spelling is probably not the reason, so label it `NOT_SPELLING`.

## Labels

| Code | Name | What happens | Example |
|---|---|---|---|
| `VOWEL` | Vowel length | Long and short vowels look the same in Roman | "din" for दिन (day) or दीन (poor). पानी as "pani" or "paani" |
| `ASPIR` | Aspiration | The "h" of a breathy sound is dropped, added or replaced | खाना (food) as "khana" or "kana". छ as "cha", "chha" or "xa" |
| `RETRO` | Retroflex or dental | ट and त are both "t"; ड and द are both "d" | टोपी (hat) as "topi", which could also be read तोपी |
| `SCHWA` | Dropped "a" | People leave out an "a" that a machine may write | सगरमाथा as "sagarmatha"; by letters, "sagaramatha" |
| `ENGLISH` | English word | An English word is wrongly changed to Nepali, or appears in another form in the document | "height" where the document says उचाइ |
| `NAME` | Name | A person, place or organization is spelled in an unexpected way or shortened | काठमाडौं as "kathmandu" or "ktm" |

## Extra labels we suggest

These also seem common. The team can keep or drop them after labelling 20 queries.

| Code | Name | What happens | Example |
|---|---|---|---|
| `NASAL` | Nasal marks | ं and ँ are written "n" or "m", or left out | गाउँ (village) as "gaun" or "gau" |
| `DOUBLE` | Double consonant | One letter is written for two | पक्का (certain) as "pakka" or "paka" |
| `SIBIL` | "s" sounds | श, ष and स become "s" or "sh" | शहर (city) as "sahar" or "shahar" |
| `SPACE` | Split words | An ending is typed as a separate word | नेपालमा (in Nepal) as "nepal ma" |
| `SHORT` | Chat shortcuts | Vowels are dropped or words are cut | "k xa" for के छ |

## Other labels

| Code | Use it when |
|---|---|
| `NOT_SPELLING` | The Devanagari form fails too, or the query is unclear |
| `JUDGING` | The system found a good passage that nobody had judged |
| `UNSURE` | You cannot decide. Add a short note |

## How to label

1. Put the failed query next to its Devanagari form.
2. Find the words that matter for search. Ignore small words such as "ko" and "cha" unless they changed the result.
3. For Method A, look at the transliterated query. Which important word came out wrong?
4. Choose **one main label**: the cause that, if fixed, would most likely bring the right passage back.
5. Add up to two extra labels if other causes are also present.
6. If you cannot tell, write `UNSURE`. Do not guess.

For neural methods we cannot see which word caused the failure. There, a label means "this habit is present in the failed query". It does not prove the cause. Compare with how often the same habit appears in queries that *succeeded*.

## Sheet format

One row per failed query and method:

`qid, method, main_label, extra_labels, wrong_word, correct_word, annotator, note`

Use the pseudonymous writer and annotator codes only. Do not write names.

## Check before starting

Label 20 queries together first. Then discuss where you disagreed, change this guide if needed, and start the real labelling.
