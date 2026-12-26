# Module 10: Orchestration and Kubernetes (Days 85-92)

A training script on your laptop runs when you press Enter. In production, nobody is there to press Enter. This module shows how a team runs a whole pipeline of steps by itself: in the right order, on a schedule, and with a clear answer when something fails.

## Who this is for

You can use a terminal, and you know what a container is. If you do not, read [Day 50](../06-docker/day-50-training-image/) first. You need **no** Kubernetes knowledge. [Day 85](day-85-first-argo-workflow/) explains it from zero.

## The story

Your fraud-detection model works. Now it must be trained again every day, checked, and saved only if it is good enough. Doing that by hand is slow, and people forget steps. You build a pipeline that does it, one skill per day. Then you repair one that someone else built badly.

## The lessons

| Day | Question it answers |
|---|---|
| [85](day-85-first-argo-workflow/) | How do I ask a cluster to run one step for me? |
| [86](day-86-argo-dag-dependencies/) | How do I make steps run in the right order? |
| [87](day-87-argo-quality-gate/) | How do I stop a weak model from being registered? |
| [88](day-88-prefect-missing-task/) | Why does a step that ran not appear in the graph? |
| [89](day-89-argo-fan-out/) | How do I train many models at the same time? |
| [90](day-90-argo-cronworkflow/) | How do I retrain on a schedule? |
| [91](day-91-argo-mlflow-pipeline/) | How do I debug a pipeline that is wrong in three places? |
| [92](day-92-k8s-service-targetport/) | Why can nobody reach a server that is healthy? |

Day 88 uses Python only. If you cannot run Docker, you can still do that one.

## Set up your own cluster

A **cluster** is a group of computers managed together by Kubernetes. You do not need several computers: a tool called **kind** ("Kubernetes in Docker") pretends that one Docker container is a whole computer and runs Kubernetes inside it. You can delete it with one command.

These are the same commands that this repository uses to test the lessons, in the `kubernetes` job of [`ci.yml`](../.github/workflows/ci.yml). On every push, GitHub creates a cluster this way and runs the solutions of Days 85, 86, 87, 89, 90, 91 and 92 on it.

### 1. Install the tools

| Tool | What it is for | How to get it |
|---|---|---|
| Docker | Runs the containers | [Get Docker](https://docs.docker.com/get-started/get-docker/). It must be running |
| kind | Creates the small cluster | [Installation](https://kind.sigs.k8s.io/docs/user/quick-start/) |
| kubectl | Sends your requests to any Kubernetes cluster | [Installation](https://kubernetes.io/docs/tasks/tools/) |
| argo | A command-line tool for Argo Workflows | Below |

Argo Workflows is the program that runs our pipelines. Its command-line tool is one file. On 64-bit Linux or WSL:

```bash
curl -sSfL https://github.com/argoproj/argo-workflows/releases/download/v4.0.4/argo-linux-amd64.gz | gunzip > argo
chmod +x argo
sudo mv argo /usr/local/bin/
argo version
```

- `gunzip` unpacks the download, and `>` saves the result in a file called `argo`.
- `chmod +x` marks the file as a program that may be run.
- `mv` puts it in a folder that your terminal searches.

On an Apple Silicon Mac, use `argo-darwin-arm64.gz` instead. On an Intel Mac, use `argo-darwin-amd64.gz`.

### 2. Create the cluster

```bash
kind create cluster --wait 120s
```

`--wait 120s` makes the command wait up to two minutes until the cluster is ready. It also tells kubectl to talk to this new cluster. Check it:

```bash
kubectl config current-context
kubectl get nodes
```

The first should print `kind-kind`. The second should show one node with the status `Ready`. (A **node** is one computer in the cluster. Here it is the pretend one.)

> Always check the context before you change something. If kubectl also knows a cluster from your work, you do not want to send these commands there.

### 3. Install Argo Workflows

```bash
kubectl create namespace argo
kubectl apply -n argo --server-side -f "https://github.com/argoproj/argo-workflows/releases/download/v4.0.4/install.yaml"
```

- A **namespace** is a named area inside the cluster, like a folder. We keep everything from Argo in one called `argo`.
- `-n argo` means "in the namespace `argo`".
- `-f` gives a file, here directly from the internet. The file describes everything Argo needs.
- `--server-side` lets the cluster do the merging of old and new settings. Without it, kubectl saves a copy of each object inside the object itself, and some of Argo's definitions are too large for that.

### 4. Give the steps permission to report

```bash
kubectl create role workflow-results -n argo --verb=create,patch --resource=workflowtaskresults.argoproj.io
kubectl create rolebinding workflow-results -n argo --role=workflow-results --serviceaccount=argo:default
```

This part is easy to skip and hard to debug, so here is the reason for it.

When a step finishes, a small helper that runs beside it must write the result back to the cluster: "I am done, and my output was 0.75". It writes this as an object of the type `workflowtaskresults`. But Kubernetes trusts nobody by default. Each running step has an identity, called a **service account**, and that identity may do only what somebody has allowed.

| Object | What it says |
|---|---|
| **Role** | A list of allowed actions: create and change (`patch`) `workflowtaskresults`. It does not say who may do them |
| **RoleBinding** | Gives that list to someone: here the service account `default` in the namespace `argo`, written `argo:default` |

Our workflows do not name a service account, so they use the one called `default`. Notice how small this permission is. The steps can report results and nothing else.

### 5. Wait until Argo is ready

```bash
kubectl rollout status -n argo deploy/workflow-controller --timeout=180s
```

The **workflow controller** is the part of Argo that reads your workflows and starts the steps. This command waits until it is running. You are now ready for [Day 85](day-85-first-argo-workflow/).

## Optional: open the Argo web page

Every lesson can be done in the terminal. The lab I worked in used Argo's web page, which draws the pipeline as a graph. You can have it too. The tests check that it answers after these steps.

By default, the web page asks for an access token. On a throwaway cluster, you can turn that off:

```bash
kubectl patch deployment argo-server -n argo --type=json \
  -p '[{"op":"replace","path":"/spec/template/spec/containers/0/args","value":["server","--auth-mode=server"]}]'
kubectl rollout status -n argo deploy/argo-server --timeout=180s
kubectl port-forward -n argo svc/argo-server 2746:2746
```

- `--auth-mode=server` means that every visitor acts with the server's own permissions, with no login. Never do this on a cluster that other people can reach.
- `port-forward` connects port 2746 on your laptop to port 2746 in the cluster. It works only while the command is running, so use a second terminal for other work.

Open <https://localhost:2746>. The address needs `https`. Your browser will warn you, because the server made its own certificate. For your own laptop, that is expected.

## When you have finished

```bash
kind delete cluster
```

This removes the cluster and everything in it. Nothing else on your computer changes. If something is broken beyond repair, delete the cluster and create it again. That is normal, and it is one of the best things about kind.

**Start here:** [Day 85](day-85-first-argo-workflow/)
