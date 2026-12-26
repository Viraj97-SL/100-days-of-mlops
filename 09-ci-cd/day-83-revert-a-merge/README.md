# Day 83: Revert a Broken ML Release via the Gitea Revert Button

**Time:** 45 minutes · **Tools:** Git, GitHub or Gitea

## What you will learn

- Three ways to undo a change, and which one is safe on a shared branch
- What a merge commit is, and why reverting one needs `-m 1`
- How to do a revert in the browser and in the terminal
- A trap: why merging the same branch again brings nothing back

## The problem

It is release day, and everybody is in a hurry. An administrator merges a pull request called "Add speculative hashing scaffold" without a review. It contains code that breaks a linter rule.

Now `main` is red. Every new pull request starts from a broken base, so all of them look broken too. The release cannot go out.

The author is not available, and nobody understands the change well enough to repair it quickly. So the team decides to take it out again. Their rules are:

- nobody may rewrite the history of `main`
- the undo must go through a pull request with checks, like every other change

You are done when a second pull request, with a title that starts with "Revert", is merged and `main` is green again.

## Theory

### First restore, then repair

When something shared is broken, there are two ways forward. **Roll forward** means writing a fix. **Roll back** means returning to the last state that worked.

A fix written under pressure is new, untested code. The old state is known to work. So roll back first, and look for the cause afterwards, calmly.

### Three ways to undo

| Command | What it does | On a shared branch |
|---|---|---|
| `git revert` | Adds a **new** commit that does the opposite | Safe |
| `git reset` | Moves your branch back, as if the commits never happened | Only for your own, unpushed work |
| `git push --force` | Replaces the server's history with yours | Dangerous |

Think of a bookkeeper. When an entry is wrong, they do not tear out the page. They write a second entry that cancels the first. Everyone can see the mistake, the correction and the dates. That is `git revert`.

A force-push tears out the page. Colleagues who already have the old commits now have a different history. If they push again, the bad change may come back. If somebody added work in the meantime, that work can disappear.

### What is a merge commit?

A normal commit has one **parent**: the commit before it. A **merge commit** joins two lines of work, so it has two parents.

```mermaid
flowchart LR
  A["Settings (parent 1)"] --> M["Merge commit"]
  B["Hashing (parent 2)"] --> M
  A --> B
```

To undo a commit, Git compares it with its parent and does the opposite. With two parents, Git must know which one to compare with:

- **Parent 1** is the branch that you merged **into**, here `main`.
- **Parent 2** is the branch that you merged, here the feature.

`-m 1` means: "Treat parent 1 as the main line. Keep that side and remove what the other side brought." This is almost always what you want.

### Reverting does not erase

After the revert, the **files** are as before. The **history** still contains the merge and the revert. That is good for finding out what happened, but it has a surprising effect, which you will see below.

One more limit: reverting code repairs code. It does not take back a published image, a registered model or changed data. For those, you need your own plan, such as pointing production back to the previous version from [Day 81](../day-81-release-workflow/).

## Step by step

You can do this with Git alone, in an empty practice folder.

### 1. Create the accident

```bash
mkdir ~/revert-practice && cd ~/revert-practice
git init -b main
echo "threshold = 0.5" > model.txt
git add . && git commit -m "Add model settings"

git switch -c add-hashing
echo "import os" > hashing.py
git add . && git commit -m "Add hashing"

git switch main
git merge --no-ff -m "Merge add-hashing" add-hashing
```

`--no-ff` ("no fast-forward") tells Git to create a merge commit even when it could do without one. The merge button on GitHub and Gitea does the same by default.

### 2. Look at the history

```bash
git log --oneline --graph
```

```text
*   84d345b Merge add-hashing
|\
| * 34c0dea Add hashing
|/
* a4fbbc5 Add model settings
```

Your identifiers will be different. Now ask for the parents of the merge:

```bash
git show --no-patch --format=%p HEAD
```

```text
a4fbbc5 34c0dea
```

The first is `main`, the second is the feature.

### 3. Try the obvious command

```bash
git switch -c revert-hashing
git revert --no-edit HEAD
```

```text
error: commit 84d345bd7370a323ce6e1f6b75902f0bf11ad6a1 is a merge but no -m option was given.
fatal: revert failed
```

`--no-edit` accepts the standard commit message. The error is Git's question: which parent?

### 4. Answer the question

```bash
git revert --no-edit -m 1 HEAD
ls
```

```text
[revert-hashing 57b8dab] Revert "Merge add-hashing"
 1 file changed, 1 deletion(-)
 delete mode 100644 hashing.py
model.txt
```

