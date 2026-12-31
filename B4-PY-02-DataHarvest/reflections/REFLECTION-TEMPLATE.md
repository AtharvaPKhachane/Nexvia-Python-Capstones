# Individual Reflection — B4-PY-02 DataHarvest

**Name:** Atharva Padmakar Khachane

## My actual contribution

I configured the Python environment, launched the DataHarvest application and tested static and dynamic data extraction using the provided demonstration sources.

I verified data validation, change detection, scheduled crawling, anomaly detection, dataset filtering, REST API pagination and CSV and JSON exports.

I also configured Docker, verified Celery worker execution, checked PostgreSQL and Redis services, executed automated tests and uploaded the project and supporting documentation to GitHub.

## What I learned about robots.txt, rendering and request throttling

I learned that responsible web crawling involves respecting website access policies, robots.txt restrictions and applicable terms of use.

Static web pages can be processed directly from their HTML content, whereas JavaScript-rendered pages may require browser-based rendering to obtain dynamically generated content.

I also learned how request throttling and scheduling help control crawler frequency and reduce unnecessary load on target websites.

## A data-quality and change-detection issue I observed

During demonstration testing, the wireless mouse price changed from USD 19.99 to USD 29.99.

The application identified the updated record and generated an anomaly alert because the price increased by more than 50%.

It also detected a newly introduced laptop stand priced at USD 35.00 and identified a change in the source page layout.

These observations demonstrated the importance of comparing extracted data against historical snapshots and applying data-quality checks.

## How I verified the result

I executed the following command:

`python -m pytest -v`

The result was 5 passed tests in 1.73 seconds, with one dependency deprecation warning.

I verified:

- Successful static and dynamic extraction.
- Eight validated records across both demonstration sources.
- Eight records in the exported CSV file.
- Eight records in the exported JSON file.
- Successful API pagination with a record limit of two and a total dataset count of eight.
- Scheduled crawler execution.
- Successful static and dynamic Celery worker tasks.
- PostgreSQL persistence of sources, crawl records and snapshots.
- Successful Redis connectivity.
- Local Docker deployment of the application, crawler worker, PostgreSQL and Redis.

## Improvement I would make

I would improve the application by introducing more robust extraction strategies for changing website layouts, configurable data-quality rules, additional monitoring, improved failure recovery and performance testing on larger authorized datasets.

## AI assistance and external resources used

ChatGPT was used to assist with the starter implementation, technical explanations, troubleshooting guidance, documentation and presentation preparation.

I personally performed local setup, crawler execution, functional verification, export validation, automated testing, Docker verification and GitHub uploads.

The project uses open-source technologies including Python, FastAPI, BeautifulSoup, Playwright, Celery, React, PostgreSQL, Redis and Docker.