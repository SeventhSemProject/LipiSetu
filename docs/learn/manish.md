# Manish Shahu: Main RAG Engineer (reading, keyword search, answer)

Boxes on the [project map](README.md#the-parts): **2, 3 and 6**. Read the [shared ideas](README.md) first.

Manish explains **how a typed word becomes something that can be searched**, and **how matching words get points**. Manish and Shova are the main engineers of the RAG.

## 1. Why a computer sees different words

Inside a computer, each letter is a number. This number list is called **Unicode**. Two letters that sound the same have different numbers.

| Letter | Its number |
|---|---|
| र | 2352 |
| r | 114 |

**In our project:** *rajdhani* and राजधानी have no number in common. A normal keyword search finds nothing. This is the **script gap**, the problem of the whole project.

## 2. Cleaning the text: normalize and fold

The same Nepali word can be stored in several ways. We clean it in two levels. **Normalize** repairs hidden typing mistakes, and people can still read the result. **Fold** also joins different spellings, but only for comparing. We never show it to anyone.

| Typed | After fold | Why |
|---|---|---|
| सङ्घ and संघ | संघ | Same word, two spellings |
| काठमाडौँ and काठमाडौं | काठमाडौं | ँ and ं become one |
| २०७२ | 2072 | Same number |
| दिन and दीन | stay different | They are different words: day and poor |

**In our project:** The passages and the question both go through the same cleaning. Otherwise they would not match.

**Remember:** If we join too much, different words become the same. That is why we do not join short and long vowels.

## 3. Finding the script of each word

Before changing a word, the computer must know what it is. Devanagari is easy, because the letters show it. Roman Nepali and English use the same letters, so a small model decides. It learned from many words which letter groups are common in each language.

| Word | Our program says |
|---|---|
| Everest | English |
| kati | Roman Nepali |
| height | English |
| cha | Roman Nepali |

**In our project:** In our check it was right for about 93.5% of Roman Nepali words and 96.3% of English words. We trained this small model ourselves.

**Remember:** It looks at one word at a time. In “pokhara ma kun **tal** xa” it calls *tal* English, which is wrong. The search still works, because we search English words both ways: as typed and in Devanagari.

## 4. Transliteration

Transliteration changes the **letters**, not the **language**. Translation changes the language. rajdhani → राजधानी is transliteration. rajdhani → capital is translation.

| Typed | Our program’s best guesses, in order |
|---|---|
| rajdhani | राजधानी, राजधनी, राजधानि |
| sagarmatha | सगरमाथा, सागरमाथा, सागरमाथ |
| xa | छ (from our own list of small words) |

**In our project:** We use a ready-made model, **IndicXlit**. It gives several guesses. We put the guesses that are common in our Wikipedia text higher. This moved सगरमाथा above सागरमाथा. We keep three and search with all of them. We also wrote a list of about 62 small words such as cha, ko and xa.

**Remember:** On 4,101 test words, the first guess is right 71.5% of the time, and the right word is among the three 85.2% of the time. So about 15 of 100 words are still wrong.

## 5. BM25: giving points for matching words

BM25 is a famous formula for keyword search. It uses three simple rules.

| Rule | Real numbers |
|---|---|
| 1. Rare words give more points | In our 44,490 passages, छ is in 22,836 and पोखरा is in 259. One match gives छ **0.67** and पोखरा **5.14** |
| 2. Repeating helps, but less each time | If one time gives 1 point, two times give 1.43 and ten times give 2.17. It never passes 2.5 |
| 3. Long passages get fewer points | One match in a normal passage gives 1. In a passage twice as long it gives 0.69 |

**In our project:** The setting **k1 = 1.5** controls rule 2, and **b = 0.75** controls rule 3. These are common values. **Method A = transliteration, then BM25.**

**Remember:** BM25 only sees letters. It does not know that स्कूल and विद्यालय both mean school. Meaning search (Shova) helps there.

## 6. Cutting words into 4-letter pieces

One wrong letter makes a whole word fail. So we cut each word into pieces of four signs. The mark `_` shows the start or end of the word.

| Word | Pieces |
|---|---|
| राजधानी (right) | `_राज` राजध ाजधा जधान धानी `ानी_` |
| राजधानि (wrong) | `_राज` राजध ाजधा जधान धानि `ानि_` |

**In our project:** 4 of the 6 pieces are the same, so the wrong spelling still finds the right page. It also helps with endings: नेपाल and नेपालको share three pieces.

**Remember:** Different words can also share pieces, so some wrong pages get a few points. We tried three ways, and this one was best on our practice questions.

## 7. RAG and the answer

RAG means Retrieval-Augmented Generation: first **find** passages, then **answer** from them. A chatbot that answers only from memory can invent facts. This is called **hallucination**.

> Now, the answer is a real sentence copied from the best passage. We take the sentence that shares the most words with the question, and we show its source as [1].

**In our project:** We also tested language models that write an answer in their own words. On our computer, Qwen took about 53 seconds and Gemma about 3.4 seconds. They are off until two people have scored their answers.

**Remember:** A copied sentence is never invented, but it can be the wrong sentence if the search found the wrong passage.

## Practice questions

**Did you make IndicXlit or BM25?**

No. Both are ready-made, and we name their authors. Our work is the cleaning rules, the word tagger, the re-ordering of guesses, and testing what helps Nepali search.

**Why not just translate the question to English?**

Our passages are in Nepali, so an English question would not match them. Translation can also change the meaning.

**Why keep three guesses and not one?**

The right word is first in 71.5% of cases and in the first three in 85.2%. More guesses also bring wrong words, so we stop at three.

**Why not only ask ChatGPT?**

It may invent facts, and it does not have to show its source. We also want to measure the search itself, and for that we need fixed texts and marked answers.

## Test yourself

1. Which word gives more points in BM25: पोखरा or छ? Why?
2. Cut नेपाल into 4-letter pieces.
3. “pani” becomes पानी. Is this translation or transliteration?

### Answers

1. पोखरा. It is rare, so it says more about what the person wants.
2. `_नेप`, नेपा, ेपाल, `पाल_` (vowel signs count as one letter).
3. Transliteration. The language is still Nepali.

**In this repository:** lipisetu/text/normalize.py, lipisetu/query/, lipisetu/retrieval/bm25.py and analyzers.py
