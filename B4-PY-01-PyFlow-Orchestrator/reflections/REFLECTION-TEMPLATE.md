# Individual Reflection — B4-PY-01 PyFlow Orchestrator

**Name:** Atharva Padmakar Khachane

## My actual contribution

I configured the local Python environment, installed project dependencies, launched the application, and performed functional testing of the workflow orchestration dashboard. I tested manual workflow execution, retry behavior, backfill execution, interval-based scheduling, failure alerts and REST API responses.

I also configured the Docker environment, verified PostgreSQL and Redis connectivity, executed automated tests, collected verification evidence and uploaded the project documentation and presentations to GitHub.

## What I learned about dependency graphs and task concurrency

I learned how Directed Acyclic Graphs (DAGs) represent dependencies between workflow tasks. Independent tasks can execute concurrently, while dependent tasks must wait for their prerequisite tasks to complete successfully.

In the Retail ETL workflow, the extract task executes first, followed by the clean and validate tasks concurrently. The publish task executes after both prerequisite tasks succeed.

I also observed how retry policies and backoff delays help recover from temporary task failures.

## A challenge I encountered and how I investigated it

During initial setup, I encountered Python virtual environment permission issues and errors caused by executing commands from the incorrect project directory.

I investigated the directory structure using PowerShell, located the correct requirements.txt and launch.py files, activated the virtual environment and successfully launched the application.

I also tested a workflow containing an intentional validation failure and observed how permanent task failures generated alerts.

## How I verified the result

I executed the following command:

`python -m pytest -v`

The result was 5 passed tests in 8.50 seconds, with one dependency deprecation warning.

I verified:

- Successful execution of all four Retail ETL tasks.
- Automatic recovery of the validation task on its second attempt.
- Manual workflow execution in approximately 2.6 seconds.
- Successful backfill runs across three dates.
- Interval-based scheduling and failure alert generation.
- HTTP 200 responses from workflow, run and alert APIs.
- Successful local Docker deployment.
- Redis PONG response.
- PostgreSQL persistence of workflow and run records.

## Improvement I would make

I would improve the application by introducing distributed execution workers, stronger recovery mechanisms for interrupted workflows, centralized monitoring, role-based access control and performance testing under larger workloads.

## AI assistance and external resources used

ChatGPT was used to assist with the starter implementation, technical explanations, troubleshooting guidance, documentation and presentation preparation.

I personally performed local setup, application execution, functional verification, automated testing, Docker verification and GitHub uploads.

The project uses open-source technologies including Python, FastAPI, React, PostgreSQL, Redis and Docker.