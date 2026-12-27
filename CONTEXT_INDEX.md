# CONTEXT_INDEX — Repositorio `Cv/` (Portal Profesional Bilingüe)

## Resumen
Portal profesional bilingüe (**ES / EN**) de Eduard Criollo Yule desplegado en GitHub Pages (`https://eduardcy.github.io/cv/`), basado en arquitectura **SSOT** con sincronización híbrida GitHub API (públicos + privados), gráficos vectoriales SVG de doble nivel, traducción incremental ES → EN con caché SHA-256, y exportación automatizada de 6 PDFs optimizados (`< 5 MB`).

## Archivos Clave

| Capa | Archivo | Rol |
| :--- | :--- | :--- |
| Config / Overrides | `data/projects_meta.json` | Exclusiones (`ignore_repos`), destacados (`featured_repos`), overrides y proyectos manuales (`VeraMarket`, creativos). |
| SSOT Datos | `data/profile_software.json`, `data/certifications.json`, `data/projects.json` | Fuente maestra en español + versiones `*_en.json` autogeneradas. |
| Analítica & Caché | `data/analytics.json`, `data/i18n_cache.json` | Panel SVG global (ES/EN, light/dark) y caché incremental SHA-256 de traducciones. |
| Bundle & i18n Frontend | `data/bundle.js`, `data/i18n_core.js` | `window.CV_DATA` offline-safe + clave `localStorage` única `eduard_cv_lang` y propagación `?lang=`. |
| Activos Ligeros | `data/img/optimized/` | `profile_512.jpg/webp`, `banner_1600.jpg/webp`, `og_preview.jpg`. (CRUDO DSLR ignorado en Git). |
| Pipeline CLI | `tools/sync_all.py` | Orquestador de las 7 etapas (`optimize_assets`, `sync_projects`, `generate_graphics`, `translate_i18n`, `build_bundle`, `export_pdf`, `verify_privacy_compliance`). |
| CI/CD | `.github/workflows/sync-portfolio.yml` | Cron semanal + dispatch + push a `data/*.json` (usa secreto opcional `PORTFOLIO_SYNC_TOKEN`). |
| Vistas Web | `index.html`, `01_Software_Dev/cv_web/{cv_software.html,cv_software_en.html,cv_renderer.js,cv_style.css}`, `01_Software_Dev/portfolio/option_tron/`, `01_Software_Dev/cv_plain_text/{viewer.html,viewer_en.html,ats_renderer.js}` | 4 vistas totalmente bilingües y sincronizadas. |

## Comando de Verificación Rápida
```bash
python3 tools/sync_all.py --strict-size
```

## Límites / Reglas
- No modificar `export_creative_arts/` ni `pdf_archive_private/`.
- No volver a trackear imágenes raw DSLR ni PDFs ≥ 5 MB.
- No editar manualmente `data/bundle.js` ni `data/*_en.json` (usar `data/projects_meta.json` o `data/i18n_overrides_en.json`).
