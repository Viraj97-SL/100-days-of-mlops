# Module 9: CI/CD (Days 76-84)

Everything you have built so far depends on someone remembering to check it. This module hands the checking to a machine that never forgets, and then makes sure nobody can skip it.

## Who this is for

You can use Git at a basic level: clone, commit and push. You do not need any experience with CI. Every other term is explained when it first appears.

## The story

The **fraud-detector** is a small project that trains a model to spot suspicious card payments. Several people change it every week. Broken code reaches the main branch, results disappear, and nobody can say which model is in production.

Over nine days you give the project a safety system:

```mermaid
flowchart LR
  A["Change on a branch"] --> B["Checks: Days 76-78"]
  B --> C["Results kept: Days 79-80"]
  C --> D["Merge to main"]
  D --> E["Release: Day 81"]
  D --> F["Undo: Day 83"]
```

Day 82 tidies the workflow files. Day 84 locks the main branch, so that no change can go around the checks.

## What you need

- Git and Python 3.10 or later
- A free [GitHub](https://github.com) account
- The practice project in [`day-76-lint-and-test/start/`](day-76-lint-and-test/start/). [Day 76](day-76-lint-and-test/) shows how to set it up, and every later day builds on it

I did these labs on **Gitea**, a small Git website that a company can run on its own servers. Its automation system, Gitea Actions, uses the same syntax as **GitHub Actions**, so you can follow along on GitHub. These are the differences you will meet:

| | Lab (Gitea) | GitHub |
|---|---|---|
| Workflow folder | `.gitea/workflows/` | `.github/workflows/` |
| Artefact upload step | `actions/upload-artifact@v3` | `@v4` or later |
| `pip install --break-system-packages` | Needed on the lab's runner | You can drop it |

## What was checked

The `solution/` folders hold the lab's workflow files. I checked them with `actionlint`, a tool that finds mistakes in workflow files. The finished files were not run again in Gitea. I ran the local commands (training, tests, linting and Git) on a normal computer, but I did not run the practice project's workflows on GitHub. The branch protection script of Day 84 was tested against a real Gitea server.

## The lessons

| Day | Question it answers |
|---|---|
| [76](day-76-lint-and-test/) | How do I check every change without relying on memory? |
| [77](day-77-data-quality-job/) | A check is red. How do I find out why? |
| [78](day-78-test-matrix/) | How do I run several test suites at the same time? |
| [79](day-79-upload-artifacts/) | How do I keep the files that a run produced? |
| [80](day-80-repository-secrets/) | How do I give a workflow a password without publishing it? |
| [81](day-81-release-workflow/) | How do I turn a commit into a version that people can use? |
| [82](day-82-reusable-workflows/) | How do I stop copying the same steps between files? |
| [83](day-83-revert-a-merge/) | Something broken was merged. How do I undo it safely? |
| [84](day-84-branch-protection/) | How do I make sure nobody skips all of this? |
