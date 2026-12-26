# Day 67: Add Prometheus as a Grafana Data Source

**Time:** 45 minutes · **Tools:** Prometheus, Grafana, Docker Compose

## What you will learn

- Why a model needs monitoring even when nothing crashes
- The difference between metrics, logs and traces
- What Prometheus does, what Grafana does, and why there are two tools
- Why `localhost` is the wrong address inside a container
- How to prove a connection works from end to end

## The problem

The fraud model is live. A small web page publishes its numbers: how many requests it handled, how accurate it is, how long it takes. Prometheus is already collecting them. Grafana is running too, but when you open it, it is empty. It does not know that Prometheus exists.

You are done when:

- Grafana has a **data source** that points to Prometheus
- Grafana's own health check says the connection is OK
- one saved chart shows a live number from the model

The last point matters. A saved setting only shows that you typed something. A chart with data shows that the whole chain works.

## Theory

### Why a model needs monitoring

Ordinary software usually fails loudly: an error page, a crash, a red log line. A model can fail **quietly**. It still answers every request, quickly and with status 200, but more of the answers are wrong. The code did not change; the world did. Fraudsters found a new trick, or the shop started selling abroad.

So there are two sets of questions:

| Is the service working? | Is the model working? |
|---|---|
| Does it answer? How fast? How many errors? | Is it still accurate? Has the input changed? |

This module covers both.

### Metrics, logs and traces

| Kind | What it is | Example | Good for |
|---|---|---|---|
| **Metric** | A number measured again and again | `accuracy = 0.85` | "Is something wrong?" |
| **Log** | A text line about one event | `14:02 payment 811 rejected` | "What exactly happened?" |
| **Trace** | The path of one request through several services | gateway 5 ms, model 90 ms | "Where did the time go?" |

Metrics are cheap, because a thousand requests or a million still produce one number every few seconds. They are where monitoring usually starts. A metric tells you to look; a log or trace helps you find out why.

### What a time series is

A single reading, "accuracy is 0.85", says little. Write it down every 5 seconds with the time next to it and you have a **time series**: a list of (time, value) pairs. Prometheus is a database made for exactly this.

Here are three real points that I read from Prometheus:

| Time (seconds) | `prediction_accuracy` |
|---|---|
| 1798248244.8 | 0.863 |
| 1798248249.8 | 0.840 |
| 1798248254.8 | 0.867 |

The strange times are **Unix timestamps**: seconds since 1 January 1970.

### Pull or push?

There are two ways to collect numbers from a program:

- **Push:** the program sends its numbers to a collector.
- **Pull:** the collector visits the program and reads them.

Prometheus pulls. The program publishes a plain text page, by habit at `/metrics`, and Prometheus reads it every few seconds. One such visit is a **scrape**.

Think of a gas meter. With push, every house posts its reading to the company. With pull, an inspector walks past and reads each meter. The inspector notices at once when a house does not answer. In the same way, Prometheus records a metric called `up`: 1 if the scrape worked, 0 if it failed. You get a basic "is it alive?" check for free.

Pull does not suit a job that lives for a few seconds, because it may be gone before the visit. Such jobs usually push their numbers to something that stays running.

### Why two tools?

| | Prometheus | Grafana |
|---|---|---|
| Job | Collect and store numbers, answer queries | Draw charts, send alerts |
| Stores your metrics? | Yes | No |
| Query language | PromQL | Uses the language of each source |

Grafana asks other systems for data. Each system it can ask is a **data source**: Prometheus, a SQL database, a log store. This lesson adds the first one. The question that Grafana sends to Prometheus is written in **PromQL**, the Prometheus query language. The simplest query is the name of a metric.

### Whose localhost?

This is the trap of the day. `localhost` means "this machine". Each container behaves like its own small machine with its own network.

```mermaid
flowchart LR
  B["Your browser"] -->|"localhost:9090 works"| P["Prometheus container"]
  G["Grafana container"] -->|"prometheus:9090 works"| P
  G -->|"localhost:9090"| N["Grafana itself: nothing on 9090"]
```

Your browser can use `localhost:9090`, because Compose publishes that port on your computer. But the queries are sent by the **Grafana server**, from inside its container. There, `localhost` is Grafana itself.

Docker Compose puts the services on a shared network where each **service name** works as an address. The service is called `prometheus`, so Grafana must use `http://prometheus:9090`.

## Step by step

### 1. Start the empty copy

