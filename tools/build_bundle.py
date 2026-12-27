#!/usr/bin/env python3
"""
tools/build_bundle.py
=====================
Compila la fuente única de verdad (/data/*.json + /data/analytics.json)
hacia /data/bundle.js (window.CV_DATA y window.CV_DATA_EN) para soporte
instantáneo 100% offline (file:///) y en GitHub Pages.

Uso:
    python3 tools/build_bundle.py
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = WORKSPACE_ROOT / "data"

SW_PATH = DATA_DIR / "profile_software.json"
CR_PATH = DATA_DIR / "profile_creative.json"
CERTS_PATH = DATA_DIR / "certifications.json"
PROJS_PATH = DATA_DIR / "projects.json"

SW_EN_PATH = DATA_DIR / "profile_software_en.json"
CR_EN_PATH = DATA_DIR / "profile_creative_en.json"
CERTS_EN_PATH = DATA_DIR / "certifications_en.json"
PROJS_EN_PATH = DATA_DIR / "projects_en.json"

ANALYTICS_PATH = DATA_DIR / "analytics.json"
BUNDLE_PATH = DATA_DIR / "bundle.js"


def load_json(path: Path) -> dict:
    """Carga un archivo JSON garantizando codificación UTF-8."""
    if not path.exists():
        return {}
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def build_bundle() -> None:
    """Genera data/bundle.js combinando los archivos JSON madre (ES, EN y analítica SVG)."""
    print("=" * 68)
    print(" COMPILADOR DETERMINISTA DE BUNDLE // SSOT BILINGÜE (ES & EN)")
    print("=" * 68)

    try:
        sw_data = load_json(SW_PATH)
        cr_data = load_json(CR_PATH)
        certs_raw = load_json(CERTS_PATH)
        projs_raw = load_json(PROJS_PATH)

        certs_list = certs_raw.get("certifications", [])
        projs_list = projs_raw.get("projects", [])

        sw_en_data = load_json(SW_EN_PATH) or sw_data
        cr_en_data = load_json(CR_EN_PATH) or cr_data
        certs_en_raw = load_json(CERTS_EN_PATH)
        projs_en_raw = load_json(PROJS_EN_PATH)

        certs_en_list = certs_en_raw.get("certifications", []) or certs_list
        projs_en_list = projs_en_raw.get("projects", []) or projs_list

        analytics_raw = load_json(ANALYTICS_PATH)
        analytics_es = analytics_raw.get("es", {})
        analytics_en = analytics_raw.get("en", {})
        stats = analytics_raw.get("stats", {})

        meta = {
            "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "projects_summary": projs_raw.get("summary", stats),
            "certifications_count": len(certs_list),
            "github_user": projs_raw.get("github_user", "EduardCY"),
        }

        bundle_obj_es = {
            "profile_software": sw_data,
            "profile_creative": cr_data,
            "certifications": certs_list,
            "projects": projs_list,
            "analytics": analytics_es,
            "meta": meta,
        }

        bundle_obj_en = {
            "profile_software": sw_en_data,
            "profile_creative": cr_en_data,
            "certifications": certs_en_list,
            "projects": projs_en_list,
            "analytics": analytics_en or analytics_es,
            "meta": meta,
        }

        bundle_combined = {
            **bundle_obj_es,
            "es": bundle_obj_es,
            "en": bundle_obj_en,
        }

        bundle_content = (
            "/**\n"
            " * @fileoverview Bundle consolidado SSOT bilingüe (ES / EN) + analítica SVG.\n"
            " * Generado automáticamente por tools/build_bundle.py.\n"
            " * NO EDITAR DIRECTAMENTE. Edita /data/*.json o /data/projects_meta.json.\n"
            " */\n\n"
            "window.CV_DATA = " + json.dumps(bundle_combined, ensure_ascii=False, indent=2) + ";\n\n"
            "window.CV_DATA_EN = " + json.dumps(bundle_obj_en, ensure_ascii=False, indent=2) + ";\n"
        )

        with open(BUNDLE_PATH, "w", encoding="utf-8") as f:
            f.write(bundle_content)

        size_kb = BUNDLE_PATH.stat().st_size / 1024
        print(f"  [EXITO] Bundle compilado : {BUNDLE_PATH.relative_to(WORKSPACE_ROOT)} ({size_kb:.1f} KB)")
        print(f"  - Certificaciones : {len(certs_list)} ES / {len(certs_en_list)} EN")
        print(f"  - Proyectos       : {len(projs_list)} ES / {len(projs_en_list)} EN")
        print(f"  - Analítica SVG   : {'OK' if analytics_es else 'PENDING'}")
        print("=" * 68)

    except Exception as e:
        print(f"[ERROR] Falló la compilación del bundle: {e}")
        sys.exit(1)


if __name__ == "__main__":
    build_bundle()
