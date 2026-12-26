# Day 64: Serve Multiple Models Behind Unified API Gateway

**Symptom:** two of three models can be reached through the gateway.
**Root cause:** the third was missing from Compose and from nginx.
**Tools:** nginx, Docker Compose

## Fix

Adding a service takes four changes:

1. The service in `docker-compose.yml`
2. Its name under nginx's `depends_on`
3. An `upstream` block in `nginx.conf`
4. A `location` block in `nginx.conf`

```nginx
location /recommend/ {
    proxy_pass http://recommend_backend/;
}
```

Full files: [`solution/`](solution/)

## What went wrong on the way

I forgot the second change, and then the fourth. With an `upstream` but no `location`, nginx starts normally and simply never uses it.

## Verify

The [tests](../../tests/test_docker.py) start all four containers and call each model through port 8085.

## Lesson

**The last slash in `proxy_pass` changes the address.** With it, `/recommend/predict` reaches the app as `/predict`. Without it, the app receives the full `/recommend/predict` and answers 404.

## Production notes

*Added afterwards; not part of the lab.*

- `depends_on` waits for a container to start, not to be ready. Add a health check and `condition: service_healthy`.
- nginx looks up each address once, at startup. If a container is recreated with a new address, reload nginx.
- The gateway is the right place for shared rules: login, rate limits, size limits and timeouts.
