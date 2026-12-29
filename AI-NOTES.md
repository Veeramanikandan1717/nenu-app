# AI notes

## Tools I used

- **Claude Code** (Claude Opus 5.5) in VS Code. I used it to plan the build, write the code, run the tests, and check the app with screenshots. Most of the code was written by it, under my direction, one milestone at a time.
- **Emergent** (emergentagent.com) to design the UI mock screens. I gave it a UI brief that Claude Code wrote from the data, and I used its design as the target for the frontend.


## What I decided myself before asking

- **Python (FastAPI) for the backend,** because it's my strongest language and I have to defend the code.
- **Both start options:** Docker for the one command, plus `npm start` for anyone without Docker.
- **The AI does not commit.** I initialised the repo through it but kept every commit and push to myself, so the history is mine.
- **A written plan before any code,** with a requirement checklist, milestones, a deviation log (every time the build differs from the plan, with the reason) and a change log. This is `PLAN.md`.
- **Work in milestones,** following the brief's "thin line first" rule. Before each milestone the AI tells me what it will build, and after it, what it built. Nothing moves on until I say "start milestone N".
- **Get the UI from a separate design tool,** not invent it inside the code. I asked for a brief listing all the data and what each screen must show, then produced the mock myself.
- **The API must support pagination, sorting and filtering,** and I wanted to know how it would do this before it was built.
- **Add backend caching.**

The many detailed choices after that were mostly the AI's recommendations, which I accepted in one go ("go with your recommendations"): how transfers and refunds count, the category list, stable ids for reloads. Examples are integer paise, matching bill payments, and corrections kept in their own table. I went through them before accepting. The ones I can explain are the ones in DESIGN.md.

## Main instructions, as I wrote them

**1. Understand the brief before building anything**
```
Read both data files fully before proposing anything. List every line that is not clean,
every place the two files disagree (units, signs, dates, names), and every transaction that
moves money without being income or spending. For each, propose how to handle it and what
you would reject. Don't write code yet.
```
*Intent:* get the requirements and the open questions on the table first, not code.

**2. Set the constraints**
```
my strength is python .
do the docker setup . as well as give the option to run via npm start also .
dont run any commit . just initialize the git .https://github.com/Veeramanikandan1717/nenu-app.git this is the repo we need to add push the code . and first let me know what needs to be decided . since i have given some answer from your questions
```
*Intent:* a stack I can defend, two ways to start the app, and the commit history kept in my hands.


**Start with the data, not the code**
```
Read both data files fully before proposing anything. List every line that is not clean,
every place the two files disagree (units, signs, dates, names), and every transaction that
moves money without being income or spending. For each, propose how to handle it and what
you would reject. Don't write code yet.
```


**Make reloading safe a hard rule, with a test**
```
Loading the files twice must not change any number, and a user's category correction must
survive every reload. Explain how you will guarantee both (ids, where corrections are stored),
then write a test that loads twice and compares all totals before you build anything else.
```


**Make the app prove its own numbers**
```
The bank file has a TOTAL row. After cleaning, our debits, credits and closing balance must
match it exactly. Store money as integer paise. Fail the import loudly if they don't match.
```

**Accept the defaults, but check the API shape**
```
go with your recommendations .
give me how the api's folder and files structures are and is supports the pagination or infinite scroll and sorting and applying the filters
```
*Intent:* see the API structure, and how paging, sorting and filtering would work, before any of it was built.

**Plan, track deviations, and separate the UI design**
```
yes start milestone 1 . and after the implementation . just let me know what we have implemented . and create. the full plan md file. to track the changes and plan deviation monitoring . before implmenting the milestone . first let me know what we are going to implement and how are we desiging the UI . if you need any good looking UI i can get the screens from other UI specialized . you just give me the md file what are all the data we have and what need to be shows in the UI so that i can give this file to the tool and get the mock screen .
```
*Intent:* a written plan with a deviation log, a summary before and after each milestone, and a UI brief I could give to a design tool.

**Build the thin line**
```
start milestone 1 now but dont commit the changes
```

**Bring in the design, and ask for caching**
```
https://ledger-view-47--9fzsxbcc.preview.emergentagent.com/?utm_source=share
check this for UI components and wireframes which i designed using the React Components and I need to add the caching mechanisms using the caching keys in the API's to reduce the DB hit in  the backend
```

**Stay in small steps I can review**
```
Work milestone by milestone. Before each one, tell me what you will build and what you are
leaving out. After it, tell me what changed, what differs from the plan and why, and the
commit message. Don't commit.
```

**8. Approve the review and continue**
```
yes go with your mock changes and add /api/dashboard, start milestone 2
```

After that, one milestone at a time: `start milestone 3`, `start milestone 4`, `start milestone 5`, `start milestone 6`. I read the summary of each one before starting the next.



## Where the AI was wrong, and how I noticed

**It got the count of unlabelled card entries wrong.** Its first summary of the data, in `PLAN.md`, said about 25 card entries have no `label`. I noticed it , That mattered, because unlabelled entries fall back to our own rules or to "Other". So I had it check, and the real number is 39. I re-counted it myself:

```
python3 -c "import json;print(sum(1 for t in json.load(open('data/credit-card.json'))['transactions'] if not t.get('label')))"
39
```


What I took from it: the AI states numbers about the data with confidence even when it has estimated them. Since then I check its figures against the files or its tests. For example, the cleaned bank totals are tested against the file's own TOTAL row, so the app checks itself on every load.

Other mistakes it made and caught with its own tests (I didn't find these myself):
- Its first cache key used only a version number, so a recreated database could have been served another database's cached results. A test that compared two databases showed this, and a random database id was added to the key.
- A test expected 124 Groceries rows and got 125, because it had left one of its test corrections in the database.

