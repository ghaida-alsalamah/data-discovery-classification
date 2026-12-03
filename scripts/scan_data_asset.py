"""Read-only SQLite data discovery with optional upstream pretrained classifiers."""
import argparse
from contextlib import ExitStack
from dataclasses import asdict
import json
import os
import sys

import httpx
from pathlib import Path
from time import perf_counter

from backend.app.classification.ai_evidence import DEFAULT_MODEL_PATH, PresidioEvidence, SemanticEvidence
from backend.app.classification.context_provider import CatalogProvider, FreeCatalogProvider
from backend.app.classification.contextual_catalog import EntityEvidence, classify as classify_context
from backend.app.classification.discovery_evidence import descriptions, enrich
from backend.app.classification.english import EnglishMetadata, classify_content, refine
from backend.app.classification.engine import HybridClassifier
from backend.app.classification.evidence_catalog import classify as classify_evidence
from backend.app.classification.local_llm import launch
from backend.app.classification.open_catalog import classify as classify_open
from backend.app.classification.pretrained import DIRECT_NATIVE, DODUO_MAP, DoDuo, PIIEngineer
from backend.app.classification.production_catalog import DIRECT_EXTENSIONS, EXTENDED, finalize as classify_default
from backend.app.classification.relational_catalog import refine as refine_relational
from backend.app.classification.reviews import apply_reviews
from backend.app.classification.taxonomy import TYPES
from backend.app.classification.upstream import collect, merge
from backend.app.connectors.sqlite import InformationAsset, SQLiteConnector
from backend.app.discovery.schema import discover
from backend.app.intelligence.domains import PURPOSES
from backend.app.intelligence.quality import verify_relationships
from backend.app.intelligence.service import analyze
from backend.app.profiling.columns import profile_database

ASSETS = Path(".models/upstream")
LOCAL_ROOT = Path(".models/local-llm")
FAST_MODEL = LOCAL_ROOT / "qwen2.5-1.5b-instruct-q4_k_m.gguf"
OPEN_MODEL = LOCAL_ROOT / "Qwen3-4B-Instruct-2507-Q3_K_M.gguf"
LOCAL_SERVER = LOCAL_ROOT / "bin/llama-server.exe"
CONTEXT_MODEL = LOCAL_ROOT / "Qwen3.5-4B-Q4_K_M.gguf"
CONTEXT_SERVER = LOCAL_ROOT / "b8400/llama-server.exe"
CONTEXT_THREADS = 6
CATALOG_MODES = {"contextual", "default", "enhanced", "english", "evidence", "relational", "open"}


