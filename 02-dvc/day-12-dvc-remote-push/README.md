# Day 12: Fix a Broken DVC Remote and Push to SeaweedFS

**Time:** 45 minutes · **Tools:** DVC, SeaweedFS (S3-compatible storage, optional)

## What you will learn

- The difference between the DVC cache and a DVC remote
- What object storage and S3 are, and what `endpointurl` is for
- How to read and repair `.dvc/config`
- Why a wrong bucket name can be worse than a wrong password

## The problem

The dataset is tracked by DVC now, but it exists only in one place: your laptop. A colleague who clones the repository gets a pointer to a file they cannot reach. If your disk fails, the data is gone.

The team has a storage server for this. Somebody already described it in the project's DVC configuration, under the name `s3`. But when you run `dvc push`, the command that uploads the data, it fails.

The configuration has to answer three questions correctly:

1. **Which server** holds the data?
2. **Which bucket** (a kind of top-level folder) on that server?
3. Is this the **default** place, so that people can type `dvc push` with nothing after it?

You are done when `dvc push` succeeds, and you have looked into the storage and seen the file there.

My notes do not record which of the three values were wrong in the lab. So in this lesson you build the configuration yourself, and you see what each missing or wrong part looks like.

## Theory

### Cache and remote

DVC keeps data in two kinds of places:

| | Cache | Remote |
|---|---|---|
| Where | `.dvc/cache` in your project | A server, a cloud service or another folder |
| Who can use it | You | The team |
| Filled by | `dvc add` | `dvc push` |
| Compare with Git | Your local commits | GitHub |

```mermaid
flowchart LR
  W["your files"] -->|"dvc add"| C["cache"]
  C -->|"dvc push"| R["remote"]
  R -->|"dvc fetch"| C
  C -->|"dvc checkout"| W
```

`dvc pull`, which you will use tomorrow, is `fetch` and `checkout` together.

Note that `git push` and `dvc push` are **two separate commands**. The first sends code and pointers. The second sends data. Neither one runs the other.

### What is object storage?

A normal disk organises files in folders, and you can change a few bytes in the middle of a file. **Object storage** is simpler. It is one huge table with two columns: a **key** (a text that looks like a path) and an **object** (the bytes). You can put, get, list and delete whole objects.

Because it does less, it can grow over many machines and hold billions of files at a low price. It fits DVC very well. DVC never edits a stored file: a new version has a new hash, and therefore a new key.

A **bucket** is a named container for objects.

### What is S3?

**S3** is the object storage service of Amazon Web Services (AWS). It was so successful that its interface became a common language. Many other products understand the same requests: MinIO, Ceph, Cloudflare R2, and **SeaweedFS**, the open-source server that the lab used. We call them **S3-compatible**.

So a tool that "speaks S3" can use any of them, if it knows where to connect. By default it connects to Amazon. The setting **`endpointurl`** says: "do not go to Amazon, go to this address".

### The configuration file

This is the [solution file](solution/dvc-config.ini) from the lab. It belongs in `.dvc/config`:

```ini
[core]
    remote = s3
['remote "s3"']
    url = s3://dvc-storage
    endpointurl = http://localhost:8333
```

| Line | Meaning |
|---|---|
| `[core]` and `remote = s3` | If nobody names a remote, use the one called `s3` |
| `['remote "s3"']` | Here begins the description of the remote **named** `s3` |
| `url = s3://dvc-storage` | The **type** of storage (`s3://`) and the **bucket** (`dvc-storage`) |
| `endpointurl = http://localhost:8333` | The server's address: this computer, port 8333 |

The word `s3` appears with two meanings, and this confuses many people. In `remote = s3` it is a **name** that someone chose. It could be `storage` or `banana`. In `s3://` it is the **type** of storage and cannot be changed.

In the lab, this file also contained the access keys. I left them out, because the file is in Git. [Day 13](../day-13-dvc-pull/) shows where they belong.

### A folder can be a remote

DVC does not insist on a server. A folder works too, and everything behaves the same way. We use one for the main steps, so you can follow without installing a storage server.

## Step by step

