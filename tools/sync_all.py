#!/usr/bin/env python3
"""
tools/sync_all.py
=================
Orquestador CLI único para el ecosistema CV & Portafolio de Eduard Criollo Yule.

Ejecuta en secuencia idempotente:
  1. optimize_assets.py         (derivadas ligeras web/print + compresión certificados)
  2. sync_projects.py           (GitHub API públicos/privados + overrides locales)
  3. generate_graphics.py       (SVGs por proyecto + panel analítico global)
  4. translate_i18n.py          (traducción incremental ES -> EN con caché SHA-256)
  5. build_bundle.py            (data/bundle.js bilingüe + analítica)
  6. export_pdf.py              (6 PDFs oficiales < 5 MB con Brave/Chromium + gs)
  7. verify_privacy_compliance  (auditoría PII + gate < 5 MB)

Uso:
    python3 tools/sync_all.py --strict-size
    python3 tools/sync_all.py --skip-github --skip-translate
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent
TOOLS_DIR = WORKSPACE_ROOT / "tools"


def run_step(label: str, cmd: list[str]) -> None:
    print(f"\n>>> [{label}] {' '.join(cmd)}", flush=True)
    res = subprocess.run(cmd, cwd=str(WORKSPACE_ROOT))
    if res.returncode != 0:
        print(f"[ABORT] Falló etapa '{label}' (exit {res.returncode}).", file=sys.stderr)
        sys.exit(res.returncode)


def main() -> None:
    parser = argparse.ArgumentParser(description="Orquestador completo del pipeline CV & Portafolio.")
    parser.add_argument("--skip-github", action="store_true", help="No consultar GitHub API (usar caché local).")
    parser.add_argument("--skip-translate", action="store_true", help="No llamar API de traducción (solo caché/glosario).")
    parser.add_argument("--skip-pdf", action="store_true", help="Omitir exportación de PDFs.")
    parser.add_argument("--strict-size", action="store_true", help="Fallar si algún PDF >= 5 MB o 2P > 2 páginas.")
    args = parser.parse_args()

    py = sys.executable

    run_step("1/7 OPTIMIZAR ACTIVOS", [py, str(TOOLS_DIR / "optimize_assets.py")])

    sync_cmd = [py, str(TOOLS_DIR / "sync_projects.py")]
    if args.skip_github:
        sync_cmd.append("--offline")
    run_step("2/7 SINCRONIZAR PROYECTOS", sync_cmd)

    run_step("3/7 GENERAR GRÁFICOS SVG", [py, str(TOOLS_DIR / "generate_graphics.py")])

    tr_cmd = [py, str(TOOLS_DIR / "translate_i18n.py")]
    if args.skip_translate:
        tr_cmd.append("--offline")
    run_step("4/7 TRADUCCIÓN INCREMENTAL ES->EN", tr_cmd)

    run_step("5/7 COMPILAR BUNDLE SSOT", [py, str(TOOLS_DIR / "build_bundle.py")])

    if not args.skip_pdf:
        pdf_cmd = [py, str(TOOLS_DIR / "export_pdf.py"), "--skip-bundle"]
        if args.strict_size:
            pdf_cmd.append("--strict-size")
        run_step("6/7 EXPORTAR 6 PDFs (< 5 MB)", pdf_cmd)

    run_step("7/7 AUDITORÍA PII & TAMAÑOS", [py, str(TOOLS_DIR / "verify_privacy_compliance.py")])

    print("\n✅ Pipeline completo finalizado exitosamente.")


if __name__ == "__main__":
    main()