class AssetScan:
    def __init__(self, mode="contextual", assets=ASSETS, dependency_root=Path(".deps"), *, runtime=None,
                 offline=False, local_model=None, local_server=None, provider=None, gpu_layers=0, datalens_refinement=False):
        self.datalens_refinement = datalens_refinement
        self.mode = mode
        self.runtime = runtime
        self.offline = offline
        self.local_model = local_model
        self.local_server = local_server or (CONTEXT_SERVER if mode == "contextual" else LOCAL_SERVER)
        self.provider = provider
        self.gpu_layers = gpu_layers
        self.entity = EntityEvidence() if mode == "contextual" else None
        if mode == "open" and runtime is None:
            raise ValueError("The open scanner requires a local inference runtime.")
        self.pii = PIIEngineer(assets / "pii") if mode in {"pii", "upstream"} else None
        self.doduo = None
        self.openmetadata = None
        if mode in {"doduo", "upstream"}:
            sys.path.append(str((dependency_root / "upstream-neural-v2").resolve()))
            self.doduo = DoDuo(dependency_root / "upstream-doduo",
                               assets / "doduo/viznet.pt", assets / "bert-tokenizer")
        if mode == "openmetadata":
            sys.path.append(str((dependency_root / "upstream-om").resolve()))
            from .upstream_openmetadata import OpenMetadataPII
            self.openmetadata = OpenMetadataPII()
        self.detector = PresidioEvidence()
        model_ready = all((DEFAULT_MODEL_PATH / name).is_file() for name in ("tokenizer.json", "onnx/model.onnx"))
        semantic = SemanticEvidence(DEFAULT_MODEL_PATH) if model_ready or mode not in CATALOG_MODES else None
        self.baseline = HybridClassifier(EnglishMetadata(semantic) if mode == "english" and semantic else semantic)

    def scan(self, db_path, *, dictionary=None, owner=None, description=None, reviews=None):
        started = perf_counter()
        runtime = None if self.offline else self.runtime
        status = "offline" if self.offline or self.local_model is None else "unavailable"
        provider = self.provider if not self.offline else None
        with ExitStack() as stack:
            if (self.mode in {"default", "contextual"} and runtime is None and provider is None
                    and not self.offline and self.local_model is not None):
                try:
                    runtime = stack.enter_context(launch(
                        self.local_server, self.local_model, threads=CONTEXT_THREADS if self.mode == "contextual" else 4,
                        context_size=6144 if self.mode == "contextual" else 4096, gpu_layers=self.gpu_layers,
                    ))
                except (OSError, RuntimeError):
                    pass
            if runtime is not None:
                status = "local"
            if self.mode == "contextual" and runtime is not None and provider is None:
                provider = CatalogProvider(runtime.client, runtime.address, "local-catalog", runtime=runtime)
            if provider is not None:
                status = "approved_https" if provider.remote else "local"
            return self._scan(db_path, dictionary, owner, description, reviews, runtime, provider, status, started)

    def _scan(self, db_path, dictionary, owner, description, reviews, runtime, provider, status, started):
        name = db_path.stem
        asset = InformationAsset(name, description or "Read-only data discovery", owner or "unknown")
        with SQLiteConnector(db_path, asset).connect() as connection:
            if self.mode in CATALOG_MODES:
                connection.exec_driver_sql("BEGIN")
            schema, relationships = discover(connection)
            profiles = profile_database(connection, schema, 500, self.detector)
            base = self.baseline.classify(schema, profiles)
            if self.datalens_refinement and self.mode in {"contextual", "default"}:
                from backend.app.classification.datalens_reasoning import snapshot, reconcile
                initial_evidence = snapshot(base)
            checks = None
            context_summary = None
            if self.mode in CATALOG_MODES:
                schema["asset"] = asdict(asset)
                checks = verify_relationships(connection, schema, relationships)
                if self.mode in {"contextual", "default", "english", "evidence", "relational", "open"}:
                    metadata = descriptions(dictionary)
                    samples_by_table = {t["name"]: collect(connection, t, profiles[t["name"]])
                                        for t in schema["tables"]}
                if self.mode in {"contextual", "default", "evidence", "relational", "open"}:
                    base = classify_evidence(base, schema, profiles, samples_by_table, relationships,
                                             checks, metadata, asset_description=description)
                    if self.mode in {"contextual", "default"}:
                        base = classify_default(connection, base, schema, profiles, samples_by_table, relationships,
                                                checks, metadata, None if self.mode == "contextual" else runtime)
                        if self.mode == "contextual":
                            base, context_summary = classify_context(provider, self.entity, connection, base, schema,
                                                                     profiles, samples_by_table, relationships, checks)
                    elif self.mode == "open":
                        base = classify_open(runtime, connection, base, schema, profiles, relationships,
                                             checks, metadata)
                    elif self.mode == "relational":
                        base = refine_relational(connection, base, schema, profiles, samples_by_table,
                                                 relationships, checks, metadata)
                else:
                    if self.mode == "english":
                        classify_content(base, profiles, samples_by_table, metadata)
                    base = enrich(base, profiles, relationships, checks, dictionary, schema=schema,
                                  asset_description=description)
                    if self.mode == "english":
                        base = refine(base, profiles, metadata, relationships, checks, schema)
            candidate_relationships = []
            if self.datalens_refinement and self.mode in {"contextual", "default"}:
                from backend.app.classification.datalens_refinement import refine, relationship_candidates
                catalog_evidence = snapshot(base)
                local_samples = {t["name"]: collect(connection, t, profiles[t["name"]], sample_limit=500) for t in schema["tables"]}
                from backend.app.classification.datalens_evidence import measure_samples, recover_roles
                measure_samples(profiles, local_samples)
                base = refine(base, schema, local_samples)
                candidate_relationships = relationship_candidates(connection, schema, profiles)
                from backend.app.classification.datalens_v15 import improve
                from backend.app.classification.datalens_v16 import improve_context
                base = improve_context(base, local_samples, candidate_relationships)
                base = improve(base, local_samples, candidate_relationships)
                from backend.app.classification.datalens_v17_names import improve_names
                base = improve_names(base, local_samples)
                from backend.app.classification.datalens_v17_linkage import improve_workforce_linkage
                base = improve_workforce_linkage(base, local_samples, profiles)
                base = reconcile(base, profiles, initial_evidence, catalog_evidence)
                base = recover_roles(base, profiles, local_samples, candidate_relationships, schema)
                from backend.app.classification.datalens_v17_hypothesis import recover_meanings
                base = recover_meanings(base, profiles, local_samples, schema)
                from backend.app.classification.datalens_context_recovery import recover_contextual
                base = recover_contextual(base, profiles, local_samples, schema)
                from backend.app.classification.datalens_confidence import fuse
                base = fuse(base, profiles, local_samples, candidate_relationships, initial_evidence, catalog_evidence)
                from backend.app.classification.datalens_decision import decide
                base = decide(base, profiles)
            baseline = {(row["table_name"], row["column_name"]): row for row in base}
            baseline_seconds = perf_counter() - started
            predictions, native = [], {}
            for table in schema["tables"]:
                tname = table["name"]
                samples = (collect(connection, table, profiles[tname])
                           if (self.pii or self.doduo or self.openmetadata) else {})
                semantic = self.doduo.scan_table(samples) if self.doduo else {}
                for col in table["columns"]:
                    cname = col["name"]
                    key = (tname, cname)
                    prior = baseline[key]
                    ner = self.pii.scan_column(samples[cname]) if self.pii else None
                    om = self.openmetadata.classify(samples[cname], col) if self.openmetadata else None
                    scores = semantic.get(cname)
                    if self.mode == "upstream" or self.mode == "pii":
                        prediction = merge(prior, profiles[tname][cname], ner, scores, tname, cname)
                    else:
                        prediction = dict(prior)
                        label = DIRECT_NATIVE.get(prior["semantic_type"]) if prior["personal_data"] == "yes" else None
                        if self.mode in {"contextual", "default"}:
                            label = (label or DIRECT_EXTENSIONS.get(prior["semantic_type"])
                                     if prior["personal_linkage"] == "direct" else None)
                        prediction.update(direct_pii_type=label, direct_pii_status="yes" if label else "uncertain")
                    predictions.append(prediction)
                    native.setdefault(tname, {})[cname] = {
                        "pii": ner, "doduo": scores, "openmetadata": om,
                        "doduo_mapped": DODUO_MAP.get(scores[0]["type"]) if scores else None,
                    }
            review_history = []
            if reviews is not None:
                extensions = ({row["semantic_type"]: row["semantic_category"] for row in predictions
                               if row["semantic_type"] not in TYPES} | EXTENDED if self.mode in {"contextual", "default"} else None)
                review_history = apply_reviews(predictions, reviews, semantic_extensions=extensions)
            if self.mode in CATALOG_MODES:
                for row in predictions:
                    kind = row["semantic_type"]
                    row["field_meaning"] = (TYPES[kind].english if kind in TYPES else
                                            kind.replace("_", " ") + (" (verified content label)" if
                                            row.get("semantic_verified") else " (provisional context label)"))
                    row["potential_value"] = PURPOSES.get(row["data_domain"], "Confirm the domain before using this field.")
                    row.setdefault("review_status", "pending" if row["review_required"] else "unreviewed")
            if self.datalens_refinement and self.mode in {"contextual", "default"}:
                from backend.app.classification.datalens_governance import classify as classify_governance
                from backend.app.classification.datalens_privacy_evidence import field_evidence, inferred_links
                field_evidence(predictions, local_samples)
                person_links = inferred_links(connection, schema, profiles, predictions)
                field_evidence(predictions, local_samples, person_links)
                classify_governance(predictions, relationships, checks, inferred_person_links=person_links)
            relationship_inventory = None
            if self.datalens_refinement:
                from backend.app.intelligence.datalens_relationships import inventory, merge_candidates
                relationship_inventory = inventory(connection, schema, relationships, profiles, checks or {})
                relationship_inventory["candidates"] = merge_candidates(relationship_inventory, candidate_relationships)
            inference_seconds = perf_counter() - started - baseline_seconds
            domains, quality, opportunities = analyze(connection, schema, relationships, profiles,
                                                       predictions, use_environment=False,
                                                       relationship_checks=checks)
        report = {
            "mode": self.mode, "schema": schema, "relationships": relationships, "profiles": profiles,
            "classifications": predictions, "native_predictions": native, "domains": domains,
            "quality": quality, "opportunities": opportunities, "timing_seconds": {
                "discovery_profile_current": baseline_seconds, "added_model_inference": inference_seconds,
                "total": perf_counter() - started,
            },
        }
        if self.datalens_refinement:
            report["datalens_relationship_inventory"] = relationship_inventory
            # Report-only candidates; the semantic and privacy pipelines have already completed.
            report["datalens_relationship_candidates"] = relationship_inventory["candidates"] if relationship_inventory is not None else candidate_relationships
            report["governance_relationship_checks"] = checks or {}
            report["governance_inferred_person_links"] = person_links if self.mode in {"contextual", "default"} else []
            from backend.app.intelligence.datalens_value import derive
            report["datalens_value"] = derive(report)
        if self.mode in CATALOG_MODES:
            report["review_history"] = review_history
        if self.mode in {"contextual", "default"}:
            report["context_runtime"] = status
            if context_summary is not None:
                report["context_summary"] = context_summary
            for table in profiles.values():
                for profile in table.values():
                    # An extreme, or a statistic on a singleton, can reveal an exact numeric value.
                    profile["numeric_statistics"] = None
        return report


