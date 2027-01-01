# 0005: Answer generator

**Status:** pending. Manish proposes one after the comparison around 9 January.

**Candidates** (about 4B parameters, 4-bit, run locally): Qwen3-4B-Instruct,
`sidskarki/qwen3-4b-nepali`, and Gemma 3 4B. Nepali quality is UNVERIFIED.

**Added on 31 December 2026:** Gemma 4 E2B (Apache-2.0). On our CPU it answers 20 of 20 questions
within the 15-second limit, and Qwen3-4B-Instruct-2507 1 of 20
(`results/components/generator_speed.json`). The other two candidates have not been run. Licences
are in `docs/eval/MODEL_CARD.md`. Nobody has scored the quality of the answers yet.

**How it is chosen.** Two people score answers to 20 questions from the development split.
Every model gets the same passages.

**Until then.** `configs/rag.yaml` has `generator: null`, and answers are sentences taken from
the top passage. This also stays as the fallback, so the demo never depends on a generator.
