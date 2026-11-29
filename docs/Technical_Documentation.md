# DataLens – Technical Documentation

*Version:* V16  
*Status:* Team Testing Release

---

## 1. Technical Overview

DataLens is a data discovery and classification application built on top of the existing Data Discovery and Classification Engine.

The project extends the original Scanner Core through a web-based interface, contextual classification refinements, relationship discovery, review prioritization, data quality reporting, and analytical opportunity recommendations.

The original engine remains the foundation of the system, while DataLens provides additional processing and user interaction capabilities.

## 2. System Architecture

DataLens consists of five main layers:

1. Data Input Layer
2. Discovery and Classification Layer
3. DataLens Refinement Layer
4. Data Intelligence Layer
5. Presentation and Human Review Layer

### Processing Workflow

mermaid
flowchart TD
    A[Excel Workbook] --> B[Temporary SQLite Database]
    B --> C[Scanner Core]
    C --> D[Schema Discovery and Profiling]
    D --> E[Semantic Classification]
    E --> F[DataLens Refinement]
    F --> G[Relationship Candidates]
    G --> H[Contextual and Sample Corroboration]
    H --> I[Review Prioritization]
    I --> J[Data Quality and Opportunities]
    J --> K[DataLens Web Interface]
    K --> L[Human Review]
    L --> M[Reviewed Excel Export]


## 3. Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.11 | Backend processing and scanner integration |
| Streamlit | Application hosting and Python integration |
| HTML | Web interface structure |
| CSS | Interface styling and responsive layout |
| JavaScript | Interactive interface and client-side operations |
| SQLite | Temporary structured representation of uploaded datasets |
| SQLAlchemy | Database connectivity and inspection |
| OpenPyXL | Excel workbook processing and export |
| spaCy | Local natural language and entity recognition capabilities |
| MiniLM ONNX | Optional local semantic model assets |
| JSON | Structured communication of classification results |
| Git and GitHub | Version control and team collaboration |

## 4. Project Structure

text
data-discovery-classification/
├── backend/
│   └── app/
│       ├── classification/
│       └── intelligence/
├── frontend/
│   ├── app.py
│   ├── review_export.py
│   └── web/
│       ├── assets/
│       ├── index.html
│       ├── style.css
│       ├── script.js
│       ├── upload.js
│       ├── v10.js
│       └── v13.js
├── scripts/
│   ├── scan_data_asset.py
│   ├── install_upstream_models.py
│   └── run_pipeline.py
├── data/
├── evaluation/
├── tests/
├── licenses/
├── docs/
├── .env.example
├── .gitignore
├── CHANGELOG.md
└── README.md


### Main Components

| Component | Responsibility |
|---|---|
| backend/app/classification | Classification logic, taxonomy, contextual evidence, and refinements |
| backend/app/intelligence | Data quality, domain analysis, and analytical opportunities |
| frontend/app.py | Streamlit application and scanner integration |
| frontend/web | Web interface, visualizations, and interactive functionality |
| frontend/review_export.py | Reviewed Excel workbook generation |
| scripts/scan_data_asset.py | Main scanner orchestration |
| evaluation | Evaluation scripts and research results |
| tests | Automated software tests |
| docs | Project documentation |

## 5. Data Input and Preparation

DataLens accepts Excel workbooks through the web interface.

The uploaded workbook is converted into a temporary SQLite database, allowing the existing Scanner Core to process structured data without requiring the user to prepare a database manually.

The process includes:

1. Receiving the uploaded workbook.
2. Reading available worksheets and columns.
3. Creating a temporary SQLite database.
4. Passing the database to the Scanner Core.
5. Performing read-only discovery and classification.
6. Returning a structured catalog to the interface.

The temporary database is removed when the scan exits.

The original workbook is not modified during analysis.

## 6. Discovery and Profiling

The discovery layer identifies the structure of the uploaded dataset.

It examines information such as:

- Table and worksheet names.
- Column names.
- Data types.
- Record counts.
- Missing values.
- Distinct values.
- Observed value patterns.
- Existing database constraints, when available.

The scanner uses bounded data sampling for selected profiling and classification operations.

Consequently, some findings may reflect inspected samples rather than every record in the dataset.

## 7. Classification Engine

The classification engine identifies the potential semantic meaning and contextual characteristics of individual fields.

Classification is supported by multiple forms of evidence:

| Evidence | Purpose |
|---|---|
| Metadata | Interpret table and column names |
| Observed Values | Identify patterns within field contents |
| Data Profiles | Examine structural and statistical characteristics |
| Contextual Evidence | Interpret fields within their surrounding context |
| Relationship Evidence | Identify potential references to related records |
| Semantic Models | Support recognition of relevant semantic patterns |

Classification results may include:

- Semantic type.
- Semantic category.
- Data domain.
- Personal data indicators.
- Sensitivity.
- Confidence score.
- Supporting evidence.
- Review requirements.

