# DataLens – Testing Guide

*Version:* V16  
*Status:* Team Testing Release

---

## 1. Testing Objective

The purpose of this testing phase is to evaluate the functionality, classification accuracy, reliability, and usability of DataLens across different datasets and business domains.

The testing process aims to identify:

- Incorrect semantic classifications.
- Unresolved or ambiguous fields.
- Incorrect or missing relationships.
- Data quality detection issues.
- Unnecessary manual review requirements.
- Application and interface issues.
- Potential usability improvements.

## 2. Testing Scope

The testing phase covers the following components:

| Component | Testing Objective |
|---|---|
| Data Upload | Verify successful Excel workbook processing |
| Overview | Verify summary indicators and visualizations |
| Data Discovery | Verify worksheet and field identification |
| Semantic Classification | Evaluate classification correctness |
| Domain Classification | Evaluate domain assignments |
| Confidence Scoring | Examine classification confidence |
| Review Prioritization | Evaluate review status assignments |
| Relationship Discovery | Validate suggested relationships |
| Data Quality | Validate detected quality issues |
| Data Opportunities | Evaluate recommendation relevance |
| Manual Correction | Verify classification correction |
| Excel Export | Verify exported results and correction history |
| User Interface | Evaluate usability and navigation |

## 3. Test Datasets

The testing package contains synthetic datasets representing different business domains.

| Dataset | Domain | Difficulty | Fields |
|---|---|---|---:|
| 01_HR.xlsx | Human Resources | Easy | 9 |
| 02_Retail.xlsx | Retail and Sales | Easy | 11 |
| 03_Finance.xlsx | Financial Transactions | Medium | 11 |
| 04_Healthcare.xlsx | Healthcare | Medium | 10 |
| 05_Logistics.xlsx | Logistics and Operations | Hard | 21 |
| 06_Arabic.xlsx | Arabic and Multilingual Data | Medium | 9 |

The datasets collectively contain 71 fields.

The test datasets include different naming conventions, data types, potential relationships, and deliberately introduced data quality issues.

All testing datasets are synthetic and intended for evaluation purposes.

## 4. Testing Resources

The following supporting files are provided separately:

### DataLens_Test_Datasets.zip

Contains the Excel datasets used during the testing phase.

### DataLens_Answer_Key.xlsx

Contains reference classifications, expected relationships, and known data quality issues.

The answer key should be used after the initial analysis to avoid influencing the testing process.

### DataLens_Test_Results.xlsx

Provides a structured format for recording testing results and performance metrics.

## 5. Testing Environment

Before starting the evaluation, record the following information:

- Tester name or identifier.
- Application version.
- Testing date.
- Operating system.
- Python version.
- Dataset name.
- Processing time.
- Relevant model configuration.

Using consistent application versions and configurations improves the reliability of comparisons.

## 6. Functional Testing Procedure

### Test 01 – Data Upload

1. Launch DataLens.
2. Select a test dataset.
3. Upload the Excel workbook.
4. Start the analysis.
5. Verify that the analysis completes successfully.

Expected result:

- The application processes the workbook without unexpected errors.
- Available worksheets and fields are identified.

### Test 02 – Overview

1. Open the Overview section.
2. Verify the total number of fields.
3. Verify the number of data groups.
4. Examine the review priority counters.
5. Examine domain distribution.
6. Examine confidence distribution.

Expected result:

- Summary indicators accurately reflect the analyzed dataset.
- Review counters are consistent with field-level statuses.
- Review colors are displayed correctly.

### Test 03 – Semantic Classification

1. Open Data Fields.
2. Examine each field classification.
3. Record the original engine classification.
4. Compare the classification against the answer key.
5. Identify incorrect, partially correct, and unresolved classifications.

Expected result:

- Recognizable fields receive relevant classifications.
- Ambiguous fields are not assigned unsupported meanings with excessive confidence.

Do not manually correct classifications before recording the original results.

### Test 04 – Relationship Discovery

1. Open Possible Relationships.
2. Examine the suggested source and target fields.
3. Review available match coverage and uniqueness indicators.
4. Compare the suggested relationships against the answer key.
5. Record correct, incorrect, and missing relationships.

Expected result:

