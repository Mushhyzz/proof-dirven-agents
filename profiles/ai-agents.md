# Profile: ai-agents

## When to use

Cards that change a product feature built on a model or an agent: prompts, tools, retrieval, routing, model or provider choice, graders. Not for using an agent to write ordinary code; that is the core method.

## Extra Definition of Done

- **Evals.** The behavior is covered by evals with fixed inputs and graders, run several times because outputs vary (see [docs/measuring.md](../docs/measuring.md)). A change ships only if the evals do not get worse.
- **Traces.** Each run records its prompts, tool calls, tool results and final answer in a trace you can read after the fact, with a run id. Personal data in traces follows the same rules as in logs.
- **Cost per task.** Tokens or money per task are measured, with a median and a worst case, and a budget per task enforced in the code.
- **Output quality graders.** Prefer code graders (schema, exact match, a test), then rules, then a model as judge. A model judge is itself checked against human labels on a small sample.
- **Prompt and version tracking.** Prompts, tool definitions and model identifiers are versioned in the repository, and every trace and eval result records which versions produced it.
- **Failure behavior.** The feature has a defined behavior when the model times out, refuses, returns malformed output or hits a limit.

## Extra verify checks

```
# [ai-agents] prompts-versioned | ./scripts/check-prompt-versions.sh
# [ai-agents] eval-smoke        | python3 scripts/evals.py run --label verify --only E-10 --repeat 3
# [ai-agents] budget            | ./scripts/check-task-budget.sh
```

## Card template additions

```
| Profiles | ai-agents |

Prompts / tools / model changed: <list, with versions>
Evals run: <labels, repeats, success and spread>
Cost per task: <median / worst, budget>
Graders used: <code | rule | model judge (validated how)>
Failure behavior: <timeout / refusal / malformed output>
```

## Evals to add

- A capability eval for the new behavior and a regression eval for what it used to do.
- An eval with a malformed or hostile input that must be refused or escalated.
- A cost eval: a fixed task with a budget, failing when the cost doubles.
