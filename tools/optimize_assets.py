#!/usr/bin/env python3
"""
tools/optimize_assets.py
========================
Optimiza imágenes web/print y comprime PDFs pesados dentro de pdf_archive/
para garantizar que todos los artefactos públicos del portal y CVs pesen
significativamente menos de 5 MB (objetivo imágenes < 150 KB, certificados < 2 MB).

Uso:
    python3 tools/optimize_assets.py
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path
from PIL import Image, ImageOps

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent
IMG_DIR = WORKSPACE_ROOT / "data" / "img"
OPT_DIR = IMG_DIR / "optimized"
PDF_ARCHIVE = WORKSPACE_ROOT / "pdf_archive"
PDF_PRIVATE_BACKUP = WORKSPACE_ROOT / "pdf_archive_private" / "backup_before_compress"

MAX_IMAGE_BYTES = 300 * 1024  # 300 KB por derivada web/print
MAX_PDF_BYTES = 5 * 1024 * 1024  # 5 MB tope estricto público
PDF_COMPRESS_THRESHOLD = 4 * 1024 * 1024  # Comprimir certificados > 4 MB


def crop_square_top(img: Image.Image, size: int) -> Image.Image:
    """Recorta en cuadrado centrado horizontalmente con sesgo superior para retratos."""
    img = ImageOps.exif_transpose(img).convert("RGB")
    w, h = img.size
    side = min(w, h)
    left = (w - side) // 2
    # Sesgo hacia la parte superior para preservar rostro y cabeza
    top = int((h - side) * 0.12)
    cropped = img.crop((left, top, left + side, top + side))
    return cropped.resize((size, size), Image.Resampling.LANCZOS)


def crop_cover(img: Image.Image, target_w: int, target_h: int, y_bias: float = 0.5) -> Image.Image:
    """Redimensiona estilo object-fit: cover manteniendo proporción sin deformación."""
    img = ImageOps.exif_transpose(img).convert("RGB")
    w, h = img.size
    target_ratio = target_w / target_h
    src_ratio = w / h

    if src_ratio > target_ratio:
        new_w = int(h * target_ratio)
        left = (w - new_w) // 2
        box = (left, 0, left + new_w, h)
    else:
        new_h = int(w / target_ratio)
        top = int((h - new_h) * y_bias)
        box = (0, top, w, top + new_h)

    return img.crop(box).resize((target_w, target_h), Image.Resampling.LANCZOS)


def save_image_pair(img: Image.Image, stem: str, jpg_q: int = 85, webp_q: int = 82) -> list[tuple[Path, int]]:
    """Guarda derivadas JPEG progresivo y WebP optimizadas."""
    OPT_DIR.mkdir(parents=True, exist_ok=True)
    jpg_path = OPT_DIR / f"{stem}.jpg"
    webp_path = OPT_DIR / f"{stem}.webp"

    img.save(jpg_path, format="JPEG", quality=jpg_q, optimize=True, progressive=True, subsampling=2)
    img.save(webp_path, format="WEBP", quality=webp_q, method=6)
    return [(jpg_path, jpg_path.stat().st_size), (webp_path, webp_path.stat().st_size)]


def optimize_images() -> list[str]:
    """Genera las derivadas ligeras en data/img/optimized/ si existen las fuentes locales."""
    errors: list[str] = []
    OPT_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Foto de perfil (FotoPerfil_01.JPG -> fallback data/assets/foto.png)
    # Fuente cruda solo existe en local (ignorada en Git). En CI NO se debe caer a
    # data/assets/foto.png: sobrescribiría la foto oficial ya optimizada con una antigua.
    profile_src = IMG_DIR / "FotoPerfil_01.JPG"

    if profile_src.exists():
        src_size_kb = profile_src.stat().st_size / 1024
        with Image.open(profile_src) as im:
            prof_sq = crop_square_top(im, 512)
            for out_p, sz in save_image_pair(prof_sq, "profile_512", jpg_q=85, webp_q=82):
                print(f"  [IMG] {out_p.relative_to(WORKSPACE_ROOT)} : {sz/1024:6.1f} KB (desde {src_size_kb:,.0f} KB)")
                if sz > MAX_IMAGE_BYTES:
                    errors.append(f"Imagen supera 300 KB: {out_p.name} ({sz/1024:.1f} KB)")

            og_img = crop_cover(im, 1200, 630, y_bias=0.22)
            og_path = OPT_DIR / "og_preview.jpg"
            og_img.save(og_path, format="JPEG", quality=82, optimize=True, progressive=True)
            og_sz = og_path.stat().st_size
            print(f"  [IMG] {og_path.relative_to(WORKSPACE_ROOT)} : {og_sz/1024:6.1f} KB (OpenGraph 1200x630)")
            if og_sz > MAX_IMAGE_BYTES:
                errors.append(f"OG preview supera 300 KB: {og_sz/1024:.1f} KB")
    else:
        print("  [SKIP] No se encontró fuente local de foto de perfil; se mantienen derivadas existentes.")

    # 2. Banner panorámico (banner.jpg)
    banner_src = IMG_DIR / "banner.jpg"
    if banner_src.exists():
        src_size_kb = banner_src.stat().st_size / 1024
        with Image.open(banner_src) as im:
            banner_opt = crop_cover(im, 1600, 397, y_bias=0.35)
            for out_p, sz in save_image_pair(banner_opt, "banner_1600", jpg_q=82, webp_q=80):
                print(f"  [IMG] {out_p.relative_to(WORKSPACE_ROOT)} : {sz/1024:6.1f} KB (desde {src_size_kb:,.0f} KB)")
                if sz > MAX_IMAGE_BYTES:
                    errors.append(f"Imagen supera 300 KB: {out_p.name} ({sz/1024:.1f} KB)")
    else:
        print("  [SKIP] No se encontró banner.jpg crudo local; se mantienen derivadas existentes.")

    # Verificar que los archivos mínimos existan (útil en CI donde raw está en .gitignore)
    for req in ("profile_512.jpg", "banner_1600.jpg", "og_preview.jpg"):
        if not (OPT_DIR / req).exists():
            errors.append(f"Falta imagen optimizada requerida: data/img/optimized/{req}")

    return errors


def compress_pdf_with_gs(pdf_path: Path, gs_bin: str) -> tuple[int, int]:
    """Comprime un PDF con Ghostscript preservando texto vectorial y calidad ebook (150 DPI)."""
    orig_size = pdf_path.stat().st_size
    tmp_path = pdf_path.with_suffix(".tmp_opt.pdf")

    # Respaldo privado previo si no existe
    backup_target = PDF_PRIVATE_BACKUP / pdf_path.relative_to(PDF_ARCHIVE)
    if not backup_target.exists():
        backup_target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(pdf_path, backup_target)

    cmd = [
        gs_bin,
        "-sDEVICE=pdfwrite",
        "-dCompatibilityLevel=1.5",
        "-dPDFSETTINGS=/ebook",
        "-dColorImageResolution=150",
        "-dGrayImageResolution=150",
        "-dMonoImageResolution=300",
        "-dNOPAUSE",
        "-dQUIET",
        "-dBATCH",
        f"-sOutputFile={tmp_path}",
        str(pdf_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode == 0 and tmp_path.exists() and tmp_path.stat().st_size > 0:
        new_size = tmp_path.stat().st_size
        if new_size < orig_size:
            shutil.move(str(tmp_path), str(pdf_path))
            return orig_size, new_size
        tmp_path.unlink(missing_ok=True)
    else:
        tmp_path.unlink(missing_ok=True)
        print(f"  [WARN] Ghostscript falló en {pdf_path.name}: {res.stderr.strip()}")
    return orig_size, orig_size


def optimize_archive_pdfs() -> list[str]:
    """Audita pdf_archive/ y comprime cualquier PDF > 4 MB."""
    errors: list[str] = []
    if not PDF_ARCHIVE.exists():
        return errors

    gs_bin = shutil.which("gs")
    pdfs = sorted(PDF_ARCHIVE.rglob("*.pdf"))
    for pdf in pdfs:
        sz = pdf.stat().st_size
        if sz > PDF_COMPRESS_THRESHOLD:
            if gs_bin:
                old_sz, new_sz = compress_pdf_with_gs(pdf, gs_bin)
                print(
                    f"  [PDF] {pdf.relative_to(WORKSPACE_ROOT)} : "
                    f"{old_sz/1024/1024:.2f} MB -> {new_sz/1024/1024:.2f} MB"
                )
                sz = new_sz
            else:
                print(f"  [WARN] gs no disponible para comprimir {pdf.name} ({sz/1024/1024:.2f} MB)")

        if sz >= MAX_PDF_BYTES:
            errors.append(f"Certificado PDF público >= 5 MB: {pdf.relative_to(WORKSPACE_ROOT)} ({sz/1024/1024:.2f} MB)")
    return errors


def main() -> None:
    print("=" * 68)
    print(" OPTIMIZADOR DE ACTIVOS WEB/PRINT & CERTIFICADOS // CV EDUARD YULE")
    print("=" * 68)

    img_errors = optimize_images()
    pdf_errors = optimize_archive_pdfs()
    all_errors = img_errors + pdf_errors

    if all_errors:
        print("\n[ERROR] Se encontraron problemas de optimización:")
        for err in all_errors:
            print(f"  - {err}")
        sys.exit(1)

    print("\n[OK] Todos los activos web/print y certificados cumplen el presupuesto.")
    print("=" * 68)


if __name__ == "__main__":
    main()
