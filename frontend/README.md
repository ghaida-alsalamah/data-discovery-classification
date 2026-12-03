# DataLens frontend — Release 11

See the [project README](../README.md) for installation and model setup. From the project root, run:

```powershell
.\.venv\Scripts\python.exe -m streamlit run frontend/app.py
```

Select Local Analysis and upload a synthetic Excel workbook. The interface includes Overview, Data Import, Data Fields, English/Arabic display, semantic evidence and strength scores, privacy/governance proposals and review reasons, declared and candidate relationships, manual corrections and reviewed Excel export. Loading overlay and governance cards were tested with simulated engine responses; verify them on the actual checkout.

Corrections are session-local; export preserves original cell values and adds classification/correction records. A correction does not automatically recompute governance or original evidence strength. Candidate relationships and governance proposals require review. Use synthetic data for testing; external AI is not required. See [review checklist](../docs/TESTER_CHECKLIST.md).