- Relevant relationships are identified.
- Unmatched values and duplicate target values are considered.
- Candidate relationships are not presented as guaranteed database constraints.

### Test 05 – Data Quality Detection

1. Open Data Quality Findings.
2. Examine the detected issues.
3. Compare the findings against deliberately introduced quality issues.
4. Record correct detections, false positives, and missed issues.

Expected result:

The application identifies supported quality issues, such as:

- Missing values.
- Invalid formats.
- Invalid values.
- Inconsistent representations.
- Potential relationship inconsistencies.

### Test 06 – Data Value and Opportunities

1. Open Data Value & Opportunities.
2. Review the suggested analytical applications.
3. Examine the supporting classifications and relationships.
4. Review any preparation or verification requirements.

Expected result:

- Suggested opportunities are relevant to the available data.
- Missing analytical requirements are communicated.
- Unsupported analytical capabilities are not presented as confirmed.

### Test 07 – Manual Correction

1. Select an incorrectly classified or ambiguous field.
2. Open Field Details.
3. Select Suggest a Correction.
4. Enter the corrected classification.
5. Provide a reviewer identifier.
6. Provide a supporting reason.
7. Save the correction.

Expected result:

- The revised classification is displayed.
- The original engine decision remains available.
- Reviewer information and correction reasoning are retained.
- The corrected fields counter is updated appropriately.

### Test 08 – Reviewed Excel Export

1. Complete at least one manual classification correction.
2. Select Download Reviewed Excel.
3. Open the exported workbook.
4. Verify that the original worksheets are preserved.
5. Verify the reviewed classification information.
6. Verify the correction history.

Expected result:

- The workbook downloads successfully.
- Original source data remains unchanged.
- Reviewed classifications and correction history are included.

### Test 09 – Arabic Language Testing

1. Upload the Arabic test dataset.
2. Examine Arabic column names and values.
3. Review the suggested classifications.
4. Switch the interface language, if available.
5. Examine text readability and alignment.
6. Test manual correction and export.

Expected result:

- Arabic text is displayed correctly.
- Supported Arabic fields receive relevant classifications.
- Language switching does not prevent normal application use.

### Test 10 – User Experience

Evaluate the following aspects:

- Ease of uploading data.
- Clarity of the Overview.
- Ease of navigating between sections.
- Readability of classifications.
- Clarity of review priorities.
- Ease of correcting classifications.
- Ease of downloading reviewed results.

Record any confusing instructions or unnecessary steps.

## 7. Evaluation Metrics

### 7.1 Classification Accuracy

Measures the proportion of correctly classified fields.

Classification Accuracy (%) =
(Correctly Classified Fields / Total Evaluated Fields) × 100

Unresolved fields must be included in the total evaluated fields.

Partially correct classifications should be reported separately.

### 7.2 Semantic Coverage

Measures the proportion of fields that receive a semantic classification.

Semantic Coverage (%) =
(Fields With Suggested Classifications / Total Fields) × 100

A suggested classification is not necessarily a correct classification.

### 7.3 Automatic Classification Rate

Measures the proportion of fields classified without a request for human review.

Automatic Classification Rate (%) =
(Automatically Classified Fields / Total Fields) × 100

### 7.4 Automatic Classification Accuracy

Measures correctness among automatically classified fields.

Automatic Classification Accuracy (%) =
(Correct Automatically Classified Fields /
Total Automatically Classified Fields) × 100

If no fields are automatically classified, report this metric as N/A.

### 7.5 Required Review Rate

Measures the proportion of fields requiring mandatory human review.

Required Review Rate (%) =
(Review Required Fields / Total Fields) × 100

### 7.6 Relationship Precision

Measures the correctness of suggested relationships.

Relationship Precision (%) =
(Correctly Detected Relationships /
Total Detected Relationships) × 100

### 7.7 Relationship Recall

Measures the proportion of expected relationships detected by the system.

Relationship Recall (%) =
(Correctly Detected Relationships /
Total Expected Relationships) × 100

### 7.8 Data Quality Detection

Evaluate quality detection using:

- True positives: Correctly detected issues.
- False positives: Incorrectly reported issues.
- False negatives: Expected issues not detected.

Precision (%) = TP / (TP + FP) × 100

Recall (%) = TP / (TP + FN) × 100

