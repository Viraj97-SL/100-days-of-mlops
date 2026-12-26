# Module 5: Features, Secrets and Data Quality (Days 41-49)

A model needs three things from the world around it: the right **inputs**, safe **passwords**, and **data that can be trusted**. This module covers one tool for each: Feast, HashiCorp Vault and Great Expectations.

## Who this is for

You can run a Python script and create a virtual environment ([Day 1](../01-foundations/day-01-virtual-environments/)). It helps to know what training a model means ([Module 4](../04-training/)). You do not need to know anything about feature stores, security or data testing.

## The story

The fraud-detection model from the earlier modules works, but three problems keep coming back:

1. **It is good in tests and worse in real life.** The training data was built one way, and the live service builds its inputs another way. Days 41-43 fix this with a feature store.
2. **The tracking server's password sits in a script.** Anyone who can read the code can read the password. Days 44-45 move it to a safe place and decide who may read it.
3. **Bad data reaches training, and nobody notices for days.** Days 46-48 write down what good data looks like and block everything else.

Day 49 joins the last two into one release process.

## What you need

- Python 3.10 or later, and a terminal
- For Days 41-43: `pip install feast pandas`
- For Days 44, 45 and 49: Docker, `curl` and `jq`
- For Days 46-49: `pip install great_expectations pandas`

Use one virtual environment for Feast and another for Great Expectations. Both bring many libraries with them, and keeping them apart avoids version conflicts.

## The lessons

| Day | Question it answers |
|---|---|
| [41](day-41-feast-training-set/) | How do I build training data without looking into the future? |
| [42](day-42-feast-feature-view/) | How do I describe my features so that everyone uses the same ones? |
| [43](day-43-feast-online-store/) | How does a live service get those features quickly? |
| [44](day-44-vault-secrets/) | Where should a password live, if not in the code? |
| [45](day-45-vault-approle/) | How does a program prove who it is, and read only what it needs? |
| [46](day-46-data-quality-expectations/) | How do I write down what good data looks like? |
| [47](day-47-debug-failing-checkpoint/) | A check failed. Is the data wrong, or the rule? |
| [48](day-48-blocking-ci-gate/) | How do I make sure nobody can skip the check? |
| [49](day-49-secrets-quality-capstone/) | How do all these parts work together in one release? |

## One thing to watch for

Many failures in this module are **silent**. A command prints no error, ends normally, and has done nothing, or has done the wrong thing. Each lesson shows you how to look at the result, not only at the message.

**Start here:** [Day 41](day-41-feast-training-set/)
