#!/usr/bin/env python3
"""
tools/sync_projects.py
======================
Sincronización híbrida de proyectos (públicos y privados) desde la API de GitHub
combinada con metadata curada, exclusiones y proyectos locales en data/projects_meta.json.

Fuentes de autenticación (orden de prioridad):
  1. Variable de entorno PORTFOLIO_SYNC_TOKEN (Fine-Grained PAT en GitHub Actions).
  2. Variable de entorno GITHUB_TOKEN (fallback automático en CI; si no lee privados,
     preserva los repos privados previamente cacheados en data/projects.json).
  3. Sesión local autenticada de `gh` CLI (`gh api user/repos --paginate`).

Uso:
    python3 tools/sync_projects.py
    python3 tools/sync_projects.py --offline   # solo re-fusiona overrides sobre caché actual
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = WORKSPACE_ROOT / "data"
META_PATH = DATA_DIR / "projects_meta.json"
PROJECTS_PATH = DATA_DIR / "projects.json"
PROFILE_PATH = DATA_DIR / "profile_software.json"
CONTACT_EMAIL = "eduardcriolloyule2004@gmail.com"

TOPIC_DISCIPLINE_MAP = {
    "disciplina-01-android-salud": ("Android, Salud & Mobile", ["mobile", "fullstack"]),
    "disciplina-02-saas-pro": ("SaaS, Full Stack & Backend", ["fullstack", "backend"]),
    "disciplina-03-ia-bots": ("Inteligencia Artificial, ML & Bots", ["ai", "backend"]),
    "disciplina-04-creativo": ("Herramientas Creativas & Visualización", ["creative", "fullstack"]),
    "disciplina-07-lora-dtn": ("IoT, Redes LoRa/DTN & Edge AI", ["ai", "systems"]),
    "disciplina-08-academia": ("Ingeniería Académica (UAO)", ["systems"]),
}

STACK_DISPLAY_MAP = {
    "fastapi": "FastAPI",
    "postgresql": "PostgreSQL",
    "postgis": "PostGIS",
    "redis": "Redis",
    "python": "Python",
    "kotlin": "Kotlin",
    "jetpack-compose": "Jetpack Compose",
    "health-connect": "Health Connect",
    "firebase": "Firebase",
    "react": "React",
    "nextjs": "Next.js",
    "tailwind": "Tailwind CSS",
    "threejs": "Three.js",
    "nodejs": "Node.js",
    "typescript": "TypeScript",
    "javascript": "JavaScript",
    "java": "Java",
    "spring-boot": "Spring Boot",
    "docker": "Docker",
    "kubernetes": "Kubernetes (k8s)",
    "terraform": "Terraform (IaC)",
    "devops": "DevOps",
    "cicd": "CI/CD",
    "git": "Git / GitHub",
    "linux": "Linux",
    "c": "C",
    "vagrant": "Vagrant",
    "seguridad": "Ciberseguridad",
    "ollama": "Ollama (Local LLM/SLM)",
    "n8n": "n8n",
    "lora": "LoRa Mesh",
    "dtn": "DTN Queue",
    "databricks": "Databricks",
    "rips": "RIPS (Salud)",
    "web": "Web Full Stack",
    "html": "HTML5 / CSS3",
}


def load_json(path: Path, default: Any = None) -> Any:
    if not path.exists():
        return {} if default is None else default
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


def humanize_repo_name(name: str) -> str:
    cleaned = re.sub(r"[_-]+", " ", name).strip()
    return " ".join(w.upper() if w.lower() in {"uao", "eda2", "ci", "cd", "ia", "ai", "pc", "si", "rips", "dtn"} else w.capitalize() for w in cleaned.split())


def format_stack_topic(topic: str) -> str:
    raw = topic.removeprefix("stack-").strip().lower()
    if raw in STACK_DISPLAY_MAP:
        return STACK_DISPLAY_MAP[raw]
    return raw.replace("-", " ").title()


def infer_domain_tags(topics: list[str], primary_lang: str | None, name: str) -> tuple[str, list[str]]:
    """Mapea topics de GitHub hacia subcategoría en ES y domain_tags independientes del idioma."""
    tags: set[str] = set()
    sub_cat = "Ingeniería de Software"

    for t in topics:
        if t in TOPIC_DISCIPLINE_MAP:
            sub_cat, mapped_tags = TOPIC_DISCIPLINE_MAP[t]
            tags.update(mapped_tags)

    low_name = name.lower()
    low_topics = " ".join(topics).lower()

    if any(k in low_topics or k in low_name for k in ("devops", "kubernetes", "terraform", "cicd", "docker", "canary")):
        tags.add("devops")
        if sub_cat == "Ingeniería Académica (UAO)":
            sub_cat = "Infraestructura Cloud, DevOps & IaC"
    if any(k in low_topics or k in low_name for k in ("seguridad", "vagrant", "linux", "kernel", "lora", "dtn", "si_proyecto")):
        tags.add("systems")
        if sub_cat == "Ingeniería Académica (UAO)":
            sub_cat = "Sistemas Operativos, Redes & Ciberseguridad"
    if any(k in low_topics or k in low_name for k in ("ia", "ai", "ollama", "databricks", "ml", "jarvis")):
        tags.add("ai")
        if sub_cat == "Ingeniería Académica (UAO)":
            sub_cat = "Inteligencia Artificial & Ciencia de Datos"
    if any(k in low_topics or k in low_name for k in ("eda2", "grafos", "biblioteca", "arboles")):
        tags.add("systems")
        if sub_cat == "Ingeniería Académica (UAO)":
            sub_cat = "Estructuras de Datos & Algoritmos"
    if any(k in low_topics or k in low_name for k in ("react", "next", "web", "html", "tailwind", "saas", "cv")):
        tags.add("fullstack")
    if any(k in low_topics or k in low_name for k in ("fastapi", "spring", "postgresql", "redis", "rips", "nodejs")):
        tags.add("backend")
    if any(k in low_topics or k in low_name for k in ("kotlin", "android", "jetpack", "health-connect")):
        tags.add("mobile")
    if primary_lang in {"Python", "Jupyter Notebook"}:
        tags.add("backend")
    elif primary_lang in {"Kotlin"}:
        tags.add("mobile")
    elif primary_lang in {"TypeScript", "JavaScript", "HTML"}:
        tags.add("fullstack")

    if not tags:
        tags.add("fullstack")

    return sub_cat, sorted(tags)


def fetch_repos_via_requests(token: str, user: str) -> tuple[list[dict[str, Any]], bool]:
    """Obtiene repos usando GitHub REST API. Retorna (repos, includes_private)."""
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    repos: list[dict[str, Any]] = []
    page = 1
    includes_private = False

    # 1. Intentar endpoint autenticado (públicos + privados)
    try:
        while True:
            resp = requests.get(
                "https://api.github.com/user/repos",
                headers=headers,
                params={"affiliation": "owner", "per_page": 100, "page": page, "sort": "pushed"},
                timeout=20,
            )
            if resp.status_code in (401, 403):
                raise PermissionError(f"HTTP {resp.status_code}: sin permiso para /user/repos")
            resp.raise_for_status()
            batch = resp.json()
            if not batch:
                break
            repos.extend(batch)
            if len(batch) < 100:
                break
            page += 1
        includes_private = any(r.get("private") for r in repos)
        return repos, includes_private
    except Exception as exc:
        print(f"  [WARN] /user/repos no disponible ({exc}). Usando fallback público para {user}.")

    # 2. Fallback: solo repos públicos
    repos = []
    page = 1
    while True:
        resp = requests.get(
            f"https://api.github.com/users/{user}/repos",
            headers=headers,
            params={"per_page": 100, "page": page, "sort": "pushed"},
            timeout=20,
        )
        resp.raise_for_status()
        batch = resp.json()
        if not batch:
            break
        repos.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    return repos, False


def fetch_repos_via_gh() -> tuple[list[dict[str, Any]], bool]:
    """Obtiene repos usando sesión local de GitHub CLI (`gh`)."""
    gh_bin = shutil.which("gh")
    if not gh_bin:
        raise RuntimeError("No hay token de GitHub ni `gh` CLI instalado.")
    cmd = [gh_bin, "api", "user/repos?affiliation=owner&per_page=100&sort=pushed", "--paginate"]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=45)
    if res.returncode != 0:
        raise RuntimeError(f"gh api falló: {res.stderr.strip()}")
    # gh --paginate puede concatenar arrays JSON si hay > 100 repos
    raw = res.stdout.strip()
    if not raw:
        return [], True
    decoder = json.JSONDecoder()
    idx = 0
    repos: list[dict[str, Any]] = []
    while idx < len(raw):
        while idx < len(raw) and raw[idx].isspace():
            idx += 1
        if idx >= len(raw):
            break
        obj, end = decoder.raw_decode(raw, idx)
        if isinstance(obj, list):
            repos.extend(obj)
        idx = end
    return repos, True


def fetch_languages(repo_full_name: str, token: str | None) -> dict[str, int]:
    """Obtiene distribución de bytes por lenguaje del repo (con fallback silencioso)."""
    try:
        if token:
            resp = requests.get(
                f"https://api.github.com/repos/{repo_full_name}/languages",
                headers={
                    "Accept": "application/vnd.github+json",
                    "Authorization": f"Bearer {token}",
                    "X-GitHub-Api-Version": "2022-11-28",
                },
                timeout=10,
            )
            if resp.status_code == 200:
                return resp.json()
        else:
            gh_bin = shutil.which("gh")
            if gh_bin:
                res = subprocess.run(
                    [gh_bin, "api", f"repos/{repo_full_name}/languages"],
                    capture_output=True,
                    text=True,
                    timeout=10,
                )
                if res.returncode == 0 and res.stdout.strip():
                    return json.loads(res.stdout)
    except Exception:
        pass
    return {}


def normalize_languages(lang_bytes: dict[str, int], primary_lang: str | None) -> list[dict[str, Any]]:
    """Convierte bytes de lenguaje a porcentajes legibles (top 4)."""
    if lang_bytes:
        total = sum(lang_bytes.values()) or 1
        ordered = sorted(lang_bytes.items(), key=lambda kv: kv[1], reverse=True)[:4]
        return [
            {"name": k, "pct": round((v / total) * 100, 1)}
            for k, v in ordered
            if (v / total) * 100 >= 1.5
        ]
    if primary_lang:
        return [{"name": primary_lang, "pct": 100.0}]
    return []


def sanitize_http_url(url: str | None) -> str | None:
    """Acepta únicamente URLs HTTP(S) válidas para prevenir esquemas inseguros."""
    if not url:
        return None
    cleaned = str(url).strip()
    if re.match(r"^https?://[^\s]+$", cleaned, flags=re.IGNORECASE):
        return cleaned
    return None


def make_date_label(pushed_at: str | None, override_date: str | None) -> str:
    if override_date:
        return override_date
    if pushed_at and len(pushed_at) >= 4:
        return pushed_at[:4]
    return str(datetime.now(timezone.utc).year)


def update_profile_image_paths() -> None:
    """Asegura que profile_software.json apunte a las derivadas optimizadas."""
    if not PROFILE_PATH.exists():
        return
    prof = load_json(PROFILE_PATH)
    personal = prof.setdefault("personal", {})
    changed = False
    if personal.get("photo") != "../../data/img/optimized/profile_512.jpg":
        personal["photo"] = "../../data/img/optimized/profile_512.jpg"
        changed = True
    if personal.get("banner") != "../../data/img/optimized/banner_1600.jpg":
        personal["banner"] = "../../data/img/optimized/banner_1600.jpg"
        changed = True
    if changed:
        save_json(PROFILE_PATH, prof)
        print("  [PROFILE] Rutas de imagen actualizadas a data/img/optimized/")


def build_project_from_repo(
    repo: dict[str, Any],
    meta: dict[str, Any],
    token: str | None,
    existing_by_repo: dict[str, dict[str, Any]],
    fetch_langs: bool = True,
) -> dict[str, Any]:
    """Construye un objeto de proyecto normalizado combinando GitHub + overrides."""
    name = repo["name"]
    full_name = repo.get("full_name") or f"{meta.get('github_user', 'EduardCY')}/{name}"
    overrides = (meta.get("repo_overrides") or {}).get(name, {})
    prev = existing_by_repo.get(name, {})
    topics = sorted(set(repo.get("topics") or []))
    is_private = bool(repo.get("private", False))
    primary_lang = repo.get("language")
    pushed_at = repo.get("pushed_at") or prev.get("pushed_at") or ""

    status = "archived" if ("estado-archivado" in topics or repo.get("archived")) else "active"
    if "estado-activo" in topics and not repo.get("archived"):
        status = "active"
    status = overrides.get("status", status)

    origin = "personal"
    for t in topics:
        if t.startswith("origen-"):
            origin = t.removeprefix("origen-")
            break
    origin = overrides.get("origin", origin)

    auto_subcat, auto_domain_tags = infer_domain_tags(topics, primary_lang, name)
    sub_category = overrides.get("sub_category", auto_subcat)
    domain_tags = sorted(set(overrides.get("domain_tags", auto_domain_tags)))

    # Stack técnico combinado: override > topics + primary language
    stack_from_topics = [format_stack_topic(t) for t in topics if t.startswith("stack-")]
    if primary_lang and all(primary_lang.lower() not in s.lower() for s in stack_from_topics):
        stack_from_topics.insert(0, primary_lang)
    tech_stack = overrides.get("tech_stack") or stack_from_topics or [primary_lang or "Software"]

    # Lenguajes con caché (no re-consultar en CI si no cambió pushed_at)
    languages = prev.get("languages") or []
    if fetch_langs and (not languages or prev.get("pushed_at") != pushed_at):
        lang_bytes = fetch_languages(full_name, token)
        languages = normalize_languages(lang_bytes, primary_lang)
    elif not languages:
        languages = normalize_languages({}, primary_lang)

    gh_url = sanitize_http_url(repo.get("html_url")) or f"https://github.com/{meta.get('github_user', 'EduardCY')}/{name}"
    demo_url = sanitize_http_url(overrides.get("demo_url") or (repo.get("homepage") or "").strip() or None)
    subject = f"Solicitud%20de%20Demostraci%C3%B3n%20T%C3%A9cnica%20-%20{name}"
    links: dict[str, str] = {"github": gh_url}
    if demo_url:
        links["demo"] = demo_url
    if is_private:
        links["contact"] = f"mailto:{CONTACT_EMAIL}?subject={subject}"
    else:
        links["docs"] = f"{gh_url}#readme"

    featured_list = meta.get("featured_repos") or []
    is_featured = name in featured_list or bool(overrides.get("featured", False))

    desc_gh = (repo.get("description") or "").strip()
    title = overrides.get("title") or humanize_repo_name(name)
    tagline = overrides.get("tagline") or desc_gh or f"{sub_category} — {', '.join(tech_stack[:3])}"
    summary_exec = overrides.get("summary_executive") or desc_gh or tagline
    description = overrides.get("description") or summary_exec
    highlights = overrides.get("highlights") or [
        f"Repositorio {'privado' if is_private else 'público'} en {tech_stack[0]} con estado { 'activo' if status == 'active' else 'archivado' }.",
        f"Enfoque técnico en {sub_category}.",
    ]

    slug_id = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    proj_obj: dict[str, Any] = {
        "id": overrides.get("id") or f"gh-{slug_id}",
        "repo_name": name,
        "category": overrides.get("category", "software"),
        "sub_category": sub_category,
        "domain_tags": domain_tags,
        "origin": origin,
        "status": status,
        "title": title,
        "tagline": tagline,
        "summary_executive": summary_exec,
        "description": description,
        "highlights": highlights,
        "architecture_details": overrides.get("architecture_details") or f"Stack principal: {', '.join(tech_stack[:5])}.",
        "architecture_nodes": overrides.get("architecture_nodes"),
        "tech_stack": tech_stack,
        "languages": languages,
        "primary_language": primary_lang or (languages[0]["name"] if languages else "N/A"),
        "metrics": overrides.get("metrics") or (
            f"{'Privado' if is_private else 'Público'} • {'Activo' if status == 'active' else 'Archivado'} • {tech_stack[0]}"
        ),
        "is_private": is_private,
        "visibility": "private" if is_private else "public",
        "access_note": (
            overrides.get("access_note")
            or "Repositorio privado y confidencial. Demostración técnica y acceso bajo solicitud profesional."
            if is_private
            else None
        ),
        "links": links,
        "topics": topics,
        "pushed_at": pushed_at,
        "date": make_date_label(pushed_at, overrides.get("date")),
        "featured": is_featured,
        "source": "github",
    }

    if overrides.get("custom_svg"):
        proj_obj["custom_svg"] = overrides["custom_svg"]
    elif prev.get("image_svg_badge"):
        proj_obj["image_svg_badge"] = prev["image_svg_badge"]

    if overrides.get("en_overrides"):
        proj_obj["en_overrides"] = overrides["en_overrides"]

    # Limpiar claves None para JSON limpio
    return {k: v for k, v in proj_obj.items() if v is not None}


def sync_projects(offline: bool = False) -> None:
    print("=" * 68)
    print(" SINCRONIZADOR HÍBRIDO DE PROYECTOS // GITHUB API + OVERRIDES")
    print("=" * 68)

    meta = load_json(META_PATH)
    user = meta.get("github_user", "EduardCY")
    ignore_set = {r.lower() for r in (meta.get("ignore_repos") or [])}
    featured_order = meta.get("featured_repos") or []

    existing_doc = load_json(PROJECTS_PATH, {"projects": []})
    existing_projects = existing_doc.get("projects") or []
    existing_by_repo = {p["repo_name"]: p for p in existing_projects if p.get("repo_name")}

    repos: list[dict[str, Any]] = []
    includes_private = False
    token = os.environ.get("PORTFOLIO_SYNC_TOKEN") or os.environ.get("GITHUB_TOKEN") or None

    if offline:
        print("  [MODE] Offline: usando proyectos previamente sincronizados en caché.")
    else:
        try:
            if os.environ.get("PORTFOLIO_SYNC_TOKEN"):
                print("  [AUTH] Usando PORTFOLIO_SYNC_TOKEN (GitHub REST API).")
                repos, includes_private = fetch_repos_via_requests(os.environ["PORTFOLIO_SYNC_TOKEN"], user)
            elif shutil.which("gh"):
                print("  [AUTH] Usando sesión local autenticada de `gh` CLI.")
                repos, includes_private = fetch_repos_via_gh()
                token = None
            elif token:
                print("  [AUTH] Usando GITHUB_TOKEN (fallback).")
                repos, includes_private = fetch_repos_via_requests(token, user)
            else:
                raise RuntimeError("No se encontró PORTFOLIO_SYNC_TOKEN, GITHUB_TOKEN ni `gh` CLI.")
            print(f"  [OK] {len(repos)} repositorios obtenidos (incluye privados: {includes_private}).")
        except Exception as exc:
            print(f"  [WARN] No se pudo consultar GitHub ({exc}). Conservando caché local.")
            offline = True

    synced_projects: list[dict[str, Any]] = []
    seen_repos: set[str] = set()

    if not offline and repos:
        for repo in repos:
            if repo.get("fork"):
                continue
            rname = repo.get("name", "")
            if not rname or rname.lower() in ignore_set:
                continue
            seen_repos.add(rname)
            synced_projects.append(
                build_project_from_repo(repo, meta, token, existing_by_repo, fetch_langs=True)
            )

        # Si el token de CI solo vio repos públicos, preservar privados previos para no borrarlos
        if not includes_private:
            preserved = 0
            for prev in existing_projects:
                rn = prev.get("repo_name")
                if rn and prev.get("is_private") and rn not in seen_repos and rn.lower() not in ignore_set:
                    synced_projects.append(prev)
                    seen_repos.add(rn)
                    preserved += 1
            if preserved:
                print(f"  [SAFEGUARD] {preserved} proyectos privados preservados desde caché previa.")
    else:
        # Offline fallback: conservar repositorios GitHub existentes aplicando overrides
        for prev in existing_projects:
            rn = prev.get("repo_name")
            if rn and rn.lower() not in ignore_set:
                overrides = (meta.get("repo_overrides") or {}).get(rn, {})
                merged = {**prev}
                for k, v in overrides.items():
                    if k not in {"demo_url"}:
                        merged[k] = v
                if overrides.get("demo_url"):
                    merged.setdefault("links", {})["demo"] = overrides["demo_url"]
                merged["featured"] = rn in featured_order or bool(overrides.get("featured", merged.get("featured")))
                synced_projects.append(merged)
                seen_repos.add(rn)

    # Fusionar proyectos manuales (ej. VeraMarket y proyectos creativos)
    manual_projects = meta.get("manual_projects") or []
    for mp in manual_projects:
        mp_copy = dict(mp)
        mp_copy.setdefault("source", "manual")
        if mp_copy.get("category") == "software":
            mp_copy.setdefault("visibility", "private" if mp_copy.get("is_private") else "public")
            mp_copy.setdefault("status", "active")
            mp_copy.setdefault("domain_tags", ["fullstack"])
        synced_projects.append(mp_copy)

    # Orden determinista: software featured (en orden de featured_repos), luego activos recientes, archivados, luego creative
    def sort_key(p: dict[str, Any]) -> tuple:
        if p.get("category") != "software":
            return (2, 999, 0, p.get("id", ""))
        rname = p.get("repo_name") or p.get("id", "")
        is_feat = 0 if p.get("featured") else 1
        feat_idx = featured_order.index(rname) if rname in featured_order else 999
        status_rank = 0 if p.get("status") == "active" else 1
        # Invertir fecha pushed_at para orden descendente usando string negado no aplica: usar ordinal simple
        pushed = p.get("pushed_at") or p.get("date") or "0000"
        m = re.match(r"(\d{4})-?(\d{2})?-?(\d{2})?", pushed)
        date_int = int(f"{m.group(1)}{m.group(2) or '01'}{m.group(3) or '01'}") if m else 0
        return (0, is_feat, feat_idx, status_rank, -date_int, p.get("title", "").lower())

    synced_projects.sort(key=sort_key)

    sw = [p for p in synced_projects if p.get("category") == "software"]
    pub_count = sum(1 for p in sw if not p.get("is_private"))
    priv_count = sum(1 for p in sw if p.get("is_private"))
    active_count = sum(1 for p in sw if p.get("status") == "active")

    out_doc = {
        "$schema": "http://json-schema.org/draft-07/schema#",
        "_comment": (
            "ARCHIVO GENERADO AUTOMÁTICAMENTE por tools/sync_projects.py "
            "(GitHub API + data/projects_meta.json). "
            "Para personalizar títulos, descripciones, exclusiones o añadir proyectos manuales, "
            "edita data/projects_meta.json."
        ),
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "github_user": user,
        "summary": {
            "total_software": len(sw),
            "public": pub_count,
            "private": priv_count,
            "active": active_count,
            "archived": len(sw) - active_count,
        },
        "projects": synced_projects,
    }

    save_json(PROJECTS_PATH, out_doc)
    update_profile_image_paths()

    print(f"\n[EXITO] data/projects.json actualizado:")
    print(f"  - Software total : {len(sw)} (Públicos: {pub_count} | Privados: {priv_count} | Activos: {active_count})")
    print(f"  - Creativos      : {len(synced_projects) - len(sw)}")
    print("=" * 68)


def main() -> None:
    parser = argparse.ArgumentParser(description="Sincroniza proyectos de GitHub + overrides locales.")
    parser.add_argument("--offline", action="store_true", help="No consultar la API de GitHub.")
    args = parser.parse_args()
    sync_projects(offline=args.offline)


if __name__ == "__main__":
    main()