The engine does not rely exclusively on column names.

## 8. DataLens Classification Refinements

DataLens introduces additional refinement layers on top of the original classification results.

The main refinement modules are:

### 8.1 datalens_refinement.py

Responsible for additional semantic refinement and candidate relationship discovery.

Enhancements include:

- Identifying conflicts between field names and observed values.
- Recognizing payment and operational status categories.
- Supporting contextual financial terminology.
- Discovering relationships between differently named fields.
- Supporting candidate self-references.

### 8.2 datalens_v15.py

Responsible for sample corroboration and review prioritization.

It examines whether metadata and observed samples support classifications such as:

- Currency codes.
- Dates.
- Email addresses.
- Payment status.
- Boolean indicators.
- Durations in milliseconds.
- Record identifiers and candidate references.

It also introduces three user-facing review priority levels.

### 8.3 datalens_v16.py

Responsible for additional contextual suggestions for ambiguous fields.

The module examines column names, sampled values, and candidate relationships.

Supported suggestions include:

- Weight measurements.
- Capacity measurements.
- Duration or age in years.
- Display labels.
- Operation and result categories.
- Entity identifiers.
- Candidate relationship references.
- Boolean indicators.

These suggestions remain provisional when the available evidence cannot confirm the exact semantic meaning.

## 9. Contextual Classification Example

Consider a field named:

flag

The field name may suggest a Boolean indicator.

However, observed values may contain:

- Paid
- Pending
- Unpaid

In this situation, the refinement layer can recognize that the values are more consistent with a payment or transaction status than a Boolean indicator.

This reduces the risk of incorrect semantic classifications and misleading data quality warnings.

The refinement process does not guarantee that every ambiguous field can be resolved automatically.

## 10. Relationship Discovery

DataLens extends relationship discovery through bounded comparisons of distinct values between fields.

Candidate relationship discovery considers:

- Overlapping source and target values.
- Distinct source values.
- Target uniqueness.
- Unmatched values.
- Potential self-references.

A candidate relationship may be detected even when the source and target column names differ.

### Example

text
Dispatch.asset --> Fleet.v_key


This suggests that a dispatch record may reference a vehicle or asset record.

### Match Coverage

Relationship coverage can be expressed as:

text
Matched distinct source values
-------------------------------- x 100
Total distinct source values


High overlap supports a relationship candidate but does not independently establish a valid foreign key.

Duplicate target values and unmatched source values require additional verification.

## 11. Confidence Scoring

Confidence scores represent the strength of classification evidence according to the implemented scoring rules.

DataLens V15 and V16 introduce additional heuristic confidence adjustments when metadata, sampled values, or candidate relationships support a classification.

Selected corroboration rules can assign or increase confidence to:

- 60% for provisional contextual suggestions.
- 65% for candidate relationship evidence.
- 80% for stronger sample corroboration.
- 90% when stronger corroboration meets additional sample conditions.

Existing higher confidence scores may be retained.

These values are rule-based confidence levels, not statistically calibrated probabilities.

Classification accuracy must be measured separately against independently verified ground-truth labels.

## 12. Review Prioritization

DataLens introduces a user-facing review_priority attribute.

| Priority | Description |
|---|---|
| Required | Unresolved semantics, privacy uncertainty, or contradictory evidence |
| Recommended | Provisional classification, limited confidence, or additional review dimensions |
| Automatic | Classification satisfies the current corroboration and review criteria |

Review priority is separate from the original review_required attribute.

The original conservative review flag is retained for downstream processing and opportunity safeguards.

The V16 interface uses the following colors:

- Red: Review Required.
- Yellow: Review Recommended.
- Green: Automatically Classified.

An automatic classification is not equivalent to regulatory approval or guaranteed accuracy.

## 13. Data Quality Detection

The intelligence layer examines potential data quality issues using field profiles, classifications, and validation rules.

Supported findings include:

- Missing values.
- Invalid formats.
- Invalid values.
- Inconsistent value representations.
- Relationship-related inconsistencies.

Semantic classification can influence quality validation.

For example, a payment status field incorrectly classified as Boolean may generate misleading invalid-value findings.

Improving the semantic classification helps ensure that more appropriate validation rules are applied.

## 14. Data Domain Analysis

DataLens presents discovered fields within their associated contextual or business domains.

Domain analysis helps organize fields into meaningful groups and supports downstream exploration of available data.

Examples include:

- Finance.
- Human Resources.
- Logistics.
- Fleet.
- Operational records.

Domain assignments depend on the available dataset and classification evidence.

## 15. Data Value and Opportunities

The module:

backend/app/intelligence/datalens_value.py

derives additional analytical opportunity suggestions from the scanner catalog.

The platform also presents existing engine opportunity templates.

Opportunity recommendations consider available classifications, data structures, quality findings, and candidate relationships.

Examples include:

