# Results of the evals

## The assistant (`python -m evals.run`)

83 cases with 102 messages. The first two rows of the table are from before the secretary, with 63 cases. Each case has its own user and a clock that stands still. The check compares the plan in the database.

| Quick model, planning model | Right plan | Half of the quick answers under | 95% under | Output tokens |
|---|---|---|---|---|
| **Haiku low, Sonnet low** (used) | **63 of 63** (held out: 19 of 19) | 2.2 s | 4.8 s | 358 |
| Haiku medium, Sonnet medium | 62 of 63 (held out: 19 of 19) | 2.3 s | 5.5 s | 399 |

With the secretary (30 Dec), Haiku low and Sonnet low: **70 of 71** (held out: 21 of 21), half under 3.8 s, 95% under 6.3 s. The run before it had 69. The 8 cases of the secretary alone, three times each: 24 of 24. "Clear my whole day" and then "yes" sometimes leaves a task behind: 2 of 28.

With question cards and the preview of a new day (30 Dec), the same models: **82 of 83** (held out: 27 of 27), half under 2.7 s, 95% under 4.9 s. A plan of a whole day: half under 5.7 s, 95% under 6.6 s. The run before it had 79. It asked for the length of a dropped task instead of bringing it back. Now Claude sees what was dropped in the last hour, and the undo cases are right in 15 of 15.

More effort is not better here, only slower. One run for each setting, on a cloud computer, not on Oracle. The answers differ a little from run to run, so 63 of 63 doesn't mean that it is never wrong. An earlier run of the used setting had 62 right.

### What the evals changed

- An appointment on one date is a **pinned task**. Before, it was sometimes saved as a fixed time, which doesn't ring.
- If the server has to ask before a big removal, it takes back everything that this message changed. Before, "clear my day" and then "no" could lose two tasks.
- `add_tasks` and `answer_task` were missing.
- When the server refused to delete a whole day, Claude marked the tasks as skipped instead. Now three skips in one message need my yes, too, and the server takes them back until then.
- Something urgent that I only mention also becomes a task.

## The search (`python -m evals.search`)

40 questions, 20 notes and 5 texts.

| Search | recall@5 | MRR | Time |
|---|---|---|---|
| By meaning | 0.80 | 0.74 | 7 ms |
| By words | 0.60 | 0.55 | 3 ms |
| **Both, joined with RRF** | **0.95** | **0.83** | 9 ms |

Meaning alone misses names and codes such as `CS-501`. Words alone miss "tired after lunch" for "slow in the early afternoon".

I wrote the questions and the texts myself, so real ones may be harder.
