# Bishesh Marasini: architecture, data and system

Boxes on the [project map](README.md#the-parts): **7 and 8**. Read the [shared ideas](README.md) first.

Bishesh explains **how all the parts fit together**, **where the data comes from**, and **how we know the system works**. The RAG is built on top of this architecture.

## 1. Architecture: slow work first, fast work later

Architecture is the plan of a system: its parts, and what each part gives to the next. Our plan has two halves. The slow work is done once. The fast work is done for every search.

| Half | How often | Steps |
|---|---|---|
| Before anyone searches | Done once, slow | Wikipedia copy → clean the text → 44,490 passages → search indexes |
| When someone searches | Every time, fast | Question → read the words → look in the indexes → passages and answer |

**In our project:** An **index** is the passages, prepared for fast search. For keywords it is like the index at the back of a book: look up the word, go to the page. Our slowest search took about 0.07 seconds.

**Remember:** If the passages change, the indexes must be built again.

## 2. The engine: one search for everyone

The **engine** is the code that calls each step in the right order: read the words, search, join, answer.

> Think of a cook with a recipe. Each step is done by a different tool, but the cook knows the order.

**In our project:** The website and the scoring use the same search. If not, we could measure one system and show another.

**Remember:** In the demo, if Method C fails, the engine tries Method A, and then plain BM25. This is a **fallback**. In the scoring we do **not** allow it, because Method C would then get marks for the work of Method A.

## 3. Contracts: agreeing on the shape of data

Five people build different parts. A **contract** says exactly what one part gives to the next: the names and the types. We write data as **JSON**, a simple text format with names and values.

> `{ "query": "nepal ko rajdhani k ho", "method": "A" }`
>
> If someone sends `"question"` instead of `"query"`, the check stops it and says what is wrong.

**In our project:** Each kind of file and message has a contract, such as passage, query and mark.

**Remember:** Changing a contract affects everyone, so the team must agree first.

## 4. From Wikipedia to passages

A long article is hard to search: the answer may be one sentence in ten pages. So we cut articles into short pieces, called **passages**. This is also called **chunking**.

| Step | What happens |
|---|---|
| Take one copy | Nepali Wikipedia of 1 December 2026, 29,997 articles |
| Clean | Remove tables, references, picture lists and very short articles |
| Cut | At the end of a sentence, never in the middle. Most have 100 to 200 words |
| Drop | Copies, and text that is mostly not Devanagari |
| Result | **44,490 passages from 20,580 articles** |

**In our project:** Each passage has its own ID. For example, **ne18223-1** is article number 18223, passage 1. It also keeps the link to its article, because the Wikipedia licence (CC BY-SA) says we must name the source.

**Remember:** Too short, and the passage loses its meaning. Too long, and it has many topics. Facts that are only in tables are lost.

## 5. Spelling list and spelling noise

To train a model for Roman Nepali, we need many Roman questions. We make them by machine. But machine spelling is too clean. So we add **noise**: small changes that copy how people really type.

| Clean | With noise | Rule |
|---|---|---|
| nepala | nepal | Drop the last silent “a” |
| raamro | ramro | Write a long vowel as short |
| chha | xa | People often type छ with x |

**In our project:** The size of each change comes from counting real comments. We have 9,988 Roman spellings of 7,890 words. Clean machine spelling covers 67% of the words people typed. With noise it covers 86.6%.

**Remember:** The noise was made from the same comments that we compared it with, so this is not proof. The real test is the queries typed by people.

## 6. Making it repeatable: versions, Docker and CI

**Reproducible** means another person can run our work and get the same result.

| Tool | What it does |
|---|---|
| Fixed versions | The same Wikipedia copy and the same version of each library |
| Git | Remembers every change, who made it and when |
| Docker | Packs a program with everything it needs, so it runs in the same way on another computer |
| CI | On each change, GitHub automatically runs our tests and starts the demo. A red mark means something broke |

**In our project:** We also write down each big decision and its reason in a short file, called a **decision record**. There are eight.

**Remember:** CI uses a small sample of 500 passages, because the full data is too big for GitHub. So passing CI does not prove that the full system is fast or good.

## Practice questions

**Why Wikipedia and not news or Facebook?**

Wikipedia is free to use and share, it covers many topics, and everyone can check it. News is protected by copyright, and Facebook does not allow collecting its data in this way.

**Why did you not build your own language model?**

It needs far more data, time and computer power than a student team has. Our new part is the test and the fair comparison, so we use good ready-made models.

**What is the difference between Docker and a virtual machine?**

A virtual machine runs a whole operating system. Docker packs only the program and what it needs, so it is smaller and starts faster.

## Test yourself

1. In a live demo, Method C stops working. What will the user see?
2. A friend runs our code and gets different numbers. Name two things to check.
3. Why do we cut articles at the end of a sentence?

### Answers

1. Results still come. The engine uses Method A, or BM25 if that also fails.
2. The version of the data and the version of the libraries. Also the random seed, if a model was trained.
3. Half a sentence has no clear meaning, so it is hard to find and hard to read.

**In this repository:** docs/architecture/, docs/data/DATA_CARD.md, lipisetu/pipeline/engine.py, contracts/
