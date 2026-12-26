# Module 8: Monitoring (Days 67-75)

A model that worked on release day can fail quietly three months later. Nothing crashes. The answers are just wrong more often. This module teaches you how to notice, how to be told, and what to do next.

## Who this is for

You can run commands in a terminal and you have seen Docker Compose before, for example in [Day 52](../06-docker/day-52-compose-dev-stack/). You do not need to know Prometheus or Grafana. Every term is explained when it first appears.

## The story

The fraud-detection model from the earlier modules is live. It scores card payments all day. The team can see that the server is running, but nobody can answer simple questions: Is the model still accurate? Is it slow? Do today's payments look like the ones it learned from? Over nine days you build the screens and alarms that answer them, and then repair a stack in which several parts are broken at once.

```mermaid
flowchart LR
  E["metric-emitter<br/>makes up model numbers"] -->|"collected every 5 s"| P["Prometheus<br/>stores them"]
  P -->|"queries"| G["Grafana<br/>charts and alerts"]
  G -->|"alert messages"| W["webhook-sink<br/>stands in for a pager"]
```

## The lessons

| Day | Question it answers |
|---|---|
| [67](day-67-grafana-data-source/) | How do numbers get from my model to a chart? |
| [68](day-68-accuracy-panel/) | Is the model getting worse over time? |
| [69](day-69-drift-table/) | Which input has changed since training? |
| [70](day-70-quality-gates/) | How do I stop a bad model, before and after release? |
| [71](day-71-model-overview/) | Is the model healthy right now, on one screen? |
| [72](day-72-alert-routing/) | Who gets told when something breaks? |
| [73](day-73-champion-challenger/) | Is the retrained model really better? |
| [74](day-74-business-metric/) | How do I show money, not only technical numbers? |
| [75](day-75-broken-monitoring-stack/) | Every chart is empty. Where do I start? |

## What you need

- Docker with Docker Compose
- A web browser
- Python 3.10 or later for Days 70 and 73, which also run without Docker
- Free ports 3000, 5000, 5001 and 9090

## Start the stack

All Docker lessons share one folder, [`stack/`](stack/). From the root of this repository:

```bash
cd 08-monitoring/stack
export GRAFANA_PASSWORD=choose-one
docker compose up -d --build
```

`export` keeps the password for every later command in this terminal. Compose refuses to run without it, even for `docker compose ps`. `up` starts all the services, `-d` runs them in the background, and `--build` builds the small Python image first.

| Address | What it is |
|---|---|
| `http://localhost:3000` | Grafana. User `admin`, and the password you chose |
| `http://localhost:9090` | Prometheus |
| `http://localhost:5000/metrics` | The numbers that the emitter publishes |
| `http://localhost:5001` | The alert messages that Grafana has sent |

Stop everything with `docker compose down`.

## Two ways to learn: by file and by hand

In the lab I clicked everything together in the Grafana web page. The stack here keeps the same things as **files**, which Grafana reads when it starts. This is called **provisioning**. Files can be reviewed, saved in Git and restored in seconds.

Clicking is still the best way to learn what each setting does, and things that come from files are mostly locked in the web page. So make a second copy with an empty Grafana:

```bash
cp -r 08-monitoring/stack ~/monitoring-by-hand
cd ~/monitoring-by-hand
rm grafana/datasources/* grafana/dashboards/* grafana/alerting/*
docker compose up -d --build
```

Run only one copy at a time, because both use the same ports and container names. In this copy your work is stored **inside** the Grafana container. `docker compose stop` keeps it. `docker compose down` deletes it. Losing an afternoon of clicking once is a good argument for files.

Grafana moves its buttons between versions. The stack uses 13.4.1. If a menu name differs from a lesson, look for the setting, not the exact position.

## What is real here

- The emitter **makes its numbers up**. No model runs in the stack. That lets you practise without data, and lets you cause an accuracy problem whenever you like.
- I rebuilt this stack after the lab. It is not the lab's code. The lab also ran an Evidently server that calculated the drift scores; here they are random numbers.
- The project's tests start the stack, check that every dashboard query returns data, lower the accuracy, and wait for the alert to arrive.
- For the query results shown in the lessons, I ran the same emitter with Prometheus 2.45 outside Docker. Your numbers will differ.
