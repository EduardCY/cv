#!/usr/bin/env python3
"""
tools/export_pdf.py
===================
Exportador multiplataforma de PDFs optimizados (< 5 MB, objetivo ~0.5–1.5 MB)
utilizando servidor HTTP temporal local + Brave/Chromium/Edge Headless +
post-compresión con Ghostscript (`gs`).

Genera las 6 salidas oficiales (3 variantes × 2 idiomas) + 2 copias de compatibilidad:
  1. 01_Software_Dev/cv_web/cv_software_completo.pdf
  2. 01_Software_Dev/cv_web/cv_software_completo_en.pdf
  3. 01_Software_Dev/cv_web/cv_software_compacto_2p.pdf (+ alias cv_software.pdf)
  4. 01_Software_Dev/cv_web/cv_software_compacto_2p_en.pdf (+ alias cv_software_en.pdf)
  5. 01_Software_Dev/cv_plain_text/cv_plain.pdf
  6. 01_Software_Dev/cv_plain_text/cv_plain_en.pdf

Uso:
    python3 tools/export_pdf.py
    python3 tools/export_pdf.py --strict-size
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent
MAX_PDF_BYTES = 5 * 1024 * 1024  # 5 MB tope estricto
WARN_PDF_BYTES = 2 * 1024 * 1024  # Advertencia > 2 MB

try:
    from build_bundle import build_bundle
except ImportError:
    sys.path.append(str(Path(__file__).resolve().parent))
    from build_bundle import build_bundle

TARGETS = [
    {
        "name": "CV Software Completo [ES]",
        "path": "01_Software_Dev/cv_web/cv_software.html?mode=full&lang=es",
        "output": WORKSPACE_ROOT / "01_Software_Dev" / "cv_web" / "cv_software_completo.pdf",
    },
    {
        "name": "CV Software Completo [EN]",
        "path": "01_Software_Dev/cv_web/cv_software_en.html?mode=full&lang=en",
        "output": WORKSPACE_ROOT / "01_Software_Dev" / "cv_web" / "cv_software_completo_en.pdf",
    },
    {
        "name": "CV Software Ejecutivo 2P [ES]",
        "path": "01_Software_Dev/cv_web/cv_software.html?mode=compact&lang=es",
        "output": WORKSPACE_ROOT / "01_Software_Dev" / "cv_web" / "cv_software_compacto_2p.pdf",
        "compat_copy": WORKSPACE_ROOT / "01_Software_Dev" / "cv_web" / "cv_software.pdf",
        "max_pages": 2,
    },
    {
        "name": "CV Software Ejecutivo 2P [EN]",
        "path": "01_Software_Dev/cv_web/cv_software_en.html?mode=compact&lang=en",
        "output": WORKSPACE_ROOT / "01_Software_Dev" / "cv_web" / "cv_software_compacto_2p_en.pdf",
        "compat_copy": WORKSPACE_ROOT / "01_Software_Dev" / "cv_web" / "cv_software_en.pdf",
        "max_pages": 2,
    },
    {
        "name": "CV Software ATS Texto Plano [ES]",
        "path": "01_Software_Dev/cv_plain_text/viewer.html?lang=es",
        "output": WORKSPACE_ROOT / "01_Software_Dev" / "cv_plain_text" / "cv_plain.pdf",
    },
    {
        "name": "CV Software ATS Texto Plano [EN]",
        "path": "01_Software_Dev/cv_plain_text/viewer_en.html?lang=en",
        "output": WORKSPACE_ROOT / "01_Software_Dev" / "cv_plain_text" / "cv_plain_en.pdf",
    },
]


def find_browser_executable() -> str | None:
    """Detecta Chromium/Brave/Chrome/Edge en Linux, macOS y Windows."""
    env_bin = os.environ.get("CHROME_BIN")
    candidates = [
        env_bin,
        shutil.which("brave"),
        shutil.which("brave-browser"),
        shutil.which("google-chrome"),
        shutil.which("google-chrome-stable"),
        shutil.which("chromium"),
        shutil.which("chromium-browser"),
        shutil.which("microsoft-edge"),
        shutil.which("msedge"),
        shutil.which("chrome"),
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ]
    for c in candidates:
        if c and os.path.exists(c):
            return c
    return None


def get_pdf_pages(pdf_path: Path) -> int | None:
    """Consulta el número de páginas usando `pdfinfo` si está instalado."""
    pdfinfo = shutil.which("pdfinfo")
    if not pdfinfo:
        return None
    try:
        res = subprocess.run([pdfinfo, str(pdf_path)], capture_output=True, text=True, timeout=10)
        if res.returncode == 0:
            m = re.search(r"Pages:\s+(\d+)", res.stdout)
            if m:
                return int(m.group(1))
    except Exception:
        pass
    return None


def compress_pdf_gs(pdf_path: Path) -> tuple[int, int]:
    """Post-comprime con Ghostscript preservando texto buscable y gráficos vectoriales."""
    orig = pdf_path.stat().st_size
    gs = shutil.which("gs")
    if not gs:
        return orig, orig

    tmp_out = pdf_path.with_suffix(".gs_tmp.pdf")
    cmd = [
        gs,
        "-sDEVICE=pdfwrite",
        "-dCompatibilityLevel=1.5",
        "-dPDFSETTINGS=/ebook",
        "-dColorImageResolution=150",
        "-dGrayImageResolution=150",
        "-dMonoImageResolution=300",
        "-dEmbedAllFonts=true",
        "-dSubsetFonts=true",
        "-dNOPAUSE",
        "-dQUIET",
        "-dBATCH",
        f"-sOutputFile={tmp_out}",
        str(pdf_path),
    ]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if res.returncode == 0 and tmp_out.exists() and tmp_out.stat().st_size > 0:
            new_sz = tmp_out.stat().st_size
            if new_sz < orig:
                shutil.move(str(tmp_out), str(pdf_path))
                return orig, new_sz
    except Exception:
        pass
    tmp_out.unlink(missing_ok=True)
    return orig, orig


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


def start_local_server():
    handler = partial(QuietHandler, directory=str(WORKSPACE_ROOT))
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd, httpd.server_port


def render_pdf(browser: str, url: str, out: Path) -> tuple[bool, str]:
    """Renderiza URL a PDF intentando --headless=new primero y luego --headless."""
    for headless_flag in ("--headless=new", "--headless"):
        out.unlink(missing_ok=True)
        cmd = [
            browser,
            headless_flag,
            "--no-sandbox",
            "--disable-gpu",
            "--disable-dev-shm-usage",
            "--no-pdf-header-footer",
            "--run-all-compositor-stages-before-draw",
            "--virtual-time-budget=6000",
            f"--print-to-pdf={out}",
            url,
        ]
        try:
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            if out.exists() and out.stat().st_size > 1000:
                return True, ""
            err = (res.stderr or "").strip()
        except Exception as exc:
            err = str(exc)
    return False, err


def export_all(strict_size: bool = True, skip_bundle: bool = False) -> None:
    print("=" * 68)
    print(" EXPORTADOR DE PDFs OPTIMIZADOS (< 5 MB) // CV EDUARD CRIOLLO YULE")
    print("=" * 68)

    if not skip_bundle:
        build_bundle()

    browser = find_browser_executable()
    if not browser:
        print("[ERROR] No se encontró Brave, Chrome, Chromium ni Edge.")
        sys.exit(1)

    print(f"[OK] Navegador headless : {browser}")
    print(f"[OK] Ghostscript (gs)   : {shutil.which('gs') or 'NO DISPONIBLE'}")

    httpd, port = start_local_server()
    base_url = f"http://127.0.0.1:{port}"
    failures: list[str] = []

    try:
        for target in TARGETS:
            out: Path = target["output"]
            url = f"{base_url}/{target['path']}"
            out.parent.mkdir(parents=True, exist_ok=True)
            print(f"\n[GEN] {target['name']}")

            ok, err = render_pdf(browser, url, out)
            if not ok:
                failures.append(f"Falló exportación de {out.name}: {err}")
                print(f"  [FAIL] {err}")
                continue

            old_sz, new_sz = compress_pdf_gs(out)
            pages = get_pdf_pages(out)
            size_kb = new_sz / 1024
            print(f"  [OK] {out.relative_to(WORKSPACE_ROOT)} -> {size_kb:.1f} KB (antes gs: {old_sz/1024:.1f} KB, págs: {pages or '?'})")

            if "compat_copy" in target:
                shutil.copy2(out, target["compat_copy"])
                print(f"  [COPY] Sincronizado alias: {target['compat_copy'].name}")

            if new_sz >= MAX_PDF_BYTES:
                failures.append(f"PDF >= 5 MB: {out.name} ({new_sz/1024/1024:.2f} MB)")
            elif new_sz > WARN_PDF_BYTES:
                print(f"  [WARN] {out.name} supera 2 MB ({size_kb:.1f} KB)")

            max_p = target.get("max_pages")
            if max_p and pages is not None and pages > max_p:
                failures.append(f"{out.name} tiene {pages} páginas (límite estricto: {max_p})")
                print(f"  [WARN] Excede límite de {max_p} páginas: {pages} páginas")
    finally:
        httpd.shutdown()

    print("\n" + "=" * 68)
    if failures and strict_size:
        print("[FAIL] Gate de exportación PDF:")
        for f in failures:
            print(f"  - {f}")
        print("=" * 68)
        sys.exit(1)
    elif failures:
        print("[WARN] Exportación con advertencias:")
        for f in failures:
            print(f"  - {f}")
    else:
        print("[PASS] Los 6 PDFs oficiales se generaron y cumplen < 5 MB y paginación.")
    print("=" * 68)


def main() -> None:
    parser = argparse.ArgumentParser(description="Exporta las 6 variantes oficiales PDF (< 5 MB).")
    parser.add_argument("--strict-size", action="store_true", help="Falla si algún PDF >= 5 MB o excede páginas.")
    parser.add_argument("--skip-bundle", action="store_true", help="No recompilar bundle.js antes de exportar.")
    args = parser.parse_args()
    export_all(strict_size=args.strict_size, skip_bundle=args.skip_bundle)


if __name__ == "__main__":
    main()
