# DataLens V17 — Contextual Reasoning 01

Incremental backend-only patch for V16 + V17 UI. Includes Backend 01 and Backend 02 so it can be applied whether or not either was installed. Back up your project first. Copy these files into the repository root; replace matching files. Do not remove .venv, .models, frontend, or Git metadata.

## Changes
- Preserve a verified same-type result when a legacy refinement merely corroborates it.
- Capture original HybridClassifier and catalog evidence before DataLens refinements, restore positive evidence only for the same selected type and stages without recorded conflicts, and deduplicate it.
- Count canonical evidence families rather than treating aliases and repeated format checks as independent families.
- Use existing aggregate profiling (up to 500 non-null values) to corroborate email/date/currency/Boolean formats and numeric representation. For new numeric semantic suggestions, require a unique exact taxonomy alias and domain evidence from table metadata or verified neighboring fields. Numeric representation alone does not determine business meaning.
- New suggestions are provisional and do not resolve privacy. No new automatic acceptance rules, calibrated confidence, relationship verification, or field-specific value changes. Existing name and workforce linkage patches are included. No new cloud requests or raw values exported by this patch.

## Verification
25 targeted tests passed (7 new + 18 existing), Python syntax compilation passed. Full scanner execution was blocked by missing phonenumbers and other optional/runtime assets in the build environment; test on your configured machine. No claim of improved benchmark accuracy yet.

From the project root:
```powershell
.\.venv\Scripts\python.exe -m pytest -q tests/test_datalens_reasoning.py tests/test_datalens_v14.py tests/test_datalens_v15.py tests/test_datalens_v16.py tests/test_datalens_v17_names.py tests/test_datalens_v17_linkage.py
.\.venv\Scripts\python.exe -m streamlit run frontend/app.py
```
Re-upload 01_HR.xlsx using Local Analysis without manual corrections. Inspect full_name, email, salary and employment_status evidence. Existing review policy remains conservative; a later phase will address review decisions and confidence calibration. Repeat with an unseen dataset after development, before measuring accuracy.
