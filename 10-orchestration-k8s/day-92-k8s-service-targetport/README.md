# Day 92: Fix a Service `targetPort` Mismatch on a Kubernetes Deployment

**Time:** 45 minutes · **Tools:** Kubernetes

## What you will learn

- What Deployments and Services are for
- The difference between `port`, `targetPort` and `containerPort`
- How to follow a request from the client to the container
- Why "ready" does not mean "reachable"

## The problem

The team has put its fraud-detection server on Kubernetes. (In this lesson, a plain nginx web server plays that role. The subject is the network, not the model.) It should run as two copies behind one address, `fraud-detector-svc:8080`.

Kubernetes says that everything is fine: the Deployment shows `READY 2/2`. But every request to that address fails.

Nothing has crashed and no container shows an error, so the usual places to look are empty. Your job is to find where the request gets lost. You are done when a request to `fraud-detector-svc:8080` returns the web page. Clients already use port 8080, so that number must not change.

## Theory

### Deployment: keep N copies alive

On the earlier days, our pods did some work and ended. A server must **stay** running. For that you use a **Deployment**. You say "I want two copies of this pod", and Kubernetes makes sure that there are two. If one dies, it starts a new one. The copies are called **replicas**.

### Service: one address for many pods

This causes a problem. Every new pod gets a new IP address. With two replicas that come and go, which address should a client use?

A **Service** is a stable name and address in front of a group of pods. Think of the main phone number of a company. You call one number, and somebody answers. You do not need to know who is working today.

How does the Service know its pods? Through **labels**. A label is a small tag, such as `app: fraud-detector`. The Service has a **selector**, which means "send requests to every pod with this tag".

Kubernetes keeps a list of the matching pods, with address and port. The entries are called **endpoints**. This list is the best debugging tool of the day, because it shows where requests really go.

### Ports: three numbers, three owners

A **port** is a numbered door on a computer or pod. A program **listens** on a port, which means that it waits behind that door. If nobody listens, a request to that door is refused.

| Setting | Where | Meaning |
|---|---|---|
| `port` | Service | The number that **clients** use |
| `targetPort` | Service | The door of the **pod** to which the Service sends the request |
| `containerPort` | Pod | A note about where the program listens. It is documentation: it does not open or change anything |

```mermaid
flowchart LR
  C["client"] -->|"port 8080"| S["Service"]
  S -->|"targetPort 8080 (broken)"| X["nobody listens"]
  S -->|"targetPort 80 (fixed)"| P["nginx in the pod"]
```

`port` and `targetPort` may be different, and that is useful. Clients can use a pleasant number while the program inside uses another. But `targetPort` must be a door behind which somebody waits.

### Ready is not reachable

`READY 2/2` sounds like "users can reach it". What does it really mean?

Kubernetes looks at the **containers**. If you give it a **readiness probe** (a small test, such as "ask for this page every five seconds"), the pod is ready when the test passes. If you give it no probe, as here, the pod is ready as soon as its containers have started.

In both cases, nobody has tested the **Service**. The probe goes straight to the pod. So even with a good probe, the wrong `targetPort` would still give you `2/2`.

## Step by step

You need the cluster from the [module introduction](../). This lesson does not use Argo.

```bash
cd 10-orchestration-k8s/day-92-k8s-service-targetport
```

### 1. Create the broken setup

```bash
sed 's/targetPort: 80/targetPort: 8080/' solution/service.yaml > /tmp/service.yaml
kubectl apply -f solution/deployment.yaml -f /tmp/service.yaml
kubectl rollout status deploy/fraud-detector --timeout=120s
```

There is no `-n` here, so everything goes into the namespace `default`.

### 2. See the contradiction

```bash
kubectl get deploy fraud-detector
```

It shows `2/2`. Now send a request. The address works only inside the cluster, so we start a small pod with the tool `curl`:

```bash
kubectl run curl-test --rm -i --restart=Never --image=curlimages/curl -- \
  curl -sS --max-time 10 http://fraud-detector-svc:8080/
```

- `kubectl run` starts one pod with the given image.
- `--rm -i` shows its output and deletes the pod afterwards.
- `--restart=Never` means "run once".
- Everything after `--` is the command inside the pod.
- `-sS` hides the progress bar but shows errors, and `--max-time 10` stops after ten seconds.

On a real cluster, my test gets this message, while the Deployment is still `2/2`:

```text
Failed to connect ... after 1 ms: Could not connect to server
```

### 3. Read the message like a detective

Look at the time: **1 ms**. The answer came at once. That is a clue.