The unwanted file is gone, and `model.txt` is untouched. Notice that we work on a **new branch**. In a real project, you would now push it and open a pull request, so that the checks run before `main` changes:

```bash
git push -u origin revert-hashing
```

### 5. The same in the browser

| Website | Where to find Revert |
|---|---|
| GitHub | On the page of the merged pull request, near the bottom |
| Gitea 1.22 | On the page of the **commit**: open the merge commit, then **Operations**, then **Revert** |

Both can put the revert on a new branch for a pull request. Check that the title starts with "Revert", wait for green checks, and merge.

### 6. Check `main`, not only the pull request

After the merge, the workflow runs again on `main`. Only when **that** run is green have you finished.

## What went wrong for me

My instructions said: open the merged pull request, scroll down, and click **Revert**. I looked everywhere, and there was no such button, only **Delete Branch**.

It was not on that page. The lab used Gitea 1.22, where the button is on the commit page, under **Operations**. I learnt that only later, from [KodeKloud's published solution](https://github.com/kodekloudhub/100-days-of-mlops-solutions). In the lab, I changed to the terminal way from steps 3 and 4.

Then I got stuck a second time. The **Pull Requests** link in Gitea's top bar shows requests from all projects, and it has no button to create one. You must open the repository first, and then use **its** Pull Requests tab.

My notes end before the final merge, so I cannot show the last green run. What I took from it: buttons move between versions, but the idea stays the same. If you know that you need a new branch, a revert commit and a pull request, a missing button cannot stop you.

## The trap: merging the branch again

A week later, the author has finished the feature, or you find out that the change was fine after all. You want it back. Merge the revert into `main`, and then merge the old branch again:

```bash
git switch main
git merge --no-ff -m "Merge revert-hashing" revert-hashing
git merge add-hashing
ls
```

```text
Already up to date.
model.txt
```

Nothing came back, and there is no error. Git merges **commits**, and it sees that the commit "Add hashing" is already in the history of `main`. It does not matter that a later commit removed the file.

This is worse when the author adds a small fix to the old branch. Then only the **new** commit is merged, and the rest stays missing. You get half a feature.

The solution sounds strange but works: **revert the revert**.

```bash
git switch -c bring-back
git revert --no-edit revert-hashing
ls
```

```text
[bring-back d961ba9] Reapply "Merge add-hashing"
hashing.py
model.txt
```

No `-m` is needed, because the revert was a normal commit with one parent. Recent versions of Git call the result "Reapply". Now add the fix on this branch and open a pull request. The other way is to write the change again as new commits.

## Common mistakes

| Mistake | Result |
|---|---|
| `git push --force` on `main` | Colleagues' work can disappear |
| `-m 2` instead of `-m 1` | You keep the feature's side and undo the wrong one |
| Reverting directly on `main` | The undo is not checked. It can also break something |
| Repairing the old branch and merging it again | Only the new commits arrive |

## In real projects

- **Write down why.** Add the reason and a link to the failure to the revert's description. In a year, nobody will remember.
- **Keep pull requests small.** A small one can be reverted cleanly. A large one takes good changes with it, and later work may depend on it.
- **Practise it** on a quiet day. The first revert of your life should not be during an incident.
- **Ask how it was possible.** The cause here was not the code. It was a merge without a review and with a red check. [Day 84](../day-84-branch-protection/) makes that impossible.

## Check your understanding

<details>
<summary>1. You committed something wrong on your own branch and have not pushed. Reset or revert?</summary>

Both work. `git reset` is fine here, because nobody else has seen the commit, so no shared history changes.
</details>

<details>
<summary>2. What does the 1 in <code>-m 1</code> mean?</summary>

Parent number 1, the branch you merged into. Git keeps that side and removes what the other side brought.
</details>

<details>
<summary>3. You reverted a merge. The author fixed the old branch, and you merged it, but most of the feature is missing. Why?</summary>

The old commits are already in the history, so Git merges only the new one. Revert the revert first, and then add the fix.
</details>

## Exercises

1. Do the whole practice, including the trap. Before each command, say what `ls` will show.
2. After the revert, add a commit to `add-hashing` that creates a second file, and merge the branch. Which files do you have?
3. On GitHub, merge a small pull request in your practice project and revert it with the button. Look at the commit that it creates.

## Summary

On a shared branch, undo by adding a commit that does the opposite, never by rewriting history. A merge has two parents, so tell Git which side to keep with `-m 1`. The old commits stay in the history, so to bring the change back, revert the revert.

**Next:** [Day 84](../day-84-branch-protection/) makes sure that this accident cannot happen again.
