# DataLens – User Guide

*Version:* V16  
*Status:* Team Testing Release

---

## 1. Introduction

DataLens is a data discovery and classification platform designed to help users understand, organize, review, and explore the potential value of their data.

The platform analyzes uploaded datasets, identifies the meaning of data fields, suggests relationships between tables, detects potential data quality issues, and recommends analytical opportunities.

DataLens combines automated classification with human review to support informed and reliable data management.

## 2. Getting Started

1. Launch the DataLens application.
2. Navigate to the data upload section.
3. Select an Excel file.
4. Start the analysis.
5. Wait for the classification process to complete.
6. Explore the results through the available sections.

For team testing, use synthetic or authorized datasets.

## 3. Overview

The Overview page provides a summary of the analyzed dataset.

### Key Indicators

| Indicator | Description |
|---|---|
| Fields | Total number of discovered data fields. |
| Data Groups | Number of identified data groups. |
| Corrected Fields | Number of fields manually corrected by users. |
| Review Required | Fields that require human verification. |
| Review Recommended | Fields that would benefit from additional review. |
| Automatically Classified | Fields that meet the current automatic classification criteria. |

### Domain Distribution

Displays how discovered fields are distributed across different data domains, such as finance, human resources, and logistics.

### Engine Confidence

Displays the distribution of classification confidence scores across three ranges:

- 90–100%: High confidence.
- 70–89%: Moderate confidence.
- Below 70%: Low confidence.

Confidence represents the strength of classification evidence. It does not represent independently measured classification accuracy.

## 4. Import Data

The Import Data section helps users understand the structure of the uploaded dataset.

It provides information about:

- Available worksheets or data groups.
- Number of records.
- Number of fields.
- Dataset structure.
- Potential relationships between tables.

### Possible Relationships

DataLens identifies potential relationships by examining overlapping values and other evidence across fields.

For example:

Dispatch.asset → Fleet.v_key

This relationship suggests that the asset field may reference a vehicle identifier in another table.

Relationship findings are candidates that require verification before being treated as confirmed database relationships.

## 5. Data Fields

The Data Fields section presents the classification results for individual fields.

| Component | Description |
|---|---|
| Field | Original column name. |
| Meaning / Classification | Suggested semantic meaning of the field. |
| Domain | Associated data domain. |
| Confidence | Strength of the classification evidence. |
| Review | Recommended level of human review. |
| Details | Additional classification information and correction options. |

### Review Status

DataLens uses three review levels:

- 🔴 *Review Required:* Human verification is necessary.
- 🟡 *Review Recommended:* The classification is available, but additional verification is recommended.
- 🟢 *Automatically Classified:* The field meets the current automatic classification criteria.

These statuses help users prioritize their review activities.

An automatically classified field is not guaranteed to be correct.

## 6. Field Details

Selecting the Details option allows users to explore additional information about a specific field.

Depending on the available classification results, this may include:

- Semantic meaning.
- Classification confidence.
- Data sensitivity.
- Potential analytical value.
- Classification evidence.
- Original engine decision.
- Technical classification information.
- Manual correction options.

Classification evidence helps users understand the reasoning behind the engine's suggested classification.

## 7. Manual Classification Correction

DataLens supports a Human-in-the-Loop approach, allowing users to review and correct automated classification results.

To correct a classification:

1. Navigate to Data Fields.
2. Select the relevant field.
3. Open Details.
4. Navigate to Suggest a Correction.
5. Select the correction type.
6. Enter the corrected value.
7. Provide a reviewer identifier and supporting reason.
8. Save the correction.

The correction process helps document human decisions while preserving the original classification for reference.

Manual corrections do not automatically retrain the underlying classification models.

## 8. Data Domains

The Data Domains section organizes discovered fields into relevant business or contextual domains.

Examples include:

- Finance
- Human Resources
- Logistics
- Fleet Management
- Operational Data

This feature helps users understand the types of data available and identify relevant business areas.

## 9. Data Value & Opportunities

This section highlights potential ways to utilize discovered data.

Examples include:

| Discovered Data | Potential Opportunity |
|---|---|
| Payment Status | Payment status analysis |
| Monetary Amounts | Financial analysis |
| Geographic Information | Geographic distribution analysis |
| Processing Duration | Operational performance analysis |
| Related Tables | Cross-table analysis |

The platform also identifies when additional data, relationships, preparation, or human review may be required.

These opportunities are analytical recommendations, not completed business analyses or guaranteed business outcomes.

## 10. Data Quality Findings

DataLens identifies potential data quality issues, including:

- Missing values.
- Invalid formats.
- Invalid values.
- Inconsistent value representations.
- Potential relationship inconsistencies.

These findings help users identify issues that may affect reporting, analysis, and decision-making.

The findings depend on the available evidence, classification rules, and inspected data samples.

## 11. Exporting Reviewed Results

After reviewing and correcting classifications:

1. Save the required corrections.
2. Select Download Reviewed Excel.
3. Download the reviewed results.
4. Verify the exported information before further use.

The exported workbook provides a reference for reviewed classification results.

Classification correction does not necessarily modify or clean the original source data values.

## 12. Recommended Workflow

1. Upload the dataset.
2. Review the Overview.
3. Explore the dataset structure.
4. Examine the suggested relationships.
5. Review field classifications.
6. Correct incorrect or ambiguous classifications.
7. Examine data quality findings.
8. Explore analytical opportunities.
9. Export the reviewed results.

## 13. Current Limitations

- Ambiguous or abbreviated field names may require human review.
- Confidence scores do not guarantee classification accuracy.
- Suggested relationships require validation.
- Data quality detection may depend on sampling.
- Analytical opportunities depend on the available data.
- Manual corrections do not automatically retrain the engine.
- The current version requires further testing across different datasets and business domains.

## 14. Conclusion

DataLens supports data discovery, explainable classification, human review, and the identification of potential data value.

By combining automated analysis with human expertise, the platform aims to reduce manual discovery efforts and support better understanding and utilization of organizational data.