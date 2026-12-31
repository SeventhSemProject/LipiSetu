# Shova Gelal: Main RAG Engineer (meaning search, joining, scoring)

Boxes on the [project map](README.md#the-parts): **4, 5 and 12, and 9 with Barosh**. Read the [shared ideas](README.md) first.

Shova explains **how a computer can search by meaning**, **how two lists become one**, and **how we know which method is better**. Shova and Manish are the main engineers of the RAG.

## 1. Embedding: meaning as numbers

A model reads a text and gives a list of numbers. This list is an **embedding**, or vector. Think of it as an address on a map of meanings. Texts with close meaning get close addresses, even in different languages.

| Words | Place on the map of meanings |
|---|---|
| school, विद्यालय, student | Near each other |
| capital, राजधानी | Near each other, but far from school |
| lake, ताल | Near each other, but far from the other two groups |

This is only the idea. The real map has 384 directions.

**In our project:** Our model is **multilingual-e5-small**. It gives 384 numbers for each text. It learned from many languages, so it can match “school” with विद्यालय.

**Remember:** Nobody can say what each single number means. We can only check if the search works.

## 2. Cosine similarity: how close are two texts?

We compare two vectors by the angle between them. The same direction gives 1. A completely different direction gives 0.

Small example with two numbers: (0.6, 0.8) and (0.8, 0.6). Multiply and add: 0.6 × 0.8 + 0.8 × 0.6 = **0.96**. They are very close.

| Question (we ran these on our model) | काठमाडौं नेपालको राजधानी हो। | फेवा ताल पोखरामा छ। |
|---|---|---|
| नेपालको राजधानी के हो | **0.906** | 0.792 |
| nepal ko rajdhani k ho | **0.820** | 0.807 |

**In our project:** In Roman (second row), the right text (0.820) and the wrong text (0.807) are almost equal. The model is confused. **This is the problem that Method B tries to fix.**

**Remember:** With this model, even unrelated texts get about 0.8. So look at the order, not at the number alone.

## 3. Fine-tuning: Method B

The ready-made model already knows language. **Fine-tuning** means we train it a little more for our own problem. We show it pairs: a question and the passage that answers it.

> The model sees 64 pairs at a time. For each question, its own passage is right and the other 63 are wrong. The model changes its numbers a little, so that the right one comes closer and the wrong ones move away.

**In our project:** We made 39,011 pairs, and 38,605 are left after the leakage check. Half of the questions are in Devanagari and half in Roman. We will train on a free Kaggle GPU. **Method B is not trained yet**, so there are no results for it.

**Remember:** Half is Devanagari because a model that sees only Roman can forget Devanagari. Many questions were translated by machine, so some read badly.

## 4. Words of training

These four words often come up in questions.

| Word | Meaning |
|---|---|
| Epoch | One full pass over all pairs. We plan 2 |
| Batch | How many pairs the model sees at one time. We use 64 |
| Learning rate | How big each change is. Too big: it forgets. Too small: it learns slowly. We will test 0.00002 and 0.00005 |
| Seed | The starting number for random choices. We train with three seeds, to see if a good result was only luck |

## 5. Leakage: the exam paper must stay secret

If a student sees the exam paper before the exam, a high mark means nothing. In the same way, test questions must never be in the training data.

> Training question: संसारको सबैभन्दा अग्लो हिमाल कुन हो
>
> Test question: संसारको सबैभन्दा अग्लो हिमाल के हो
>
> They are almost the same, so the training one is removed.

**In our project:** A program compares every training question with the test and practice questions. More than 90% the same, and it is dropped. It dropped 406 pairs. If any are left, training stops.

**Remember:** There are three separate sets: **training** to learn, **development** to choose settings, and **test** for the final marks only. The check must run again when the real test is ready.

## 6. Joining two lists: Method C

Keyword search and meaning search give different kinds of points, so we cannot add their points. We use only the **place** in each list. This is called **reciprocal rank fusion** (RRF). Points = 1 ÷ (60 + place).

| Passage | Place in list 1 | Place in list 2 | Points |
|---|---|---|---|
| P1 | 1 | 50 | 1/61 + 1/110 = 0.0255 |
| P2 | 2 | 2 | 1/62 + 1/62 = **0.0323** |

**In our project:** P2 wins, because both lists agree on it. The number 60 comes from the first paper about RRF. It stops one single first place from deciding everything. We take the first 100 places from each list.

**Remember:** If one list is very bad, joining can make the result worse. Until Method B is trained, the demo joins Method A with the ready-made model, and that model reads the question after it is changed to Devanagari.

## 7. nDCG: the main mark

People mark each result: 2 = answers it, 1 = related, 0 = not related. A good result at the top is worth more, because people look there first. So each place has a weight: first 1, second 0.63, third 0.5, and so on.

> A search gives results with marks **2, 0, 1**.
>
> Its points: 2 × 1 + 0 × 0.63 + 1 × 0.5 = **2.5**
>
> The best possible order is 2, 1, 0: 2 × 1 + 1 × 0.63 + 0 = **2.63**
>
> nDCG = 2.5 ÷ 2.63 = **0.95**

**In our project:** We look at the first 10 results, so the full name is **nDCG@10**. 1 is a perfect order.

## 8. Two more marks

nDCG is the main one. Two others tell us different things.

| Name | Question | Example |
|---|---|---|
| Recall@100 | How many of all good passages are in the first 100? | There are 5 good ones and we find 4: 0.8 |
| MRR@10 | How early is the first good result? | It is in place 4: 1 ÷ 4 = 0.25 |

## 9. Is the difference real, or luck?

Imagine that Method A gets 0.62 and Method C gets 0.64. With only 100 questions, this could be luck. So we use statistics.

| Tool | What it does |
|---|---|
| Confidence interval | We pick questions at random again and again, 10,000 times, and see how much the score moves. We report it as a range, for example 0.58 to 0.66 |
| Significance test | We mix up the names of the two methods 10,000 times. If a difference this big almost never comes by luck, it is probably real |
| Holm correction | If you make many comparisons, one will look good by luck. So we use a stricter rule |

**In our project:** We will report these with every final score. The numbers above are invented.

**Remember:** “Not significant” does not mean “equal”. It means our test cannot show a difference.

## 10. Why this project exists: idea, gap and purpose

Shova works with Manish on the RAG and with Barosh on the research gap. Shova also proposed the idea and the purpose of LipiSetu. The idea, the gap and the purpose are three different things. Learn to explain each one.

| Word | Question | Our answer |
|---|---|---|
| Idea | What do we make? | A search that finds Nepali pages when you type in Devanagari, in Roman or mixed with English |
| Gap | What is missing today? | No Nepali search test of useful size has Roman queries typed by real people |
| Purpose | Why does it matter? | People can find Nepali information in the way they already type, and we learn which method works best |

**Remember:** Others have studied Roman queries in other languages. Say “**as far as we found**”, not “we are the first”. Barosh’s part explains the gap in more detail.

## Practice questions

**Why e5-small and not a bigger model?**

It must run on a normal computer without a GPU. A bigger model may be better, but it is slower.

**Why not simply count how many answers are right?**

Search gives a list. A good passage in place 1 helps more than in place 10, and nDCG measures that.

**Is meaning search always better than keyword search?**

No. For names and rare words, keyword search is often better. In one Nepali law study, BM25 beat a larger E5 model, 91% to 75%. So we test both and join them.

**Which method is the best?**

We do not know yet. The real test will show it. The numbers we have now are from practice questions.

## Test yourself

1. A search gives results with marks 0, 2, 1. Find the nDCG. (The best points are still 2.63.)
2. The first good result is in place 2. What is its MRR part?
3. Why do we train with three seeds?

### Answers

1. 0 × 1 + 2 × 0.63 + 1 × 0.5 = 1.76, and 1.76 ÷ 2.63 = 0.67.
2. 1 ÷ 2 = 0.5.
3. One training can be lucky. If all three give close scores, we can trust the result more.

**In this repository:** lipisetu/retrieval/dense.py and fusion.py, scripts/train_method_b.py, lipisetu/eval/