| What you see | What it usually means |
|---|---|
| Refused at once | You reached the machine, but nobody listens on that port |
| Nothing, then a timeout | The request disappeared, for example because a firewall or a NetworkPolicy dropped it |
| The name cannot be resolved | The Service name or the namespace is wrong |

The description of this task said that the requests "time out". My test shows that they are refused at once. This difference matters, because the two point to different causes. Always look at the real error yourself.

So we do reach the pod, and we knock on the wrong door.

### 4. Look at the endpoints

```bash
kubectl describe svc fraud-detector-svc
```

These are the important lines from my lab:

```text
Selector:                 app=fraud-detector
Port:                     <unset>  8080/TCP
TargetPort:               8080/TCP
Endpoints:                10.244.0.5:8080,10.244.0.6:8080
```

Go through them in order:

1. **Are there endpoints?** Yes, two. So the selector matches the pods. If the list were empty, the labels would be wrong.
2. **Is the port right?** The Service sends requests to port 8080 of the pods. Now ask where nginx listens. The Deployment says `containerPort: 80`, and 80 is the default port of the nginx image.

8080 is not 80. That is the bug.

### 5. Fix it

```yaml
ports:
  - port: 8080
    targetPort: 80
    nodePort: 30092
```

`port` stays at 8080, so clients notice nothing.

`nodePort` belongs to `type: NodePort`. It also opens port 30092 on every node, for access from outside the cluster. We do not use it here: with kind, the "node" is a container, so that port does not appear on your laptop by itself.

```bash
kubectl apply -f solution/service.yaml
```

Full files: [`service.yaml`](solution/service.yaml), [`deployment.yaml`](solution/deployment.yaml)

You do not need to restart the pods. They were fine all the time.

### 6. Check it

```bash
kubectl get endpoints fraud-detector-svc
```

```text
NAME                 ENDPOINTS                     AGE
fraud-detector-svc   10.244.0.5:80,10.244.0.6:80   6m9s
```

The addresses are the same, but the port is now 80. (From Kubernetes 1.33, this command is deprecated. The modern form is `kubectl get endpointslices -l kubernetes.io/service-name=fraud-detector-svc`.)

Run the `curl` command from step 2 again. Now it returns the page:

```html
<h1>Welcome to nginx!</h1>
```

### 7. Clean up

```bash
kubectl delete -f solution/
```

If you have finished the module, delete the whole cluster with `kind delete cluster`.

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| Changing `port` instead of `targetPort` | Every client must change too | Keep `port`, correct `targetPort` |
| Changing only `containerPort` | Nothing. The program still listens where it did | Correct `targetPort`, or configure the program |
| Labels do not match the selector | The list of endpoints is empty | Compare both, letter by letter |
| Restarting pods again and again | The bug is not in the pods | Look at the endpoints first |

## In real projects

- **Give the port a name.** Write `name: http` next to `containerPort: 80`, and `targetPort: http` in the Service. Then the number is written in one place, and the two cannot disagree.
- **Add a readiness probe.** Without one, a pod gets requests before the program inside is able to answer. The probe does not test the Service, but it does prevent this.
- **Test the way users do.** After each release, send one real request through the Service. One such request finds this bug in seconds. No status in Kubernetes would have shown it.

## Check your understanding

<details>
<summary>1. Your program listens on 5000. Clients should use port 80. What are <code>port</code> and <code>targetPort</code>?</summary>

`port: 80` and `targetPort: 5000`.
</details>

<details>
<summary>2. The Deployment is <code>2/2</code>, but the Service has no endpoints. Where do you look?</summary>

At the selector of the Service and the labels of the pods. They do not match.
</details>

<details>
<summary>3. Would a readiness probe on port 80 have found this bug?</summary>

No. The probe asks the pod directly on port 80, and nginx answers. The mistake is in the Service, which the probe never uses.
</details>

## Exercises

1. Change the selector to `app: fraud-detectr`. How is the endpoint list different from the bug in this lesson? What does `curl` say?
2. Use a named port in both files, and test it.
3. Delete one of the two pods with `kubectl delete pod <name>`, and watch the endpoints change with `kubectl get endpoints fraud-detector-svc --watch`.

## Summary

A Deployment keeps copies of a pod alive, and a Service gives them one stable address. `port` is the number clients use, and `targetPort` must be the port on which the program really listens. When all pods are ready but nothing answers, look at the endpoints first.

**Next:** Days 93-100 are not finished yet. They will cover automatic scaling, model serving, GitOps and a final project. Until then, go back to the [list of all lessons](../../README.md) and repeat one that you found hard.
