import base64
import os
import httpx
from io import BytesIO
import sqlite3
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.scan_data_asset import AssetScan

from review_export import reviewed_workbook
from openpyxl import load_workbook

def workbook_preview(content):
    book = load_workbook(BytesIO(content), read_only=True, data_only=True)
    try:
        return {sheet.title: [[str(v) if v is not None else "" for v in row]
                              for row in sheet.iter_rows(min_row=2, max_row=min(sheet.max_row or 1, 6), max_col=min(sheet.max_column or 1, 12), values_only=True)]
                for sheet in book.worksheets}
    finally:
        book.close()



ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)

def scan_excel(upload, settings=None):
    settings = settings or {}
    mode = settings.get("mode", "local")
    if mode not in ("local", "ai"):
        raise ValueError("Invalid analysis mode")
    dictionary = settings.get("dictionary")
    owner = str(settings.get("owner") or "").strip()[:200] or None
    description = str(settings.get("description") or "").strip()[:1000] or None
    if dictionary is not None:
        from backend.app.classification.discovery_evidence import descriptions
        descriptions(dictionary)
    if mode == "ai" and settings.get("approved") is not True:
        raise ValueError("Cloud analysis requires explicit approval")
    upload.seek(0)
    with TemporaryDirectory() as folder:
        database = Path(folder) / "workbook.sqlite"
        connection = sqlite3.connect(database)
        try:
            count = 0
            with pd.ExcelFile(upload, engine="openpyxl") as book:
                for sheet in book.sheet_names:
                    frame = book.parse(sheet)
                    if not frame.empty:
                        frame.to_sql(sheet, connection, index=False)
                        count += 1
        finally:
            connection.close()
        if count == 0:
            raise ValueError("الملف خالٍ من صفوف البيانات / Empty workbook")
        if mode == "local":
            scanner = AssetScan(offline=True, datalens_refinement=True)
            catalog = scanner.scan(database, dictionary=dictionary, owner=owner, description=description)
        else:
            from backend.app.classification.context_provider import FreeCatalogProvider
            if not (ROOT / ".env").is_file():
                raise ValueError("Configure GROQ_API_KEY in the project root .env file first")
            with httpx.Client(timeout=35, trust_env=False, follow_redirects=False) as client:
                provider = FreeCatalogProvider(client, "groq", env_path=ROOT / ".env")
                scanner = AssetScan(provider=provider, datalens_refinement=True)
                catalog = scanner.scan(database, dictionary=dictionary, owner=owner, description=description)
        catalog["schema"]["asset"]["source_workbook"] = str(settings.get("source_name") or "Workbook")[:255]
        catalog["datalens_analysis"] = {"requested_mode": mode, "runtime": catalog.get("context_runtime"),
            "dictionary_supplied": dictionary is not None,
            "entity_model_loaded": (catalog.get("context_summary") or {}).get("entity_model_loaded"),
            "minilm_loaded": getattr(scanner.baseline, "semantic", None) is not None}
        return catalog



st.set_page_config(page_title="DataLens", layout="wide")
st.markdown("""<style>.block-container{padding:2.6rem .5rem 0;max-width:1500px}
iframe[title$="datalens_workspace"] {
    height: calc(100vh - 4rem) !important;
    height: calc(100dvh - 4rem) !important;
}
</style>""", unsafe_allow_html=True)
workspace = components.declare_component("datalens_workspace", path=str(Path(__file__).resolve().parent / "web"))
reply = st.session_state.get("scan_reply", {})
export = st.session_state.get("export_reply", {})
request = workspace(reply=reply, export=export, key="workspace", default=None)
if isinstance(request, dict) and request.get("id") not in (None, reply.get("id"), export.get("id")):
    request_id = request["id"]
    if request.get("action") == "export":
        try:
            source = st.session_state.get("workbook_source")
            if not source or request.get("scan_id") != source["id"]:
                raise ValueError("Please upload the workbook again")
            content = reviewed_workbook(source["bytes"], source["catalog"],
                                        request["reviews"], request.get("arabic") is True)
            result = {"file": base64.b64encode(content).decode("ascii"),
                      "name": source["name"] + "_reviewed.xlsx"}
        except Exception as error:
            result = {"error": str(error)}
        st.session_state.export_reply = {"id": request_id, **result}
    else:
        try:
            content = base64.b64decode(request["workbook"], validate=True)
            catalog = scan_excel(BytesIO(content), {**(request.get("settings") or {}), "source_name": Path(request.get("name") or "Workbook").name})
            st.session_state.workbook_source = {
                "id": request_id, "bytes": content, "catalog": catalog,
                "name": Path(request.get("name") or "DataLens.xlsx").stem,
            }
            result = {"catalog": catalog, "preview": {}}
        except Exception as error:
            result = {"error": str(error)}
        st.session_state.scan_reply = {"id": request_id, **result}
        st.session_state.export_reply = {}
    st.rerun()
