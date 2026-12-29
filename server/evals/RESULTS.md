# Results of the evals

## The assistant (`python -m evals.run`)

63 cases with 67 messages. Each case has its own user and a clock that stands still. The check compares the plan in the database.

| Quick model, planning model | Right plan | Half of the quick answers under | 95% under | Output tokens |
|---|---|---|---|---|
| Haiku low, Sonnet low | **62 of 63** (held out: 19 of 19) | 2.2 s | 4.5 s | 345 |

Before that, with a bug in `add_tasks`, low and medium effort were compared on the same 62 cases: 56 right with low, 53 with medium, and medium needed 23% more output tokens. So low is used.

The one wrong case was a dentist appointment in the middle of another task. The assistant made that task 15 minutes shorter and said so. The check now accepts that, because its rule is "nothing may get lost silently".

One run for each setting, on a cloud computer, not on Oracle. The answers differ a little from run to run.

### What the evals changed

- An appointment on one date is a **pinned task**. Before, it was sometimes saved as a fixed time, which doesn't ring.
- If the server has to ask before a big removal, it takes back everything that this message changed. Before, "clear my day" and then "no" could lose two tasks.
- `add_tasks` and `answer_task` were missing.

## The search (`python -m evals.search`)

40 questions, 20 notes and 5 texts.

| Search | recall@5 | MRR | Time |
|---|---|---|---|
| By meaning | 0.80 | 0.74 | 7 ms |
| By words | 0.60 | 0.55 | 3 ms |
| **Both, joined with RRF** | **0.95** | **0.83** | 9 ms |

Meaning alone misses names and codes such as `CS-501`. Words alone miss "tired after lunch" for "slow in the early afternoon".

I wrote the questions and the texts myself, so real ones may be harder.