You need the project from [Day 11](../day-11-track-dataset/), or the [catch-up block](../README.md#starting-in-the-middle).

### 1. Push with no remote

```bash
cd ~/fraud-detection
source ml-env/bin/activate
dvc push
```

```text
ERROR: failed to push data to the cloud - config file error: no remote specified in
.../fraud-detection. Create a default remote with
    dvc remote add -d <remote name> <remote url>
```

DVC does not know where to send anything.

### 2. Add a remote, but forget one thing

```bash
dvc remote add storage ../dvc-storage
cat .dvc/config
```

```ini
['remote "storage"']
    url = ../../dvc-storage
```

`storage` is the name, and `../dvc-storage` is a folder next to the project. DVC wrote `../../`, because it counts from the place of the config file, inside `.dvc/`. Push again:

```bash
dvc push
```

```text
ERROR: failed to push data to the cloud - config file error: no remote specified in
.../fraud-detection. Setup default remote with
    dvc remote default <remote name>
or use:
    dvc <command> -r <remote name>
```

Read it carefully. It begins with the same words as before, but the advice at the end is different. A remote exists now, and it is not the **default**. This is question 3 from the problem.

### 3. Make it the default

```bash
dvc remote default storage
dvc remote list
cat .dvc/config
```

```ini
[core]
    remote = storage
['remote "storage"']
    url = ../../dvc-storage
```

Compare this with the lab's file above. The shape is the same. (`dvc remote add -d` does steps 2 and 3 together.)

### 4. Ask first, then push

```bash
dvc status --cloud
dvc push
```

```text
	new:                data/raw/transactions.csv
1 file pushed
```

`dvc status --cloud` compares your cache with the remote. `new` means that the remote does not have this file yet.

### 5. Look into the storage

Do not trust the word "pushed". Look:

```bash
find ../dvc-storage -type f
```

```text
../dvc-storage/files/md5/3e/3d0c438d6de33d8b008f37b6919369
```

The remote has the same layout as the cache, under `files/md5/`. There is no `transactions.csv`, because objects are named by their hash. This has a useful result: ten identical files are stored **once**. It also means that the storage is unreadable without the pointers in Git.

### 6. Share the configuration

```bash
git commit -am "Configure the shared DVC remote"
```

The address of the storage is not a secret, and everybody needs it. So it belongs in Git.

### 7. Optional: the same with a real S3 server

SeaweedFS is a single program. Download `weed` for your system from its [releases page](https://github.com/seaweedfs/seaweedfs/releases). Then make a folder outside the project, with a file `s3.json` that defines one user with practice keys:

```json
{"identities": [{
  "name": "learner",
  "credentials": [{"accessKey": "practice-access", "secretKey": "practice-secret"}],
  "actions": ["Admin", "Read", "Write", "List", "Tagging"]
}]}
```

Start the server in a second terminal:

```bash
mkdir -p weed-data
./weed server -dir=weed-data -ip=127.0.0.1 -s3 -s3.config=s3.json
```

In the project, on a separate branch so that your main configuration stays as it is:

```bash
git checkout -b try-s3
pip install "dvc[s3]"
dvc remote add -d s3 s3://dvc-storage
dvc remote modify s3 endpointurl http://localhost:8333
dvc remote modify --local s3 access_key_id practice-access
dvc remote modify --local s3 secret_access_key practice-secret
dvc push
```

The last three words of the installation line matter: `dvc[s3]` adds the S3 support, which plain `dvc` does not have. `--local` is tomorrow's subject.

I ran this against SeaweedFS 4.59, with other port numbers, and got `1 file pushed`. When you are done, stop the server and return:

```bash
rm .dvc/config.local
git restore .dvc/config
git checkout main
git branch -d try-s3
```

Do not forget the first line. If `config.local` still has keys for a remote that no longer exists, every DVC command stops with `expected 'url' for dictionary value`.

## Break it on purpose

I also tried the wrong values, one at a time, against the same server:

| What was wrong | What `dvc push` said |
|---|---|
| Endpoint with a wrong port | `Could not connect to the endpoint URL: "http://localhost:19999/dvc-storage/files/md5/..."` |
| No keys at all | `Unable to locate credentials` |
| Wrong secret key | `(403) when calling the HeadObject operation: Forbidden` |
| Wrong **bucket name** | `1 file pushed` |

Look at the last line again. My practice user has administrator rights, and the bucket `wrong-name` was created for me without a word. The push "worked", and the data went to a place where no colleague would look for it.

The first three mistakes stop you. The fourth one lets you go home happy. That is why step 5 says: look into the storage. It is also a good reason to give people keys that cannot create buckets.

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| `git push` without `dvc push` | Colleagues get pointers to data that is not there | Run both. `dvc install` adds a Git hook that does it for you |
| Leaving out `endpointurl` | The tool talks to Amazon instead of your server | Set it for every server that is not AWS |
| Mixing up the remote's name and type | You edit the wrong line | The name is in the section title, the type is in `url` |
| Using `https://` for a server that speaks only `http` | A connection error | Match the protocol of the server |

## In real projects

- Use HTTPS for every server that is not on your own machine. With HTTP, others on the network can read your data.
- Turn on **bucket versioning**, which keeps deleted objects for a while, and let only a few people delete. All your old commits depend on this storage.
- Create one bucket (or one folder inside a bucket) per project. It makes access rights and cleaning up much easier.
- In CI, run `dvc status --cloud` before a release. It shows data that somebody forgot to push.

## Check your understanding

<details>
<summary>1. A colleague runs <code>git clone</code> and gets your newest commit, but the dataset cannot be downloaded. What did you probably forget?</summary>

`dvc push`. The commit has the pointer, and the remote does not have the data.
</details>

<details>
<summary>2. What is the difference between <code>url</code> and <code>endpointurl</code>?</summary>

`url` says which kind of storage and which bucket. `endpointurl` says which server to ask. Without it, S3 tools ask Amazon.
</details>

<details>
<summary>3. You push the same 1 GB file under two different names. How much space does the remote need for it?</summary>

About 1 GB. Both names have the same content, therefore the same hash, therefore the same object.
</details>

## Exercises

1. Change the data (add a line), run `dvc add` and `dvc push`, and count the files in `../dvc-storage`. Is the old version still there? Then undo it with `git restore data/raw/transactions.csv.dvc` and `dvc checkout`.
2. Add a second remote called `backup` that points to another folder, and push to it with `dvc push -r backup`. Remove it afterwards with `dvc remote remove backup`.
3. Look at the solution file. Write down the message you would expect for each value if it were wrong, then compare with the table above.

## Summary

The cache is your private copy, and the remote is the team's copy. A remote needs a type and a place (`url`), a server address if it is not Amazon (`endpointurl`), and a line that makes it the default. Files are stored under their hash. A successful push does not prove that the data went to the right place, so look once.

**Next:** [Day 13](../day-13-dvc-pull/) takes the other side: you clone the project and need the data.
