# FlowWitness

**[Launch the live browser edition](https://smriti2303.github.io/smriti-portfolio/demos/flowwitness/)** — try the synthetic data and local processing without installation. The browser edition supports local CSV/TXT/JSON inputs where applicable, tab-session history and exports. For XLSX/PDF/DOCX formats, durable history and the full Python backend, use the local application below.


![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square)
![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688?style=flat-square)
![SQLite](https://img.shields.io/badge/SQLite-local%20history-0F80CC?style=flat-square)
![Synthetic data](https://img.shields.io/badge/Data-synthetic-6B7280?style=flat-square)
[![Tests](https://github.com/Smriti2303/FlowWitness/actions/workflows/tests.yml/badge.svg)](https://github.com/Smriti2303/FlowWitness/actions/workflows/tests.yml)


**Reconcile the evidence behind automation runs, not just the success message.**

Review automation-run manifests and compare source and output identifiers for missing, duplicate or unexpected records. An original, local-first portfolio application for Smriti Mahajan. All included example data is fictional.

![Synthetic demo results](docs/demo-summary.png)

*Visualization of the actual synthetic demo results, not a browser screenshot.*

## Product overview

This is a functional, local-first MVP designed for operations teams and software automation projects. The interactive workspace provides actionable review views instead of a static reporting page.

## What it does

- Upload source/output CSV or XLSX files and a JSON step manifest.
- Compare unique IDs, declared counts, timezone-aware timeline ordering and optional declared SHA-256 values against uploaded file hashes.
- Review interactive step timeline, mismatch findings, coverage and file-hash status.
- Compare healthy and mismatch demos; download exceptions CSV, JSON evidence and local history.

## Workflow

`Load manifest + source + output → choose shared ID → reconcile → review evidence`

## Engineering review: reconciling automation evidence

- Run the healthy example, then switch to the mismatch fixture. Compare the source and output ID multiplicities rather than relying on a reported success count.
- Inspect timeline ordering and the declared SHA-256 comparison when provided; a matching digest shows file consistency with that declaration, not independent authenticity.
- Review [analysis and routes](app.py), [parsing and exports](common.py), [test cases](tests/) and [computed example report](docs/demo-results.json). Export the exceptions and retain the underlying evidence for investigation.

This workflow deliberately distinguishes reconciliation, run reporting and downstream system acceptance.

## Screenshots and interface

The dashboard includes interactive KPIs, visual summaries, navigation, file imports, review filters, export controls and local run history. The figure above displays results calculated from the included fictional dataset.

![FlowWitness running in Chromium with synthetic demonstration data](docs/screenshots/overview.png)

*Actual application screenshot captured by GitHub Actions in Chromium.*

**Gallery:** [History](docs/screenshots/history.png) · [Inputs](docs/screenshots/inputs.png) · [Mobile view](docs/screenshots/mobile.png)

The [screenshot workflow](https://github.com/Smriti2303/FlowWitness/actions/workflows/screenshots.yml) runs the actual application, validates the demo KPIs, and captures desktop workspace and mobile screenshots as a workflow artifact. To reproduce them locally:

```sh
python -m pip install -r requirements.txt playwright
python -m playwright install chromium
python scripts/capture_screenshots.py
```

PNG captures will appear in `docs/screenshots/`.

## Quick start

```sh
git clone https://github.com/Smriti2303/FlowWitness.git
cd FlowWitness
```


Use Python 3.11 or 3.12. The application requires no API keys, paid service or external data source.

### Windows

Extract or clone this repository, then double-click `Start_Windows.bat`. Keep the terminal open. If the browser opens before startup completes, refresh after Uvicorn reports that it is running.

### Linux / macOS

```sh
sh start.sh
```

Alternatively, install in a virtual environment:

```sh
python -m venv .venv
# Activate .venv for your operating system first.
python -m pip install -r requirements.txt
python -m uvicorn app:app --host 127.0.0.1 --port 8514
```

Open **http://127.0.0.1:8514**. The synthetic demo loads automatically. OpenAPI documentation: `/docs`.

### Docker (configuration included; not executed in this validation environment)

```sh
docker build -t flowwitness .
docker run --rm -p 127.0.0.1:8514:8514 flowwitness
```

## Demonstration

Mismatch demonstration: 30 input rows, 29 output rows and 27 unique source IDs verified. There are 2 missing and 1 extra record by multiplicity. Healthy demonstration: 30 unique matches. See [example files](examples/) and [computed report](docs/demo-results.json).

## Verification

```sh
python -m unittest discover -s tests -v
```

Eight automated backend tests passed in the development environment. A live HTTP check also validated the application page, health and demo endpoints, analysis and report exports; JavaScript syntax and a DOM test harness using the actual HTTP service passed. The GitHub Actions test workflow and real Chromium screenshot workflow both completed successfully, verifying the running dashboard, default demo KPIs and navigation across desktop and mobile capture. Windows launcher and Docker configuration have not been executed.

## Application architecture

```mermaid
flowchart LR
  U[Browser workspace] --> API[FastAPI]
  API --> P[Parsing and analysis]
  P --> R[Reviewable results]
  R --> DB[(SQLite local history)]
  R --> E[Downloadable reports]
  R --> U
```

**Processing flow:** Source + output + manifest → ID reconciliation → timeline/hash checks → evidence report

| Component | Responsibility |
| --- | --- |
| `app.py` | HTTP routes and core analysis engine |
| `common.py` | Input parsing, local history and output generation |
| `static/` | Original responsive interface and interactive visualizations |
| `examples/` | Fictional files to exercise the workflow |
| `tests/` | Automated engine and API checks |
| `docs/` | Computed demonstration evidence |
| `scripts/` | Browser screenshot capture |

## Technology stack

- FastAPI: upload, validation/replay/reconciliation, reporting APIs.
- Original responsive HTML, CSS and vanilla JavaScript: interaction, visual results and review.
- SQLite: local run history. No cloud or analytics tracking.
- CSV/Excel, JSON and document parsing as applicable.

## Scope and safety

Matches IDs, not the semantic correctness of all fields. Manifest records are self-reported. A hash comparison verifies file consistency against a supplied digest, not authenticity or downstream posting. No integrations, signatures, or automated verification of remote runs.

The included launchers bind to the local computer only. This is a single-user portfolio MVP, not a multi-user authenticated production service. Uploaded data may be retained in the local ignored `data/` directory. Use synthetic or authorized data; do not publish real client records. No upstream system is modified. Public repository visibility is not a grant of a software license; licensing remains to be specified.
