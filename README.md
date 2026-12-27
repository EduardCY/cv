# Portal Profesional Bilingüe de Software & IA — Eduard Criollo Yule

Ecosistema profesional **Single Source of Truth (SSOT)** bilingüe (**ES / EN**) con sincronización automática híbrida desde GitHub (repositorios públicos y privados), diagramas vectoriales SVG de doble nivel, Portafolio interactivo estilo **Windows 97** y exportación automatizada de **3 variantes PDF optimizadas (< 5 MB, objetivo ~0.5–1.5 MB)**.

---

## Formatos & Portales Disponibles

| Entorno / Formato | Ruta | Descripción |
| :--- | :--- | :--- |
| **Portal Principal (Root)** | [`index.html`](index.html) | Centro de control ejecutivo con selector `ES \| EN`, panel analítico SVG global y descargas directas PDF. |
| **CV Web (Completo & 2P)** | [`01_Software_Dev/cv_web/cv_software.html`](01_Software_Dev/cv_web/cv_software.html) / [`cv_software_en.html`](01_Software_Dev/cv_web/cv_software_en.html) | Hoja de vida bilingüe compartida (`cv_renderer.js` + `cv_style.css`) con switch **Completo / 2 Páginas**. |
| **Portafolio Windows 97** | [`01_Software_Dev/portfolio/option_tron/index.html`](01_Software_Dev/portfolio/option_tron/index.html) | Escritorio OS retro 100% bilingüe (`ES`/`EN` en barra de tareas, menú y toolbar), filtros por dominio y visibilidad, y panel analítico SVG. |
| **Visor ATS Texto Plano** | [`01_Software_Dev/cv_plain_text/viewer.html`](01_Software_Dev/cv_plain_text/viewer.html) / [`viewer_en.html`](01_Software_Dev/cv_plain_text/viewer_en.html) | Formato limpio parser-friendly con todos los proyectos, tecnologías y URLs reales. |

### Exportaciones PDF Oficiales (< 5 MB c/u)

| Variante | Español | Inglés |
| :--- | :--- | :--- |
| **CV Completo** (todos los proyectos + SVGs) | [`cv_software_completo.pdf`](01_Software_Dev/cv_web/cv_software_completo.pdf) | [`cv_software_completo_en.pdf`](01_Software_Dev/cv_web/cv_software_completo_en.pdf) |
| **CV Ejecutivo 2P** (estricto 2 páginas) | [`cv_software_compacto_2p.pdf`](01_Software_Dev/cv_web/cv_software_compacto_2p.pdf) (alias `cv_software.pdf`) | [`cv_software_compacto_2p_en.pdf`](01_Software_Dev/cv_web/cv_software_compacto_2p_en.pdf) (alias `cv_software_en.pdf`) |
| **CV ATS Plano** | [`cv_plain.pdf`](01_Software_Dev/cv_plain_text/cv_plain.pdf) | [`cv_plain_en.pdf`](01_Software_Dev/cv_plain_text/cv_plain_en.pdf) |

---

## Pipeline de Automatización (Comando Único)

```bash
# Ejecuta las 7 etapas: optimizar imágenes/certs, sync GitHub, SVGs, traducción ES->EN, bundle, 6 PDFs (< 5 MB) y auditoría PII
python3 tools/sync_all.py --strict-size
```

### Flags útiles

- `python3 tools/sync_all.py --skip-github` → Usa caché local de proyectos sin consultar la API de GitHub.
- `python3 tools/sync_all.py --skip-translate` → Reutiliza únicamente `data/i18n_cache.json` y glosario local.
- `python3 tools/sync_all.py --skip-pdf` → Actualiza datos, SVGs y bundle sin regenerar PDFs.

### Cómo personalizar proyectos

Edita únicamente [`data/projects_meta.json`](data/projects_meta.json):
- `ignore_repos`: repositorios de GitHub a excluir del portafolio.
- `featured_repos`: orden y selección para el **CV Ejecutivo 2P**.
- `repo_overrides`: títulos ejecutivos, resúmenes, `architecture_nodes`, `demo_url`, `custom_svg` o `en_overrides`.
- `manual_projects`: proyectos locales aún no subidos a GitHub (ej. `VeraMarket`).

---

## Automatización en GitHub Actions (CI/CD)

El workflow [`.github/workflows/sync-portfolio.yml`](.github/workflows/sync-portfolio.yml) se ejecuta semanalmente, por disparo manual (`workflow_dispatch`) o al editar `data/projects_meta.json` / `data/profile_software.json` / `data/certifications.json`.

- **Para incluir repositorios privados en CI:** crea un Fine-Grained Personal Access Token con permiso de solo lectura (`Metadata` y `Contents`) y guárdalo como secreto **`PORTFOLIO_SYNC_TOKEN`** en `Settings → Secrets and variables → Actions`. Si no existe, CI hace fallback seguro a repositorios públicos preservando los privados previamente cacheados.
- **Traducción mejorada (opcional):** configura el secreto **`GEMINI_API_KEY`** para traducir textos nuevos con Gemini; si no existe, usa `deep-translator` / Google Translate con glosario técnico protegido y caché SHA-256 (`data/i18n_cache.json`).

---

## Privacidad & Cumplimiento (Habéas Data)

- `tools/verify_privacy_compliance.py` audita automáticamente todos los archivos públicos (texto y PDFs, con `PyMuPDF` o fallback `pdftotext`) verificando **0 fugas PII** y **0 PDFs ≥ 5 MB**.
- Fotos DSLR crudas (`data/img/Yo-CV/`, `FotoPerfil_*.JPG`, `banner.jpg`) y originales sin redactar (`pdf_archive_private/`) están excluidos de Git; la web y PDFs usan únicamente derivadas optimizadas en `data/img/optimized/`.

---

Copyright &copy; 2026 Eduard Criollo Yule. Cali, Colombia.
