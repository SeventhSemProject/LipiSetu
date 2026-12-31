# 0005: Answer generator

**Status:** pending. Manish proposes one after the comparison around 9 January.

**Candidates** (about 4B parameters, 4-bit, run locally): Qwen3-4B-Instruct,
`sidskarki/qwen3-4b-nepali`, and Gemma 3 4B. Licences and Nepali quality are UNVERIFIED.

**How it is chosen.** Two people score answers to 20 questions from the development split.
Every model gets the same passages.

**Until then.** `configs/rag.yaml` has `generator: null`, and answers are sentences taken from
the top passage. This also stays as the fallback, so the demo never depends on a generator.