Make the `~/monitoring-by-hand` copy described in the [module introduction](../README.md#two-ways-to-learn-by-file-and-by-hand), and start it:

```bash
cd ~/monitoring-by-hand
export GRAFANA_PASSWORD=choose-one
docker compose up -d --build
docker compose ps
```

You should see four running services.

### 2. Look at the source

```bash
curl -s localhost:5000/metrics | grep prediction_accuracy
```

```text
# HELP prediction_accuracy Rolling accuracy
# TYPE prediction_accuracy gauge
prediction_accuracy 0.8455471550159157
```

This is the format that Prometheus reads: a description, a type, then the name and value. There is no time in it. Prometheus adds the time when it scrapes.

Run the command again after a few seconds. The value changes.

### 3. Check that Prometheus is collecting it

The scrape settings are in [`prometheus.yml`](../stack/prometheus.yml):

```yaml
global:
  scrape_interval: 5s

scrape_configs:
  - job_name: metric-emitter
    static_configs:
      - targets:
          - metric-emitter:5000
```

A **target** is a program to visit. It is written as host and port, and `/metrics` is added by default. Ask whether the visits succeed:

```bash
curl -s 'localhost:9090/api/v1/query?query=up'
```

At the end of the answer, `"1"` means yes. You can also open `http://localhost:9090/targets` and look for **UP**.

Always check this before you touch Grafana. If Prometheus has no data, no Grafana setting can help.

### 4. Add the data source

1. Open `http://localhost:3000` and log in as `admin`.
2. Go to **Connections**, then **Data sources**, then **Add data source**.
3. Choose **Prometheus**.
4. In the server URL box, enter `http://prometheus:9090`.
5. Click **Save & test** at the bottom.

A green message means that Grafana reached Prometheus and got an answer.

### 5. Prove it with a chart

1. Go to **Dashboards**, then **New**, then **New dashboard**, and add a visualization.
2. Choose your Prometheus data source.
3. In the query editor, switch from **Builder** to **Code**. Builder offers drop-down menus; Code gives you a plain text box.
4. Type `prediction_accuracy` and click **Run queries**.
5. Save the dashboard and give it a name.

A **panel** is one chart. A **dashboard** is a page of panels.

### 6. The same thing as a file

Now see how the original stack does it, in [`stack/grafana/datasources/prometheus.yml`](../stack/grafana/datasources/prometheus.yml):

```yaml
apiVersion: 1
datasources:
  - name: Prometheus
    uid: prometheus
    type: prometheus
    url: http://prometheus:9090
    isDefault: true
```

- `apiVersion` is the version of this file format.
- `uid` is a fixed identifier. Dashboards refer to it, so they keep working in every new copy. When you click, Grafana invents a random one.
- `isDefault` makes it the first choice for new panels.

Start the original stack to use it:

```bash
docker compose down
cd /path/to/100-days-of-mlops/08-monitoring/stack
docker compose up -d --build
curl -s -u "admin:$GRAFANA_PASSWORD" localhost:3000/api/datasources/uid/prometheus/health
```

The answer contains `"status":"OK"`. If the connection is refused, Grafana is still starting; wait a few seconds. The project's tests make this same check.

## Break it on purpose

In the empty copy, change the URL to `http://localhost:9090` and click **Save & test**. It fails, although the same address opens in your browser. Now you will recognise this error when you meet it in a real project.

## Common mistakes

| Mistake | What happens | Fix |
|---|---|---|
| `http://localhost:9090` in Grafana | Grafana talks to itself | Use the service name |
| Checking only the saved setting | A dead connection goes unnoticed | Use **Save & test**, then draw a chart |
| Pointing Grafana at the emitter on port 5000 | The emitter publishes numbers but cannot answer queries | Point it at Prometheus |
| Expecting old data | Prometheus knows only what it has scraped | Wait a minute for the first points |

## In real projects

- **Keep data sources in files.** A rebuilt Grafana then connects itself.
- **Give Grafana read access only.** Many people can open a dashboard, and each could send queries.
- **Do not expose Prometheus to the internet.** In its default setup it asks for no password. Its data describes your systems.
- **Set an alert on `up == 0`.** Otherwise a dead target and a quiet day look alike.

## Check your understanding

<details>
<summary>1. Prometheus opens in your browser at <code>localhost:9090</code>, but Grafana cannot reach that address. Why?</summary>

The browser runs on your computer, where Docker publishes port 9090. Grafana's requests start inside its container, where `localhost` means that container.
</details>

<details>
<summary>2. You delete the Grafana container and create it again. Are the collected metrics lost?</summary>

No. Prometheus stores them. Grafana stores only settings such as dashboards and data sources, and those come back if they are kept as files.
</details>

<details>
<summary>3. A model answers every request with status 200. Can you say that it is healthy?</summary>

No. You know that the service works. You do not know whether the answers are right, or whether they arrive fast enough.
</details>

## Exercises

1. Run `docker compose stop metric-emitter`, wait ten seconds and query `up` again. Start it again and watch the value return.
2. Open `http://localhost:9090` and try the queries `up`, `data_drift_score` and `flask_http_request_total`. How many series does each one return?
3. Delete your data source in the empty copy and create it again from a file.

## Summary

The program publishes numbers, Prometheus collects and stores them, and Grafana draws them. Inside a container, `localhost` is that container, so services reach each other by name. A connection is proven only when real data appears.

**Next:** [Day 68](../day-68-accuracy-panel/) turns that first line into a chart that answers a question.