- Financial analysis.
- Payment status analysis.
- Geographic distribution analysis.
- Operational performance analysis.
- Cross-table analysis.

An opportunity may require additional data, preparation, or human verification.

The system recommends potential analytical applications rather than executing all proposed analyses.

## 16. Human-in-the-Loop Architecture

DataLens allows users to review and correct suggested classifications.

The correction workflow supports:

- Selecting a field.
- Selecting a correction type.
- Entering the revised classification.
- Recording a reviewer identifier.
- Providing supporting reasoning.
- Saving or undoing corrections.

The original engine decision is retained for reference.

Corrections are maintained within the application session.

Manual corrections do not automatically retrain the classification models or recompute all analytical opportunities.

The current implementation does not provide a persistent multi-user approval system.

## 17. Excel Export

The reviewed export functionality is implemented in:

frontend/review_export.py

The export process preserves the original workbook worksheets and adds documentation of classification results and correction history.

Additional worksheets include:

- Field classifications.
- Correction history.

Arabic equivalents are used when the corresponding language is selected.

The export supports traceability between original and reviewed classifications.

It does not automatically rewrite or clean original source cell values.

## 18. Application Integration

The original Scanner Core is a synchronous Python library and command-line tool.

DataLens integrates with this library through the Streamlit application using:

AssetScan

The local scanning configuration enables the DataLens refinement layer.

Conceptual integration:

python
scanner = AssetScan(
    offline=True,
    datalens_refinement=True
)

catalog = scanner.scan(database_path)


The resulting catalog contains structured information such as:

- Schema.
- Profiles.
- Classifications.
- Relationships.
- Domains.
- Quality findings.
- Opportunities.
- Review history.
- Processing time.
- DataLens relationship candidates.
- Additional DataLens value suggestions.

The catalog is subsequently presented through the web interface.

## 19. Privacy and Security Considerations

The current implementation includes several privacy-conscious design decisions:

- Local processing is the default scanning mode.
- Temporary SQLite sources are accessed in read-only mode.
- Temporary databases are removed when scanning exits.
- Raw record previews are restricted.
- Original workbook contents are preserved.
- Classification uncertainty is retained.
- Cloud-assisted processing requires explicit selection and appropriate configuration.

Uploaded workbooks and results may remain in Streamlit session memory until replaced or the session ends.

The current prototype does not implement enterprise-grade access control, persistent audit storage, or formal data retention enforcement.

Use synthetic or explicitly authorized datasets during testing.

## 20. Local Application Execution

Run the application from the project root after installing the required dependencies and configuring the necessary model assets.

powershell
python -m streamlit run frontend/app.py


For an existing Windows virtual environment:

powershell
.\.venv\Scripts\python.exe -m streamlit run frontend/app.py


Refer to the original README for dependency installation and model configuration.

## 21. Testing and Validation

The project contains existing scanner tests and additional DataLens-specific tests.

Relevant refinement tests include:

- tests/test_datalens_v14.py
- tests/test_datalens_v15.py
- tests/test_datalens_v16.py

Validation activities should include:

- Semantic classification testing.
- Independent ground-truth comparisons.
- Relationship discovery testing.
- Data quality testing.
- Confidence and review-priority evaluation.
- Manual correction testing.
- Excel export testing.
- End-to-end application testing.
- User acceptance testing.

Focused refinement tests have passed during development.

Full integration and independent cross-domain evaluation remain part of the team testing process.

## 22. Current Limitations

- Abbreviated or ambiguous fields may remain unresolved.
- Contextual suggestions may require human confirmation.
- Confidence scores are heuristic and not calibrated probabilities.
- Data profiling may depend on bounded samples.
- Candidate relationships may contain false positives.
- Review requirements may remain conservative.
- Manual corrections do not automatically retrain the engine.
- Opportunities are not automatically recomputed after manual correction.
- Corrections are not stored in a persistent multi-user database.
- Full performance and accuracy across different business domains require further evaluation.

## 23. Future Development

Potential improvements include:

- Expanded semantic classification coverage.
- Improved confidence calibration.
- Broader multilingual evaluation.
- Persistent review and audit management.
- Role-based access control.
- Additional dataset and database connectors.
- Automated classification feedback mechanisms.
- Improved performance for large datasets.

These items represent potential future work rather than implemented V16 features.

## 24. Technical Summary

DataLens extends the original Scanner Core through an integrated web application, additional semantic refinement, relationship discovery, review prioritization, and human-in-the-loop classification.

The architecture separates automated discovery from human verification and analytical recommendations.

The current release provides a foundation for further testing, evaluation, and future enterprise-oriented development.

## 25. Related Documentation

- [User Guide](User_Guide.md)
- [Testing Guide](Testing_Guide.md)
- [Original Scanner Core Handover](SCANNER_CORE_HANDOVER.md)
- [Project README](../README.md)
- [DataLens V16 Release Notes](../README_DATALENS_V16.md)