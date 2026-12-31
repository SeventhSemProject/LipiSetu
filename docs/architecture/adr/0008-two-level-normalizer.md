# 0008: A normalizer with two levels

**Status:** accepted, 30 December 2026

**Decision.** `lipisetu.text` has one normalizer with two functions. `normalize` repairs
encoding and typing errors and keeps correct Nepali. `fold` also merges spelling variants, and
is only for comparing text.

**Why.** One function cannot do both. Searching works better when गर्‍यो and गर्यो, or सङ्घ and
संघ, count as the same word. If the passages themselves were changed like that, readers would
see misspelled Nepali.

**What `fold` merges:** joiners, nukta, chandrabindu and anusvara, nasal letters before a
consonant of their group, visarga, a virama at the end of a word, Devanagari and ASCII digits,
and upper and lower case. It does not merge vowel length (दिन and दीन) or aspiration, because
those can change the meaning.

**Consequences**
- Passages are stored after `normalize`. BM25 uses `fold` on both passages and queries.
- For the ablation, each rule can be turned off: `fold(text, skip={"digits"})`.
