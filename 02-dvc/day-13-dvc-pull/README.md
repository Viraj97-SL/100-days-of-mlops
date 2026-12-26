# Day 13: Pull DVC-Tracked Data from Remote

**Time:** 35 minutes · **Tools:** DVC, SeaweedFS (optional)

## What you will learn

- What a fresh clone contains, and what is missing
- What `dvc pull` does, step by step
- What access keys are, and why they must stay out of Git
- How `.dvc/config` and `.dvc/config.local` work together

## The problem

A new team member starts today. They clone the fraud-detection repository, open `data/raw/`, and find a tiny file, `transactions.csv.dvc`. There is no `transactions.csv`.

They run `dvc pull`, the command that should fetch it, and it fails. The address of the storage is correct, and you know that the data was pushed. But the storage server does not let them in, because it does not know who they are.

You are done when the data is on their disk, its hash matches the pointer, and **no password has entered Git**.

My notes do not record whether the keys in the lab were missing or wrong. This lesson covers both.

## Theory

### What a clone gives you

| You get with `git clone` | You do not get |
|---|---|
| Code | The data and the models |
| Pointer files with hashes | The DVC cache |
| `.dvc/config` with the address of the storage | `.dvc/config.local` with anyone's keys |

This looks like a disadvantage, but it is a useful separation. You can show your code to a wide audience and still decide separately who may see customer data.

### What `dvc pull` does

1. It reads the hashes in the pointer files.
2. For each hash, it checks the local cache. If the content is there, no download is needed.
3. It downloads what is missing from the remote into the cache. This part alone is `dvc fetch`.
4. It places the files in your folders under their normal names. This part alone is `dvc checkout`.

Because the hash is part of the address, you always get exactly the version that belongs to your commit, and not "the newest file".

### Two locks on the same door

To use a storage server, a request must pass two checks:

- **Authentication:** who are you?
- **Authorisation:** are you allowed to do this?

S3 storage uses a pair of values for the first check. The **access key ID** is like a user name. The **secret access key** is like a password. The secret is never sent. Your tool uses it to sign each request, and the server checks the signature.

A missing key and a wrong key give different messages, so read the text before you change anything:

| Message | Meaning |
|---|---|
| `Unable to locate credentials` | You sent no keys |
| `(403) ... Forbidden` | You sent keys, and the server said no. They are wrong, or they are not allowed to do this |

### Why keys do not belong in Git

`.dvc/config` is committed. If you write a secret into it, then everyone with access to the repository has it: colleagues, contractors, the CI system, and the whole world if the repository ever becomes public. You learned on [Day 11](../day-11-track-dataset/) that deleting a line later does not remove it from the history.

### Four levels of settings

DVC reads its settings from several files, and the later one wins:

| Level | File | Use it for |
|---|---|---|
| System | A folder of the operating system | Rare |
| Global | A folder in your home directory | Your own habits, for all projects |
| Project | `.dvc/config`, **in Git** | What the team shares: the address |
| Local | `.dvc/config.local`, **ignored by Git** | What is only yours: keys, and paths on your computer |

```mermaid
flowchart LR
  P[".dvc/config: address"] --> M["DVC adds them together"]
  L[".dvc/config.local: keys"] --> M
  M --> R["the complete remote"]
```

The two files do not repeat each other. Each holds a part, and DVC combines them. The `--local` option of a command means "write to the fourth file".

## Step by step

