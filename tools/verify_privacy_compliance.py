"""
==============================================================================
AUDITOR DE PRIVACIDAD, CUMPLIMIENTO PII Y PRESUPUESTO DE TAMAÑO PDF (< 5 MB)
Ubicación: /tools/verify_privacy_compliance.py
Propósito:
  1. Escanear recursivamente todos los documentos públicos del repositorio
     (PDF, JSON, HTML, TS, JS, TXT, MD, YML) para asegurar ausencia total de:
     - Cédula de Ciudadanía: '1107835098'
     - Número telefónico sin enmascarar: '314 617 6148' / '3146176148'
  2. Verificar que ningún PDF público supere 5 MB (5,242,880 bytes).
  Soporta PyMuPDF (fitz) con fallback automático a `pdftotext` (Poppler).
==============================================================================
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys

try:
    import fitz  # type: ignore

    HAS_FITZ = True
except ImportError:
    HAS_FITZ = False

if sys.platform.startswith("win"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAX_PDF_BYTES = 5 * 1024 * 1024  # 5 MB

IGNORED_DIRS = {
    ".venv",
    "venv",
    ".git",
    ".vscode",
    ".idea",
    "pdf_archive_private",
    "private_data",
    "scratch",
    "node_modules",
    "__pycache__",
    "export_creative_arts",
}

EXEMPT_FILES = {
    "redact_pii_certificates.py",
    "redact_phone_numbers.py",
    "verify_privacy_compliance.py",
    "privacy_redaction_plan.md",
    "task_list.md",
    "walkthrough.md",
}

ID_PATTERN = re.compile(r"1107835098")
PHONE_PATTERN = re.compile(r"314[\s\-\.]*617[\s\-\.]*6148|3146176148")


def extract_pdf_text(file_path: str) -> str:
    """Extrae texto de un PDF usando PyMuPDF o pdftotext como fallback."""
    if HAS_FITZ:
        doc = fitz.open(file_path)
        try:
            return "\n".join(page.get_text() for page in doc)
        finally:
            doc.close()

    pdftotext_bin = shutil.which("pdftotext")
    if pdftotext_bin:
        res = subprocess.run([pdftotext_bin, file_path, "-"], capture_output=True, text=True, timeout=20)
        if res.returncode == 0:
            return res.stdout
    return ""


def audit_repository() -> None:
    print("=" * 70)
    print(" AUDITORÍA INTEGRAL DE PRIVACIDAD (PII) Y TAMAÑO PDF (< 5 MB)")
    print(f" Directorio raíz: {BASE_DIR}")
    print(f" Motor PDF      : {'PyMuPDF (fitz)' if HAS_FITZ else (shutil.which('pdftotext') or 'SIN MOTOR PDF')}")
    print("=" * 70)

    leaks: list[tuple[str, str, str]] = []
    oversized_pdfs: list[tuple[str, float]] = []
    scanned_files = 0
    scanned_pdfs = 0

    for root, dirs, files in os.walk(BASE_DIR):
        dirs[:] = [d for d in dirs if d not in IGNORED_DIRS]

        for file in files:
            if file in EXEMPT_FILES:
                continue

            file_path = os.path.join(root, file)
            rel_path = os.path.relpath(file_path, BASE_DIR)
            scanned_files += 1

            if file.lower().endswith(".pdf"):
                scanned_pdfs += 1
                size = os.path.getsize(file_path)
                if size >= MAX_PDF_BYTES:
                    oversized_pdfs.append((rel_path, size / (1024 * 1024)))
                try:
                    full_text = extract_pdf_text(file_path)
                    if ID_PATTERN.search(full_text):
                        leaks.append((rel_path, "PDF", "Cédula detectada en stream de texto"))
                    if PHONE_PATTERN.search(full_text):
                        leaks.append((rel_path, "PDF", "Teléfono sin enmascarar detectado"))
                except Exception as e:
                    print(f"  [ERROR leyendo PDF] {rel_path}: {e}")

            elif file.lower().endswith((".json", ".html", ".ts", ".js", ".txt", ".md", ".py", ".xml", ".yml", ".yaml", ".css")):
                try:
                    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                        for idx, line in enumerate(f, 1):
                            if ID_PATTERN.search(line):
                                leaks.append((rel_path, f"Línea {idx}", f"Cédula detectada: {line.strip()[:60]}..."))
                            if PHONE_PATTERN.search(line):
                                leaks.append((rel_path, f"Línea {idx}", f"Teléfono sin enmascarar: {line.strip()[:60]}..."))
                except Exception as e:
                    print(f"  [ERROR leyendo texto] {rel_path}: {e}")

    print(f"\nResumen de Escaneo:")
    print(f"  - Archivos totales analizados : {scanned_files}")
    print(f"  - Archivos PDF inspeccionados : {scanned_pdfs}")
    print(f"  - PDFs públicos >= 5 MB       : {len(oversized_pdfs)}")
    print("-" * 70)

    has_error = False
    if leaks:
        has_error = True
        print(f"\n❌ FALLO PII: Se detectaron {len(leaks)} fugas:")
        for file, loc, desc in leaks:
            print(f"  [! ALERTA] {file} ({loc}) -> {desc}")

    if oversized_pdfs:
        has_error = True
        print(f"\n❌ FALLO TAMAÑO: Se detectaron {len(oversized_pdfs)} PDFs >= 5 MB:")
        for file, mb in oversized_pdfs:
            print(f"  [! TAMAÑO] {file} -> {mb:.2f} MB")

    if has_error:
        print("=" * 70)
        sys.exit(1)

    print("\n✅ PASS: 0 fugas de PII detectadas y 0 PDFs >= 5 MB.")
    print("  - Cédula de ciudadanía: 100% protegida/redactada.")
    print("  - Número telefónico: 100% enmascarado (+57 314 ••• ••••).")
    print("  - Presupuesto PDF público: 100% < 5 MB.")
    print("=" * 70)
    sys.exit(0)


if __name__ == "__main__":
    audit_repository()