def write_report(path, report):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--engine", choices=("contextual", "default", "open", "relational", "evidence", "english", "enhanced",
                                             "current", "pii", "doduo", "openmetadata", "upstream"), default="contextual")
    parser.add_argument("--dictionary", type=Path, help="Optional JSON database, table and field descriptions")
    parser.add_argument("--owner", help="Source asset owner as supplied by the operator")
    parser.add_argument("--description", help="Asset description supplied by the operator and included in the export")
    parser.add_argument("--reviews", type=Path, help="Ordered JSON specialist corrections to apply to the catalog")
    parser.add_argument("--model", type=Path, help="Local GGUF model override")
    parser.add_argument("--offline", action="store_true", help="Run the default scanner without contextual inference")
    parser.add_argument("--llama-server", type=Path)
    parser.add_argument("--gpu-layers", type=int, default=0, help="Local llama.cpp offload layers")
    parser.add_argument("--provider", action="store_true",
                        help="Use the approved OpenAI-compatible endpoint from the LLM_* environment")
    parser.add_argument("--free-provider", choices=("groq", "gemini"),
                        help="Use a dedicated Free account. Gemini is for synthetic data only.")
    parser.add_argument("--experimental-purpose-domains", action="store_true",
                        help="Evaluate the experimental domain grouping with a free provider")
    args = parser.parse_args()
    if args.experimental_purpose_domains and not args.free_provider:
        parser.error("--experimental-purpose-domains requires --free-provider")
    if args.free_provider and (args.engine != "contextual" or args.offline or args.provider):
        parser.error("--free-provider requires the contextual scanner and cannot be combined with --offline or --provider")
    if (args.dictionary or args.reviews) and args.engine not in CATALOG_MODES:
        parser.error("--dictionary and --reviews require a catalog scanner")
    data = json.loads(args.dictionary.read_text(encoding="utf-8")) if args.dictionary else None
    reviews = json.loads(args.reviews.read_text(encoding="utf-8")) if args.reviews else None
    if args.offline and args.engine not in {"contextual", "default"}:
        parser.error("--offline applies to the contextual and default scanners")
    if args.provider and (args.engine != "contextual" or args.offline):
        parser.error("--provider requires the contextual scanner without --offline")
    with ExitStack() as stack:
        runtime = (stack.enter_context(launch(args.llama_server or LOCAL_SERVER, args.model or OPEN_MODEL))
                   if args.engine == "open" else None)
        provider = None
        if args.free_provider:
            client = stack.enter_context(httpx.Client(timeout=35, trust_env=False, follow_redirects=False))
            provider = FreeCatalogProvider(client, args.free_provider)
            provider.experimental_purpose_domains = args.experimental_purpose_domains
        if args.provider:
            base_url = os.environ.get("LLM_BASE_URL", "")
            model = os.environ.get("LLM_MODEL", "")
            if not base_url or not model:
                parser.error("--provider requires LLM_BASE_URL and LLM_MODEL")
            client = stack.enter_context(httpx.Client(timeout=90, trust_env=False, follow_redirects=False))
            provider = CatalogProvider(client, base_url, model, api_key=os.environ.get("LLM_API_KEY", ""), remote=True)
        scanner = AssetScan(args.engine, runtime=runtime, offline=args.offline,
                            local_server=args.llama_server, local_model=args.model, provider=provider,
                            gpu_layers=args.gpu_layers)
        write_report(args.output, scanner.scan(
            args.database, dictionary=data, owner=args.owner, description=args.description, reviews=reviews,
        ))
