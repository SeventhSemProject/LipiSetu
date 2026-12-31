# Barosh Manandhar: Data Engineer (research and public data)

Boxes on the [project map](README.md#the-parts): **9, 10 and 13**. Read the [shared ideas](README.md) first.

Barosh explains **why this project is needed**, and **why some searches fail**. Barosh studies the gap with Shova and works closely with Manish on the RAG.

## 1. Research gap

A research gap is a question that nobody has answered well yet. To find one, you read what others did and look for what is missing. You cannot just say “nobody did this”. You must show where you looked.

| Work we found | What it shows | What is missing for us |
|---|---|---|
| Hindi, Tamil, Telugu (Dec 2026) | Typed in Roman, keyword search fell from 0.320 to 0.007 | Not Nepali |
| Small Nepali test by a company | Has Roman questions | Only 68 questions and 88 documents, so it is too easy |
| Planned Nepali benchmark | Many documents | Not released. Does not mention Roman queries |

**In our project:** We checked 67 sources and wrote down six gaps. The main one: no Nepali search test of useful size has Roman queries typed by real people.

**Remember:** Say “**as far as we found, by 30 December 2026**”. Do not say “we are the first”. Others have studied Roman queries in other languages.

## 2. Benchmark

A benchmark is a fixed test that everyone can use. It works like one exam paper for all students. If each student gets a different paper, you cannot compare their marks.

> A search benchmark has three things: the **texts** to search, the **questions**, and the **right answers** marked by people.

**In our project:** Our texts are 44,490 Wikipedia passages. Our questions are typed in Devanagari, in Roman and mixed with English.

**Remember:** A test on Wikipedia does not prove that the same is true for Facebook posts or law books. This is a limit, and we say it.

## 3. Human typing and machine typing

A computer program can turn Devanagari into Roman letters. It is fast and free, so many researchers use it instead of real people. But a program always spells in the same way. People do not.

| How छ is written | By people, in YouTube comments | By the two programs we use |
|---|---|---|
| x | 73.5% | 0% |
| ch | 18.1% | 100% |
| chh | 8.4% | 0% |

**In our project:** We search with both kinds of typing and compare the scores. If the scores are different, machine typing is not a fair replacement for people. This is our second research question.

**Remember:** Example with invented numbers: people 0.40, machine 0.55. Then a test that uses only machine typing makes the search look better than it really is.

## 4. Do the two tests agree on the winner? Kendall’s tau

There are two ways to compare people’s typing and machine typing. The first is the score. The second is the **order**: do both tests say that the same method is best? **Kendall’s tau** measures this. 1 means the same order, and −1 means the opposite order.

> Example with invented results. Typed by people: C, A, B. Typed by machine: A, C, B.
>
> Compare each pair of methods. C and A: different. C and B: same. A and B: same.
>
> Tau = (2 same − 1 different) ÷ 3 pairs = **0.33**

**In our project:** If tau is high, machine typing can still choose the best method, even when the scores are too high.

**Remember:** We compare only a few methods, so one change moves tau a lot. We use it to describe, not to prove.

## 5. Asking the public: consent and privacy

**Consent** means people know what we collect and why, and they agree. **Privacy** means nobody can find out who wrote an answer.

> Someone types a phone number inside an answer. We remove it before we use or share the data.

**In our project:** The form asks for agreement first. People can ask us to delete their answers until 10 January 2027. The form is for studying spelling. Its search queries are never used to train a model.

**Remember:** People who fill in the form are mostly friends and students, so they do not stand for all of Nepal. This is called **sampling bias**.

## 6. Error analysis

A score tells you **how much** fails. Error analysis tells you **why**. For us, a **failed search** means: the Devanagari question finds a good passage in the first 10, but the Roman one does not. If both fail, spelling is not the reason. We take the failures one by one, give each cause a label, and count.

| Label | What goes wrong | Example |
|---|---|---|
| VOWEL | Short and long vowel look the same | din → दिन (day) or दीन (poor) |
| RETRO | ट and त are both typed t | tal → ताल (lake) or टाल (pile) |
| ASPIR | The h sound is left out | खाना (food) typed as kana |
| SCHWA | The silent “a” is typed or dropped | सगरमाथा → sagarmatha or sagaramatha |
| ENGLISH | An English word inside a Nepali query | Everest ko height |
| NAME | Name of a person or place is misread | A village name nobody spells the same way |

**In our project:** After the real test, we label the failed searches in this way. It answers our fourth research question: which spelling habits cause failures?

**Remember:** One failure can have two causes, and two people may choose different labels. So we follow one written guide, and there is a label for “unsure”.

## Practice questions

**How do you know nobody did this before?**

We cannot be 100% sure. We searched arXiv, ACL Anthology, FIRE, Hugging Face, GitHub and more. We opened 67 sources and wrote down what each one did and did not do.

**The December 2026 paper did the same thing. So what is new?**

It studied Hindi, Tamil and Telugu, and its Roman text was made by machine and checked by people. In our test people type from the start, at least two people type each question, and the language is Nepali.

**What is a citation, and why do you need it?**

It says whose paper an idea or number came from. Without it, we would show other people’s work as our own.

**What if Roman queries work fine?**

That is also a result. On the small company test, strong models lost almost nothing. We will report what we find.

## Test yourself

1. Someone types “tal” and gets pages about टाल, not ताल. Which label fits?
2. Why is it a problem if only university students fill in our form?

### Answers

1. RETRO, because ट and त are both typed as t.
2. Young people who type a lot may spell differently from others. The result may not be true for everyone (sampling bias).

**In this repository:** docs/research/gap_report.md, references.bib, error_taxonomy.md
