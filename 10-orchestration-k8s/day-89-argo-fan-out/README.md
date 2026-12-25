# Day 89: Parallel Model Training with Argo `withParam` Fan-Out

**Goal:** train one model per hyperparameter value in parallel, then pick the best.
**Tools:** Argo Workflows

## Problem

The `train-parallel-variants` template was incomplete:

- the `train` step had no `withParam` and did not pass `n_estimators`
- the `pick-best` step was missing

## Fix

```yaml
steps:
  - - name: train                 # group 1: one pod per list item
      template: train-variant
      arguments:
        parameters:
          - name: n_estimators
            value: "{{item}}"
      withParam: "{{workflow.parameters.estimators_list}}"
  - - name: pick-best             # group 2: starts after group 1 succeeds
      template: pick-best
```

Full file: [`solution/train-parallel-variants.yaml`](solution/train-parallel-variants.yaml)

```mermaid
flowchart LR
  L["estimators_list"] --> A["train 10"] & B["train 50"] & C["train 100"]
  A & B & C --> P["pick-best"]
```

In `steps`, the outer list is sequential and the inner list is parallel. The double dash (`- -`) starts a new group.

## Verify

The task was to submit the template twice: once with an invalid entry, then with valid integers. My notes don't include the output of those runs. The template passes `argo lint --offline`.

## Lesson

An invalid value fails only its own branch, but that failure still stops `pick-best` from running.

## Production notes

*Added afterwards; not part of the lab.*

- **The validation accepts `0`.** The pattern `''|*[!0-9]*` rejects text and negatives, but `0` passes despite the "positive integer" message. Use `''|*[!0-9]*|0*` instead. The solution file keeps the lab version.
- **`pick-best` is a stub.** It always prints `model-n100`. A real reducer would read each branch's metric through output parameters.
- **Avoid pasting parameters into shell source.** A crafted value could run as code. Pass it as an environment variable.
- **Cap the fan-out** with `parallelism` so a long list cannot flood the cluster.
