# Day 92: Fix a Service `targetPort` Mismatch on a Kubernetes Deployment

**Symptom:** the Deployment is `READY 2/2`, but requests to the Service fail.
**Root cause:** `targetPort` points to a port nothing listens on.
**Tools:** Kubernetes

## Problem

Requests to `fraud-detector-svc:8080` failed although both pods were ready.

## Root cause

The Service sent traffic to port 8080 on each pod, but `nginx:alpine` listens on 80.

```mermaid
flowchart LR
  C["client"] -->|"port 8080"| S["Service"]
  S -->|"targetPort 8080 (broken)"| X["nothing listening"]
  S -->|"targetPort 80 (fixed)"| P["nginx pod"]
```

## Fix

```bash
sed -i 's/targetPort: 8080/targetPort: 80/' service.yaml
kubectl apply -f service.yaml
```

Full files: [`service.yaml`](solution/service.yaml), [`deployment.yaml`](solution/deployment.yaml)

## Verify

```bash
kubectl get endpoints fraud-detector-svc
kubectl run curl-test --rm -i --restart=Never --image=curlimages/curl -- curl -s http://fraud-detector-svc:8080/
```

In the lab, the endpoints changed from `10.244.0.5:8080,10.244.0.6:8080` to `10.244.0.5:80,10.244.0.6:80`, and curl returned the nginx welcome page.

## Lesson

`port` is what clients call. `targetPort` is where the pod listens. They can differ, but `targetPort` must match a real listener.

## Production notes

*Added afterwards; not part of the lab.*

- **Ready did not mean reachable.** There is no `readinessProbe`, so Kubernetes only knew the containers had started.
- **Name the port.** Use `name: http` on the container and `targetPort: http` on the Service, so the number lives in one place.
- **Refused or timed out?** The task described the requests as timing out, but I did not record the failure myself. Calling a closed port on an nginx container directly gives "connection refused" straight away. A timeout more often suggests dropped traffic, such as a NetworkPolicy.
- `kubectl get endpoints` is deprecated from Kubernetes 1.33. Use `kubectl get endpointslices -l kubernetes.io/service-name=fraud-detector-svc`.
