<div align="center">

# DataLens

### Data Discovery, Classification & Intelligence

**Elm Challenge 1**

An integrated platform for discovering, understanding, reviewing, and unlocking the potential value of data.

[![Stage](https://img.shields.io/badge/stage-Team_Testing-245a70)](#development-status)
[![Version](https://img.shields.io/badge/version-V16-356e9e)](#development-status)
[![Python](https://img.shields.io/badge/Python-3.11-356e9e)](#getting-started)
[![Streamlit](https://img.shields.io/badge/Streamlit-Frontend-FF4B4B)](#getting-started)
[![Source](https://img.shields.io/badge/SQLite-read--only-397269)](#scanner-pipeline)
[![Inference](https://img.shields.io/badge/Groq-GPT--OSS_120B-d45b36)](#getting-started)

[Overview](#project-overview) &middot;
[Features](#key-features) &middot;
[Architecture](#system-architecture) &middot;
[Quickstart](#getting-started) &middot;
[Documentation](#documentation) &middot;
[Evaluation](#evaluation-and-current-limitations)

</div>

---

## Project Overview

Organizations often manage large volumes of data without having a clear understanding of what their data represents, how datasets are connected, or how available information can support business decisions.

Database names and SQL types rarely provide data stewards with sufficient information about the meaning, sensitivity, quality, and potential value of their records.

**DataLens** addresses this challenge through an integrated data discovery and classification platform that combines automated analysis with human expertise.

The platform is built upon the original Data Discovery and Classification Scanner Core developed for Elm Challenge 1.

DataLens extends the existing engine through a web-based interface, contextual classification refinements, candidate relationship discovery, review prioritization, and an interactive specialist correction workflow.

The system supports the six Elm Challenge 1 requirements through asset discovery, field and relationship analysis, domain assignment, classification, and quality-aware analytical opportunities.

## Project Objectives

- Reduce manual data discovery and classification efforts.
- Improve understanding of unfamiliar datasets.
- Identify potentially sensitive and personal information.
- Discover potential relationships between datasets.
- Identify potential data quality issues.
- Support explainable and evidence-backed classification.
- Enable specialist verification and correction.
- Identify potential analytical and business opportunities.

---

## Key Features

| Capability | DataLens Functionality |
| --- | --- |
| Data Discovery | Identifies worksheets, tables, fields, and dataset structure |
| Excel Upload | Enables workbook analysis through the web interface |
| Data Profiling | Examines aggregate profiles and observed value patterns |
| Semantic Classification | Suggests field meanings, categories, and specific semantic types |
| Contextual Classification | Uses metadata, observed values, neighboring fields, and relationship evidence |
| Domain Grouping | Organizes fields into relevant business domains |
| Direct PII Detection | Uses local Presidio evidence and format checks, including Saudi identifier validators |
| Person-Linked Data | Uses corroborated person anchors and measured relationship paths |
| Relationship Discovery | Suggests candidate relationships between fields and tables |
| Confidence Scoring | Presents heuristic confidence and supporting classification evidence |
| Review Prioritization | Distinguishes required, recommended, and automatic classifications |
| Human-in-the-Loop | Enables manual classification correction and reviewer documentation |
| Data Quality | Identifies potential missing values, invalid formats, and other supported issues |
| Data Opportunities | Recommends potential analytical applications and preparation requirements |
| Reviewed Excel Export | Exports original worksheets alongside reviewed classifications and correction history |
| Bilingual Interface | Supports Arabic and English presentation |

---

## Application Interface

### 1. Overview

Provides a summary of the analyzed dataset, including:

- Total discovered fields.
- Identified data groups.
- Corrected fields.
- Review priority distribution.
- Domain distribution.
- Classification confidence distribution.

### 2. Import Data

Allows users to explore the uploaded dataset structure, including:

- Available worksheets.
- Record counts.
- Field counts.
- Potential relationships between tables.

### 3. Data Fields

Presents field-level classification results, including:

- Suggested semantic meaning.
- Domain.
- Confidence.
- Review priority.
- Classification evidence.
- Additional field details.

Users can review and correct classifications when necessary.

### 4. Data Domains

Organizes discovered fields into relevant business and contextual domains.

### 5. Data Value & Opportunities

Identifies potential analytical applications based on discovered data and available supporting evidence.

This section also presents data quality findings, analytical readiness, and potential preparation requirements.

---

## System Architecture

```mermaid
flowchart LR
    XLS["Excel Workbook"]
    SQLITE[("Temporary SQLite Asset")]
    DB[("Authorized SQLite Asset")]
    ENV["Optional .env Credentials"]
    GROQ["Groq Free - GPT-OSS 120B"]

    subgraph CORE["Original Scanner Core"]
        DISC["Discovery and Profiling"]
        CLASS["Evidence and Contextual Classification"]
        INTEL["Domains, Quality and Opportunities"]
        DISC --> CLASS --> INTEL
    end

    subgraph DL["DataLens Extensions"]
        REF["Classification Refinements"]
        REL["Candidate Relationships"]
        REV["Confidence and Review Priority"]
        REF --> REL --> REV
    end

    XLS --> SQLITE --> DISC
    DB --> DISC
    ENV --> CLASS
    CLASS <-->|"Sanitized evidence when enabled"| GROQ
    CORE --> DL
    DL --> JSON["Structured Catalog"]
    JSON --> UI["DataLens Web Interface"]
    UI --> HUMAN["Specialist Review"]
    HUMAN --> EXPORT["Reviewed Excel Export"]
```

The original Scanner Core provides the foundation for data discovery, classification, profiling, and intelligence.

DataLens introduces additional refinement and presentation capabilities while preserving the core scanning architecture.

The web application integrates with the existing Python scanner rather than replacing it with a separate classification engine.

The architecture diagram represents the major logical components and is not an exact execution trace.

---

## Scanner Pipeline

The original Scanner Core performs the following discovery and classification workflow.

```mermaid
flowchart TD
    A["Open SQLite read-only and start a snapshot"]
    B["Discover schema and profile values locally"]
    C["Detect semantic and direct PII candidates using local evidence"]
    D["Verify declared relationships and collect bounded evidence"]
    E["Build and check local field and privacy proposals"]
    F{"Groq Free enabled?"}
    G["Send compact batches of sanitized evidence"]
    H{"Valid structured response?"}
    R["Recover eligible failures"]
    S{"Any valid recovered proposals?"}
    L["Use local evidence where cloud proposals are unavailable"]
    I["Reconcile available proposals with local evidence"]
    J["Confirm person anchors and measure subject paths"]
    K["Apply domain grouping"]
    M["Apply optional specialist corrections"]
    N["Assess quality and opportunity readiness"]
    O["Export structured catalog and review history"]

    A --> B --> C --> D --> E --> F
    F -->|Yes| G --> H
    H -->|Yes| I
    H -->|No| R --> S
    S -->|Yes| I
    S -->|No or quota exhausted| L
    F -->|No| L
    L --> I --> J --> K --> M --> N --> O
```

Source values and free-text metadata remain local.

When cloud reasoning is explicitly enabled, the Groq path sends allowlisted hints, bucketed evidence, and compact relationship context.

Successful recovery fragments are retained, and fields without usable cloud responses continue through local classification.

### DataLens Refinement Layer

Additional DataLens refinements support:

- Interpretation of abbreviated field names.
- Sample-based semantic corroboration.
- Recognition of payment and operational statuses.
- Recognition of financial amounts and measurement fields.
- Discovery of candidate relationships.
- Relationship-assisted identifier classification.
- Heuristic confidence adjustments.
- Review prioritization.
- Additional analytical opportunity suggestions.

Refer to the technical documentation for more information about the refinement modules.

---

## Classification Approach

| Decision | Evidence Used |
| --- | --- |
| Semantic Type | SQL storage type, metadata, local value patterns, neighboring fields, and structured Groq proposals when enabled |
| Contextual Meaning | Field names, observed samples, business context, and additional DataLens refinement rules |
| Domain Membership | Subject, business purpose, field context, and corroborating relationships |
| Direct PII | Locally checked formats and content evidence, with contact ownership considered separately |
| Person-Linked Data | Corroborated person anchors and measured paths through declared relationships |
| Candidate Relationships | Distinct value overlap, target uniqueness, unmatched values, and contextual evidence |
| Confidence | Strength of available semantic evidence according to implemented heuristic rules |
| Uncertainty | Unresolved or conflicting semantic, domain, privacy, or format evidence |

A foreign key alone does not establish a shared business purpose.

Similarly, a high degree of value overlap does not independently confirm a valid database relationship.

---

## Explainable Classification

DataLens provides access to available classification evidence to help users understand the reasoning behind suggested field meanings.

For example, a field named `flag` may initially suggest a Boolean indicator.

However, if its observed values include `Paid` and `Pending`, contextual refinement may identify it as a payment or transaction status instead.

This approach reduces reliance on field names alone and helps prevent inappropriate validation rules.

Ambiguous classifications remain subject to human verification.

---

## Human-in-the-Loop

DataLens combines automated classification with specialist review.

### Review Priorities

| Status | Meaning |
| --- | --- |
| 🔴 Review Required | Human verification is necessary |
| 🟡 Review Recommended | Additional verification is recommended |
| 🟢 Automatically Classified | Current automatic classification criteria are satisfied |

The review workflow allows specialists to:

1. Examine the suggested classification.
2. Inspect supporting evidence.
3. Enter a corrected classification.
4. Record a reviewer identifier.
5. Provide supporting reasoning.
6. Save the correction.
7. Export the reviewed results.

The original engine decision is retained for reference.

Manual corrections do not automatically retrain the underlying models.

---

## Data Intelligence

DataLens helps users understand the potential value of discovered information.

| Discovered Data | Potential Application |
| --- | --- |
| Financial Amounts | Financial analysis |
| Payment Status | Payment performance analysis |
| Geographic Information | Geographic distribution analysis |
| Operational Duration | Operational performance analysis |
| Related Tables | Cross-table analysis |
| Quality Findings | Data preparation and improvement |

Analytical opportunities depend on available data, classification evidence, quality, and relationship readiness.

Recommendations represent potential applications rather than completed analyses or guaranteed business outcomes.

---

## Technology Stack

| Layer | Technology |
| --- | --- |
| Runtime | Python 3.11 |
| Application Hosting | Streamlit |
| Web Interface | HTML, CSS, JavaScript |
| Data Access | SQLite, SQLAlchemy |
| Excel Processing | OpenPyXL |
| Local Evidence | Microsoft Presidio, phonenumbers, spaCy |
| Optional Semantic Models | MiniLM through ONNX Runtime |
| Cloud Reasoning | Groq Free, GPT-OSS 120B, HTTPX, structured JSON |
| Structured Results | JSON |
| Evaluation | Synthetic datasets, sealed labels, pytest, per-database metrics |
| Version Control | Git and GitHub |

---

## Repository Structure

```text
.
|-- backend/
|   |-- app/
|   |   |-- connectors/            # Read-only SQLite access
|   |   |-- discovery/             # Schema and relationships
|   |   |-- profiling/             # Aggregate value profiles
|   |   |-- classification/        # Local evidence and DataLens refinements
|   |   `-- intelligence/          # Domains, quality and opportunities
|   `-- requirements.txt
|
|-- frontend/
|   |-- app.py                     # Streamlit application
|   |-- review_export.py           # Reviewed Excel export
|   `-- web/                       # DataLens web interface
|
|-- scripts/                       # Scanner and execution utilities
|-- evaluation/                    # Evaluators and benchmark reports
|-- data/                          # Synthetic and supporting data
|-- tests/                         # Regression and refinement tests
|-- licenses/                      # Upstream notices
|
|-- docs/
|   |-- User_Guide.md
|   |-- Technical_Documentation.md
|   |-- Testing_Guide.md
|   |-- SCANNER_CORE_HANDOVER.md
|   `-- examples/
|
|-- .env.example
|-- .gitignore
|-- Changelog.md
`-- README.md
```

---

## Getting Started

### Prerequisites

- Python 3.11.
- Git, when cloning the repository.
- Required Python dependencies.
- Optional local semantic model assets.
- Internet access during initial dependency and model installation.

Run the following commands from the repository root.

The examples use PowerShell on Windows.

### Step 1 – Create a Virtual Environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

On macOS or Linux:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
```

### Step 2 – Install Dependencies

```powershell
python -m pip install --upgrade pip
python -m pip install -r backend/requirements.txt
python -m pip install streamlit openpyxl
```

Use the repository dependency files as the primary reference for additional package requirements.

### Step 3 – Install Local Model Assets

The optional English NER and MiniLM assets were present during the original Scanner Core benchmarks.

Install them to reproduce the evaluated local evidence configuration.

```powershell
python -m pip install https://github.com/explosion/spacy-models/releases/download/en_core_web_md-3.8.0/en_core_web_md-3.8.0-py3-none-any.whl
```

Download the MiniLM model assets:

```powershell
hf download sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 tokenizer.json onnx/model.onnx --revision e8f8c211226b894fcb81acc59f3b34ba3efd5f42 --local-dir .models/minilm
```

The `hf` command requires the Hugging Face CLI.

If it is unavailable:

```powershell
python -m pip install huggingface_hub
```

Optional model assets may affect classification behavior and benchmark comparability.

### Step 4 – Launch DataLens

```powershell
python -m streamlit run frontend/app.py
```

Alternatively, use the virtual environment directly:

```powershell
.\.venv\Scripts\python.exe -m streamlit run frontend/app.py
```

Open the local application URL displayed in the terminal.

The default Streamlit address is typically:

```text
http://localhost:8501
```

### Step 5 – Analyze a Dataset

1. Open DataLens.
2. Upload an Excel workbook.
3. Start the analysis.
4. Explore the Overview and Data Fields sections.
5. Review candidate relationships.
6. Examine data quality and analytical opportunities.
7. Correct classifications when necessary.
8. Download the reviewed Excel workbook.

For team evaluation, use the synthetic datasets provided with the testing package.

---

## Scanner Core CLI

The original Scanner Core can also be used independently of the DataLens web interface.

Generate a synthetic source:

```powershell
python -m scripts.run_pipeline --without-embeddings --offline --output-dir data/demo
```

Run the scanner in local mode:

```powershell
python -m scripts.scan_data_asset data/demo/synthetic.sqlite data/demo/catalog.json --offline --owner "Demo data steward"
```

### Optional Cloud Reasoning

To use the original evaluated cloud model, create a key in a Groq Free project without billing.

Copy the environment configuration template:

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Configure `GROQ_API_KEY` locally in `.env`.

Configure Zero Data Retention in the Groq organization as specified by the original Scanner Core setup.

Run:

```powershell
python -m scripts.scan_data_asset data/demo/synthetic.sqlite data/demo/catalog_groq.json --free-provider groq
```

The original CLI defaults to local processing.

Cloud reasoning requires explicit configuration and appropriate authorization.

Never commit `.env` or API credentials to GitHub.

Refer to the original integration guide for model configuration, supported inputs, and Python interfaces.

---

## Example Output

The following example comes from an actual offline scan documented by the original Scanner Core.

```json
{
  "table_name": "customers",
  "column_name": "email",
  "semantic_type": "email_address",
  "data_domain": "customer",
  "personal_data": "yes",
  "personal_linkage": "direct",
  "confidence": 0.96,
  "review_required": false,
  "context_status": "offline"
}
```

[View sanitized catalog excerpt](docs/examples/scanner-output.json)

The example illustrates structured classification output from the original engine and does not represent a new V16 evaluation result.

---

## Evaluation and Current Limitations

DataLens is a functional prototype for assisted data discovery and classification.

### Original Scanner Core Evaluation

The original project reported the following results from one sealed 93-field, three-schema evaluation of the production model.

| Metric | Original Benchmark |
| --- | ---: |
| Exact Semantic Accuracy | 84.9% |
| Domain Membership F1 | 85.2% |
| Direct PII Precision | 92.3% |
| Direct PII Recall | 100% |
| Person-Linked F1 | 62.5% |
| Automated Coverage | 49.5% |

At 49.5% automated coverage, 20 of 46 automated decisions were jointly correct.

The original 85% targets were not fully achieved.

These results belong to the original Scanner Core evaluation and must not be interpreted as independently measured DataLens V16 performance.

### DataLens Development Observations

Iterative testing on a synthetic logistics dataset produced the following observations:

| Metric | Earlier Testing | V16 |
| --- | ---: | ---: |
| Total Fields | 42 | 42 |
| Confidence Below 70% | 33 | 30 |
| Confidence 70–89% | 9 | 12 |
| Confidence 90–100% | 0 | 0 |

Candidate relationship discovery increased from zero to eight during earlier refinement testing.

Several previously unresolved fields received contextual classification suggestions.

The V16 review distribution for the logistics test was:

| Review Priority | Fields |
| --- | ---: |
| Review Required | 29 |
| Review Recommended | 9 |
| Automatically Classified | 4 |

These observations indicate expanded semantic coverage and improved confidence distribution.

However, they do not establish final classification accuracy.

### Independent V16 Evaluation

Cross-domain evaluation is planned using six synthetic datasets:

- Human Resources.
- Retail and Sales.
- Financial Transactions.
- Healthcare.
- Logistics and Operations.
- Arabic and Multilingual Data.

The evaluation will measure:

- Classification accuracy.
- Semantic coverage.
- Automatic classification rate.
- Automatic classification accuracy.
- Required review rate.
- Relationship precision and recall.
- Data quality detection.
- Processing time.
- User satisfaction.

Final performance results remain pending independent validation.

### Current Limitations

- Ambiguous and abbreviated fields may remain unresolved.
- Confidence scores are heuristic rather than calibrated probabilities.
- High confidence does not guarantee joint semantic, domain, and privacy correctness.
- Review requirements may remain conservative.
- Some findings depend on bounded data sampling.
- Candidate relationships may contain false positives.
- A verified join does not necessarily establish that a field describes a person.
- Manual corrections do not automatically retrain classification models.
- The prototype does not provide enterprise-grade authorization or persistent multi-user approval workflows.
- Free-tier cloud quotas may interrupt cloud-assisted processing.
- Cross-domain accuracy and performance require further evaluation.

### Original Evaluation References

- [Published Scanner Core Metrics](evaluation/results/scanner_core_metrics.json)
- [Groq Architecture Validation](evaluation/GROQ_ARCHITECTURE_VALIDATION.md)
- [Domain Annotation Guidelines](evaluation/DOMAIN_ANNOTATION_GUIDELINES.md)
- [Groq Verifier Validation](evaluation/GROQ_VERIFIER_VALIDATION.md)
- [Model Comparison](evaluation/GROQ_MODEL_COMPARISON.md)

---

## Testing

Run the available regression tests:

```powershell
python -m pytest -q
```

Some regression cases may require optional model assets.

Focused DataLens refinement tests include:

```powershell
python -m pytest tests/test_datalens_v14.py tests/test_datalens_v15.py tests/test_datalens_v16.py -q
```

The testing workflow includes:

- Automated regression testing.
- Semantic classification evaluation.
- Relationship validation.
- Data quality evaluation.
- Manual correction testing.
- Reviewed Excel export testing.
- End-to-end application testing.
- User acceptance testing.

See the Testing Guide for detailed procedures and evaluation criteria.

---

## Privacy and Responsible Data Use

DataLens is intended for authorized data discovery and assisted classification.

- Local processing is the default scanning mode.
- SQLite scanning uses read-only access.
- Cloud reasoning requires explicit configuration.
- Original workbook values are preserved during analysis.
- Sensitive classifications and uncertain results require appropriate verification.
- API credentials must not be shared or committed.
- Synthetic datasets are recommended for collaborative testing.

The current prototype is not a certified compliance or enterprise data governance system.

Users remain responsible for ensuring appropriate authorization, privacy protection, and responsible use of uploaded data.

---

## Documentation

| Document | Description |
| --- | --- |
| [User Guide](docs/User_Guide.md) | Application features and user instructions |
| [Technical Documentation](docs/Technical_Documentation.md) | Architecture, scanner integration, classification and refinement logic |
| [Testing Guide](docs/Testing_Guide.md) | Testing procedures, evaluation criteria and performance metrics |
| [Changelog](Changelog.md) | Development milestones and DataLens enhancements |
| [Scanner Core Handover](docs/SCANNER_CORE_HANDOVER.md) | Original engine integration and technical reference |
| [Upstream Notices](licenses/) | Third-party and upstream license information |

---

## Development Status

| Component | Status |
| --- | --- |
| Original Scanner Core | Implemented |
| Python Scanner Integration | Implemented |
| DataLens Web Interface | Implemented |
| Excel Upload | Implemented |
| Contextual Classification Refinements | Implemented |
| Candidate Relationship Discovery | Implemented |
| Confidence Refinements | Implemented |
| Review Prioritization | Implemented |
| Human-in-the-Loop Workflow | Implemented |
| Reviewed Excel Export | Implemented |
| Project Documentation | Available |
| Independent Cross-Domain Evaluation | Pending |
| Team Environment Testing | Pending |
| Final Release Validation | Pending |
| Standalone Backend Service | Future Development |
| Enterprise Authorization and Managed Storage | Future Development |

**Current Version:** DataLens V16

**Release Status:** Team Testing Prototype

---

## Project Contributions

### Original Scanner Core

The original Scanner Core, developed by Ghaida Alsalamah, provides the foundational capabilities for:

- Read-only data discovery.
- Schema inspection.
- Data profiling.
- Semantic classification.
- Personal data detection.
- Person-linked data analysis.
- Domain grouping.
- Data quality assessment.
- Opportunity evaluation.
- Original evaluation and benchmark methodology.

### DataLens Extensions

DataLens extends the original engine through:

- Streamlit application integration.
- Web interface development.
- Interactive dataset exploration.
- Contextual classification refinements.
- Sample-based semantic corroboration.
- Candidate relationship discovery enhancements.
- Confidence and review-priority refinements.
- Specialist correction workflow.
- Reviewed Excel export.
- Data intelligence presentation.
- Iterative testing and technical documentation.

These extensions build on the original Scanner Core rather than replacing its foundational architecture.

---

<div align="center">

### DataLens

Discover data. Understand its meaning. Unlock its potential.

**Developed for Elm Challenge 1**

</div>