# Bhawana Ojha: website, server and test set

Boxes on the [project map](README.md#the-parts): **1 and 11**. Read the [shared ideas](README.md) first.

Bhawana explains **what happens when someone presses Search**, and **why our test can be trusted**. Every score in the paper depends on this test set.

## 1. Frontend, backend and API

The **frontend** is what you see in the browser. The **backend**, or server, is the program behind it. The **API** is the list of things the frontend can ask for. In a restaurant, the API is the menu: you order from it, and you do not go into the kitchen.

Browser (frontend) ⇄ Server (backend) ⇄ Engine (search)

| Address | What it asks for |
|---|---|
| /search | Give me passages for this question |
| /ask | Give me an answer with its source |
| /analyze | Show me the script of each word |
| /passage/ne18223-1 | Give me this one passage |
| /health | Are you working? |

**In our project:** The frontend is made with **React**, a tool for building pages from small parts. The backend is made with **FastAPI**, a Python tool for building APIs. We use Python there because our search code is also in Python.

**Remember:** The backend is kept small. It checks the request, calls the engine and sends the result back. The search itself is not inside it.

## 2. One search, step by step

This is the most likely question for you. Learn it in order.

1. The person types **nepal ko rajdhani k ho** and presses Search.
2. The browser sends the question to **/search** as JSON.
3. The server checks it. An empty question or an unknown method is refused with an error.
4. The server calls the engine. The engine reads the words and searches.
5. The server sends back passages in order, each with its title and a short text.
6. The page shows them. The **/ask** address gives the answer in the same way.

**In our project:** The slowest search took about 0.07 seconds in our speed test. Our limit is 2 seconds. That test measured the search only, not the internet or the page.

**Remember:** The server writes down how long each step took, but **not** what the person typed. This protects privacy.

## 3. The writing and judging tool

This is a second, separate website. It has two jobs: people **type queries**, and people **mark results**. Everything is saved in a **database**, a place that stores data in tables.

| Table | What it keeps |
|---|---|
| people | Code, consent, and date |
| writing | Who typed which query, and in which form |
| judging | Who gave which mark to which passage |

**In our project:** We use **SQLite**. The whole database is one file, and it needs no extra server. This is enough for a few people. Each person enters with a secret code. We store only a **hash** of it: a scrambled form that cannot be turned back.

**Remember:** SQLite is not good when thousands of people write at the same time. We do not have that many.

## 4. Building the test set

Each topic to search for is called an **information need**. It says what a person wants to know. Then different people type it in their own way.

| Form | Typed by | Example |
|---|---|---|
| Devanagari | 1 person | नेपालको राजधानी के हो |
| Roman | 2 people | nepal ko rajdhani k ho / nepalko rajdhaani ke ho |
| Mixed with English | 1 person | Nepal ko capital k ho |

**In our project:** 150 needs × 4 = **600 queries**. Two people type the Roman form, because we want to see how much spelling changes the result. 50 needs are used only to choose settings. The others are the real test.

**Remember:** If a person has seen the passage first, they copy its words, and the test becomes too easy. So people do not type queries for needs they have checked. **AI must not type them**, because we study how people type.

## 5. Pooling: we cannot mark everything

150 needs × 44,490 passages is more than 6 million pairs. Nobody can read that. So we take the **first 10 results of every method**, put them in one pile, remove copies, and mark only those. The pile is called a **pool**.

> Method A finds P1, P2, P3. Method C finds P2, P3, P9. The pool is P1, P2, P3, P9. We mark 4 passages, not 44,490.

**In our project:** Every method puts its results in the pool, so no method has an advantage.

**Remember:** A good passage that no method found is never marked. So we also report how many of the shown results were marked.

## 6. Fair marking: grades and blind judging

Each passage gets a mark: **0** not related, **1** related but does not answer, **2** answers the question. **Blind** means the judge does not know which method found the passage.

> Question: What is the capital of Nepal?
>
> 2: “काठमाडौं नेपालको राजधानी हो।”   1: a passage about the history of Kathmandu that does not say it is the capital.   0: a passage about a lake.

**In our project:** If a judge knew “this is from our Method C”, they might give a better mark without noticing it. Blind judging prevents this.

## 7. Cohen’s kappa: do two judges agree?

If two people only guessed, they would still agree sometimes. **Kappa** takes away this lucky part. 1 means full agreement, and 0 means no better than luck.

> Example with invented numbers and two marks, good and bad, for 100 passages. Both say good 40 times and both say bad 45 times, so they agree 85%. By luck alone they would agree about 50%.
>
> Kappa = (0.85 − 0.50) ÷ (1 − 0.50) = **0.70**

**In our project:** A second person marks 20% of the passages again. A kappa above about 0.6 is often called good.

**Remember:** A low kappa is not a reason to hide the number. It means the marking rules are not clear. We talk about the differences and make the rules better.

## Practice questions

**What is the difference between frontend and backend?**

The frontend runs in the user’s browser and shows the page. The backend runs on our computer and does the search. They talk through the API.

**Why did you not use a big database such as MySQL?**

Our tool has only a few users at a time. SQLite is one file, easy to copy and easy to back up.

**Students of your own team made the test. Is that not biased?**

It is a limit, and we write it in the paper. We make it smaller: nobody types a query for a need they checked, marking is blind, and a second person marks 20% again.

**Who wrote the 206 draft questions?**

The drafts were made with an AI tool, each from one passage. People choose and correct them. People type every test query and mark every result.

## Test yourself

1. The page opens, but every search shows an error. Which part should you check first?
2. Two judges agree 90% of the time, but kappa is low. How can this happen?
3. Method A finds P1, P4. Method B finds P4, P7. Which passages are in the pool?

### Answers

1. The backend. The page itself works, so look at /health and the server messages.
2. Most passages are marked 0. Then two judges agree often by luck alone, and kappa takes this away.
3. P1, P4 and P7. The copy of P4 is counted once.

**In this repository:** frontend/, backend/app.py, annotation/, docs/data/BENCHMARK_PLAN.md
