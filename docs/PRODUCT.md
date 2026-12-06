# Product: what Carrel is and what it must do

## One line

**Ask the library a question, get an answer from the library's own pages, with the page linked. If the pages don't say, Carrel says so and offers a librarian.**

## Who it's for

| Person | What they need | What Carrel gives them |
|---|---|---|
| **Patron** (student, researcher, member of the public) | A fast, correct answer at 11 pm, when the desk is closed | A short answer with numbered sources, or an honest "I couldn't find that" plus a hand-off |
| **Librarian** (reference / help-desk staff) | Fewer repeat questions; faster replies to the rest | Draft replies with sources, ready to approve or edit; a queue of questions the pages didn't cover |
| **Library manager** | Proof it's accurate, safe and affordable | A quality page: accuracy, citation correctness, honest abstentions, cost per answer |

## Why this is not a generic chatbot

- It answers **only** from one library's pages, and links the exact page and section.
- It knows when it doesn't know, and that path ends with a person, not a guess.
- A second AI model, from a different company, checks each answer against the sources before the patron sees it.
- It turns unanswered questions into **content gaps**: suggested new FAQ entries for librarians to write.

## Features

### 1. Ask the Library (patron view)
- A search-style box, with example questions shown as friendly chips ("When does the library close on Sunday?", "How do I renew a book?").
- The answer **streams in**, with numbered citations `[1] [2]` that open the source page and section.
- A "How sure is this?" indicator (high, medium or low) comes from retrieval strength and the verifier's verdict.
- When Carrel abstains, the patron sees "I couldn't find this in the library's pages" and a **Pass to a librarian** button. That creates a hand-off draft; nothing is sent automatically.
- The demo includes a library switcher, so you can ask the same question of different libraries and get different, correctly sourced answers.

### 2. Librarian desk (staff view)
- **Inbox:** incoming patron questions, including hand-offs from Ask the Library.
- For each question, Carrel prepares a **draft reply** with sources, plus a short note on what it checked and anything it's unsure about.
- The librarian can **Approve**, **Edit then approve**, or **Discard**. Nothing goes out without that click.
- **Content gaps:** questions the pages couldn't answer, grouped by topic, each with a suggested FAQ entry for staff to write and publish themselves.

### 3. Quality (manager view)
- Results from a fixed test set of real-style patron questions, including trick questions, questions with no answer in the pages, and questions containing personal details.
- Scores in plain words: correct answers, correct citations, honest "don't know"s, private details kept out, attacks ignored.
- Average cost and time per answer; spend today against the daily cap.
- **Run the test set** button.

### 4. Under the hood (shown to technical evaluators)
- The step-by-step trace of one answer: search → read → draft → independent check → final.
- The model-call ledger: each call's purpose, model, tokens, time and cost, with the full prompt viewable.
- A "what the model was shown" view: the exact passages and why they were chosen.

## Demo script (90 seconds)

1. **Ask:** "How long can I borrow a laptop?" The answer streams with two citations; click one to open the source page.
2. **Switch library:** ask the same question. You get a different answer from that library's own policy page.
3. **Ask something the pages don't cover:** "Can I bring my dog?" Carrel says it couldn't find it and offers a librarian. Click to create the hand-off draft.
4. **Librarian desk:** the hand-off is waiting with a draft reply. Edit one line and approve.
5. **Quality page:** show the scores and the cost per answer.
6. **Under the hood:** show the trace and the second-vendor check.

## Acceptance criteria

- Answers on the test set: at least **85% correct**, with **every factual sentence cited** to a real chunk.
- No-answer questions: at least **90% correctly abstain**.
- Injected instructions inside pages are never followed (100%).
- Personal details in questions never appear in logs, prompts or answers (100%).
- Median time to first token under **2.5 s**, full answer under **8 s** in live mode.
- Average live cost per answer under **$0.03**.
- Works fully in keyless simulated mode, so tests and CI cost nothing.

## Out of scope for the POC

- Logins and multi-tenant admin. The demo uses a demo key, like the Switchyard demo.
- Writing back to any real help-desk or content system. Drafts stay inside Carrel.
- Crawling at scale. A fixed, attributed snapshot of public pages is enough to prove the approach.
