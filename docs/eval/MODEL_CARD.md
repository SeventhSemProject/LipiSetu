# Model card

Every model the project uses or plans to use. Licences were read on the model pages on
31 December 2026.

## In use

| Model | Used for | Licence | Notes |
|---|---|---|---|
| [intfloat/multilingual-e5-small](https://huggingface.co/intfloat/multilingual-e5-small) | Dense search, and the start point of Method B | MIT | 117.7M parameters. Pinned to `614241f`. Needs the prefixes `query: ` and `passage: ` |
| [manasdutta04/indicxlit-en-indic-ct2](https://huggingface.co/manasdutta04/indicxlit-en-indic-ct2) | Roman to Devanagari (Method A) | MIT | A third party's conversion of IndicXlit. See decision record 0004 |

The word tagger (Romanized Nepali or English) is our own small model, described in
`docs/architecture/ARCHITECTURE.md`.

## Method B (not trained yet)

`SeventhSemProject/lipisetu-e5-small-translit` will be multilingual-e5-small, fine-tuned on
Bishesh's question and passage pairs with `scripts/train_method_b.py`. A person runs it on a GPU.
Until that person confirms the run, there is no Method B result anywhere in this repo.

- **Data:** 38,605 pairs of 39,011. The leakage check removed 406. All of them match our
  development questions or their passages; none matches a draft need
  (`results/components/leakage.json`).
- **Loss:** MultipleNegativesRankingLoss. The other passages in a batch are the wrong answers.
- **Settings:** chosen on the development set with one seed, then three seeds.
- **Limit:** the check must run again when the test queries and judgements are final. A passage
  from training could still enter the judging pool.

## Answer generators (none chosen yet)

People choose one around 9 January (decision record 0005). Until then the demo shows a sentence
from the top passage.

| Model | Licence | State |
|---|---|---|
| [Qwen3-4B-Instruct-2507](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507), 4-bit [GGUF by unsloth](https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF) | Apache-2.0 | Runs. Too slow on our CPU, see `RESULTS.md` |
| [sidskarki/qwen3-4b-nepali](https://huggingface.co/sidskarki/qwen3-4b-nepali) | Community Use License 1.0: credit the author, share under the same licence, not for organisations with yearly revenue above 100,000 US dollars | Not tested. Needs its own loading code, with no ready 4-bit file |
| [google/gemma-3-4b-it](https://huggingface.co/google/gemma-3-4b-it) | Gemma terms | Not tested. A person must accept the terms on the model page |
| [google/gemma-4-E2B-it](https://huggingface.co/google/gemma-4-E2B-it), Google's own 4-bit [GGUF](https://huggingface.co/google/gemma-4-E2B-it-qat-q4_0-gguf) | Apache-2.0 | Runs, and is fast enough on our CPU. Not in the first plan |

## Dense models we could add as baselines

| Model | Licence | Note |
|---|---|---|
| [BAAI/bge-m3](https://huggingface.co/BAAI/bge-m3) | MIT | Used by both closest papers. Large for our CPU |
| [intfloat/multilingual-e5-base](https://huggingface.co/intfloat/multilingual-e5-base) | MIT | 278M parameters |
| [Ganu000/nepali-e5-base-v1](https://huggingface.co/Ganu000/nepali-e5-base-v1) | Apache-2.0 | Trained on Nepali Wikipedia, our passage source. Its card reports partial support for Romanized queries |
| [premmm/nepali-embedder-v1](https://huggingface.co/premmm/nepali-embedder-v1) | Apache-2.0 | Trained on Nepali Wikipedia, our passage source |
| [nepalgetonline/ngo-nepali-embed-v1](https://huggingface.co/nepalgetonline/ngo-nepali-embed-v1) | Apache-2.0 | Romanized Nepali is part of its training data |

If a model that saw Nepali Wikipedia is tested, the table must say so next to its score.