Use the same issue definition and counting method across all datasets.

### 7.9 Processing Time

Record the total time required to complete dataset analysis.

Processing time should be evaluated alongside dataset size, model configuration, and system specifications.

### 7.10 User Satisfaction

Ask testers to rate the following aspects from 1 to 5:

| Rating | Description |
|---|---|
| 1 | Very Dissatisfied |
| 2 | Dissatisfied |
| 3 | Neutral |
| 4 | Satisfied |
| 5 | Very Satisfied |

Evaluation categories:

- Ease of use.
- Interface clarity.
- Classification usefulness.
- Review workflow.
- Export functionality.
- Overall experience.

## 8. Classification Evaluation Criteria

| Result | Definition |
|---|---|
| Correct | The classification matches the reference semantic meaning |
| Partially Correct | The classification is relevant but incomplete or overly general |
| Incorrect | The classification conflicts with the reference meaning |
| Undetermined | The engine could not identify a meaningful classification |

Equivalent semantic descriptions may be accepted when they represent the same underlying meaning.

The evaluation criteria should remain consistent across testers.

## 9. Test Case Reporting

Use the following structure when documenting test results:

| Attribute | Description |
|---|---|
| Test ID | Unique test identifier |
| Dataset | Tested workbook |
| Feature | Evaluated application component |
| Expected Result | Reference or intended behavior |
| Actual Result | Observed application behavior |
| Status | Pass, Fail, Partial Pass, or Not Tested |
| Severity | Critical, High, Medium, or Low |
| Evidence | Screenshot or supporting information |
| Notes | Additional observations |

## 10. Issue Severity

### Critical

- Application crashes.
- Dataset processing fails completely.
- Source data is corrupted.
- Exported results expose unauthorized information.

### High

- Incorrect classification of sensitive data.
- Incorrect classifications with automatic approval.
- Failure to save corrections.
- Failure to export reviewed results.

### Medium

- Incorrect or missing relationship suggestions.
- Unnecessary review requirements.
- Missing quality findings.
- Irrelevant analytical opportunities.

### Low

- Minor visual inconsistencies.
- Text formatting issues.
- Spacing and alignment problems.
- Non-blocking interface improvements.

## 11. User Acceptance Testing Checklist

- [ ] Application launches successfully.
- [ ] Excel files upload successfully.
- [ ] Dataset analysis completes.
- [ ] Overview indicators are displayed.
- [ ] Data fields are accessible.
- [ ] Classification results are understandable.
- [ ] Review priorities are clearly distinguished.
- [ ] Field details are accessible.
- [ ] Relationship findings are displayed when available.
- [ ] Data quality findings are displayed when available.
- [ ] Analytical opportunities are understandable.
- [ ] Manual corrections can be saved.
- [ ] Corrected results are displayed.
- [ ] Reviewed Excel can be downloaded.
- [ ] Original source worksheets are preserved.
- [ ] Navigation is clear and consistent.

## 12. Testing Guidelines

- Use synthetic or explicitly authorized datasets.
- Record original classifications before applying corrections.
- Do not modify the test datasets during baseline evaluation.
- Use the answer key only after recording initial results.
- Do not treat confidence scores as measured accuracy.
- Report incorrect suggestions as well as successful detections.
- Mark unavailable or undefined metrics as N/A.
- Capture screenshots of unexpected behavior.
- Record the application version for every test.
- Repeat affected tests after fixing identified issues.

## 13. Release Readiness

Before final submission, the team should verify that:

- Core application workflows operate successfully.
- All planned datasets have been evaluated.
- Classification accuracy has been independently measured.
- Relationship and quality findings have been evaluated.
- Manual correction and export functionality operate correctly.
- Critical issues have been resolved.
- Remaining limitations are documented.
- Testing results are available for the final presentation.

Final release approval should be based on observed testing results rather than confidence scores alone.

## 14. Related Documentation

- [User Guide](User_Guide.md)
- [Technical Documentation](Technical_Documentation.md)
- [Changelog](../Changelog.md)
- [Project README](../README.md)

---

## Conclusion

The testing phase provides evidence of DataLens functionality, classification performance, reliability, and usability.

The results will support final project improvements, team evaluation, and the presentation of verified project outcomes.