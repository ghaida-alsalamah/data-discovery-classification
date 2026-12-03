# DataLens | Release 11 — external review candidate

Elm Challenge 1 — Data discovery and classification prototype. Built on the team's original Scanner Core (Ghaida and team); retains the original backend and integrates the DataLens review interface. See `docs/release_history/README_UPSTREAM.md` for original attribution and historical architecture. This release is a candidate for independent testing, not production-ready or legally certified.

## Run locally (Windows PowerShell, Python 3.11)
Clone the repository and check out the `frontend-ui` branch (or open an existing checkout of that branch in VS Code). Run the following commands from the project root. For an already configured environment, skip virtual-environment creation. No API key is required for Local Analysis.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-ui.txt
.\.venv\Scripts\python.exe -m streamlit run frontend/app.py
```

Optional model assets to reproduce the tested local evidence configuration (download separately; internet required for installation):

```powershell
.\.venv\Scripts\python.exe -m pip install https://github.com/explosion/spacy-models/releases/download/en_core_web_md-3.8.0/en_core_web_md-3.8.0-py3-none-any.whl
.\.venv\Scripts\hf.exe download sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 tokenizer.json onnx/model.onnx --revision e8f8c211226b894fcb81acc59f3b34ba3efd5f42 --local-dir .models/minilm
```
Restart Streamlit after installing assets. The user's DEV run recorded `minilm_loaded: true`. Missing optional assets can change outputs; record them when reporting comparisons. Dependency installation and full runtime on a fresh machine have not been verified in this reconstructed package. If a package is unavailable, report the exact error and environment; do not silently change classifier dependencies for a formal comparison.

Open the localhost URL printed by Streamlit. Choose **Local Analysis**, select a synthetic Excel workbook, click Analyze data, inspect Overview, Data Fields and Data Import, then try a correction and reviewed Excel download. Use a synthetic workbook supplied separately by the team for smoke testing, and separate unfamiliar synthetic datasets for independent testing. No sample data or answer keys are included in this documentation update. For SQLite CLI smoke testing (replace `PATH_TO_SYNTHETIC_DB` with a real local synthetic SQLite file):

```powershell
.\.venv\Scripts\python.exe -m scripts.scan_data_asset PATH_TO_SYNTHETIC_DB data/demo_catalog.json --offline
```

## Scope and limitations
- Local scan, semantic grouping, evidence/score, review, PDPL proposals, NDMO impact-review guidance, relationship candidates, quality-aware usage suggestions, bilingual interface and Excel export.
- Confidence is a heuristic evidence-strength score, not probability or measured accuracy. Human corrections do not change original engine confidence or automatically recompute governance; exported assessments require reassessment.
- NDMO actual level depends on impact and approval. DEV scoring uses explicit benchmark-only assumptions. No permission to disclose is granted by this prototype.
- Groq is optional legacy cloud code; Gemini was evaluated only partially on synthetic DEV; neither cloud option is required or validated for this delivery. Existing AI UI still selects Groq. Use Local Analysis and do not upload real personal or confidential data.
- The latest user run on 101 DEV fields is summarized in `docs/DEV_EVALUATION_SUMMARY.md`. Do not interpret 100% auto accuracy as overall accuracy. Independent TEST has not been scored or opened by the developer in this packaging task.
- The separately assembled release archive was reconstructed from V16 and released overlays; its scanner source hashes matched the Release 11 user run. This documentation update does not modify the scanner. UI polish was tested with simulated responses; verify the full engine and loading overlay in the actual checkout. Do not commit `.env`, keys, virtual environments, model binaries, DEV truth files or sealed TEST answers.

Read `docs/HANDOFF_AR.md` and `docs/TESTER_CHECKLIST.md` before testing. Historical README files and `docs/SCANNER_CORE_HANDOVER.md` describe older versions of the core and are retained for attribution and integration history; this README and `docs/HANDOFF_AR.md` describe the current release.