You need the project and the storage folder from [Day 12](../day-12-dvc-remote-push/), or the [catch-up block](../README.md#starting-in-the-middle). A folder has no passwords, so we use a different personal detail to practise with `config.local`: a path that is right on one computer and wrong on another. The commands are the same as for keys.

### 1. Become the new team member

```bash
cd ~/fraud-detection
source ml-env/bin/activate
mkdir ~/teammate && cd ~/teammate
git clone ~/fraud-detection
cd fraud-detection
ls data/raw
dvc status
```

```text
transactions.csv.dvc
data/raw/transactions.csv.dvc:
	changed outs:
		not in cache:       data/raw/transactions.csv
```

`not in cache` tells you that the pointer exists, and the content is neither in the folder nor in the local cache.

### 2. Pull, and read the error

```bash
dvc pull
```

```text
WARNING: Some of the cache files do not exist neither locally nor on remote. Missing cache files:
md5: 3e3d0c438d6de33d8b008f37b6919369
ERROR: failed to pull data from the cloud - Checkout failed for following targets:
data/raw/transactions.csv
Is your cache up to date?
```

DVC looked for that hash and did not find it. Is the data missing, or is DVC looking in the wrong place? Ask:

```bash
dvc remote list
```

The answer is a folder inside `~/teammate`. The shared config says `../../dvc-storage`, which means "next to the project". The clone lives somewhere else, so the path leads nowhere.

### 3. Fix it for this computer only

You could edit `.dvc/config`. But then you would commit a path that is wrong for everybody else. Use `--local`:

```bash
dvc remote modify --local storage url ~/dvc-storage
cat .dvc/config.local
```

- `remote modify` changes a setting of an existing remote.
- `storage` is the remote's name, `url` is the setting, and then comes the new value.
- `--local` writes to `.dvc/config.local`.

To see which file each value comes from:

```bash
dvc config --list --show-origin
```

```text
.dvc/config	remote.storage.url=/home/you/teammate/dvc-storage
.dvc/config	core.remote=storage
.dvc/config.local	remote.storage.url=/home/you/dvc-storage
```

(I shortened the paths.) The last line wins.

### 4. Pull again

```bash
dvc pull
```

```text
A       data/raw/transactions.csv
1 file fetched and 1 file added
```

`A` means "added to your folder".

### 5. Verify both promises

The first promise is that you have the right data:

```bash
md5sum data/raw/transactions.csv
cat data/raw/transactions.csv.dvc
dvc status
```

The hash must be the same in both, and `dvc status` must say `Data and pipelines are up to date.`

The second is that nothing private goes into Git:

```bash
git status --porcelain
git check-ignore -v .dvc/config.local
```

The first command prints nothing, so there is nothing to commit. The second explains why: the rule `/config.local` in `.dvc/.gitignore`, which `dvc init` wrote on Day 10.

### 6. The same with real keys

With an S3 remote called `s3`, the new team member would run:

```bash
dvc remote modify --local s3 access_key_id "$ACCESS_KEY"
dvc remote modify --local s3 secret_access_key "$SECRET_KEY"
dvc pull
```

`$ACCESS_KEY` and `$SECRET_KEY` are variables that you set beforehand, for example with `read -rs SECRET_KEY`, which lets you type a value without showing it. If you typed the secret directly into the command, it would stay in your shell's history file.

The result looks like [`solution/dvc-config.local.example.ini`](solution/dvc-config.local.example.ini):

```ini
['remote "s3"']
    access_key_id = <YOUR_ACCESS_KEY>
    secret_access_key = <YOUR_SECRET_KEY>
```

The lab asked for the keys in `.dvc/config`, the file that Git tracks. That works, and it is a bad habit, so I show the `--local` way.

I tested it against a real SeaweedFS server. With a wrong secret, the pull failed with `(403) ... Forbidden`. With the correct one, `dvc pull` restored the file, and Git did not list `config.local`.

You can delete `~/teammate` now, but exercise 1 uses it.

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| Forgetting `--local` | The secret goes into `.dvc/config`, ready to be committed | `git diff .dvc/config` before each commit |
| Running `dvc checkout` in a fresh clone | It fails, because the cache is empty | Use `dvc pull` |
| Assuming that every failure is about keys | You ask for new keys, and the push was forgotten | Read the message: "missing cache files" is not `403` |
| Sending keys by chat | They stay in the chat history | Use a password manager or a secrets tool |

## In real projects

- **If a key was ever committed, replace it.** Deleting the line leaves it in the history. A new key makes the old one worthless, and that is the only real repair.
- On cloud machines and in CI, do not save keys at all. Give the machine a **role** instead: the cloud provider hands out keys that expire after a short time.
- Give each job the least it needs. A training job reads data, so its access should be read-only. Then a bug cannot delete the storage.
- If you need only one file, name it: `dvc pull data/raw/transactions.csv`. In a large project this saves a lot of time.

## Check your understanding

<details>
<summary>1. Can you publish the repository on GitHub and still keep the data private?</summary>

Yes. The repository contains pointers and an address. Without access to the storage, nobody can download the data. But check that the history contains no data and no keys.
</details>

<details>
<summary>2. <code>.dvc/config</code> and <code>.dvc/config.local</code> have different values for the same setting. Which one is used?</summary>

The value in `config.local`. The local level wins over the project level.
</details>

<details>
<summary>3. You pull, then delete the CSV file by accident. Do you need the network to get it back?</summary>

No. The content is still in your cache. `dvc checkout` restores it.
</details>

## Exercises

1. In the clone, delete `data/raw/transactions.csv` and restore it with `dvc checkout`. Then delete the file **and** the folder `.dvc/cache`, and try `dvc checkout` again. What is the difference, and which command helps now?
2. Set a wrong path with `--local` and compare the error with step 2. How would you find the cause if you did not know it?
3. Write a five-line section for a project's README with the title "Getting the data". It should tell a new colleague what to run, and must not contain a secret.

## Summary

A clone brings code and pointers. `dvc pull` brings the data, if the storage knows you. Shared facts go in `.dvc/config`, and private ones go in `.dvc/config.local` with the help of `--local`. A key that has been in Git is no longer a secret and must be replaced.

**Next:** [Day 14](../day-14-dvc-pipeline/) stops running scripts by hand and describes them as a pipeline.
