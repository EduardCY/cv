#!/usr/bin/env python3
"""
tools/translate_i18n.py
=======================
Pipeline de traducción automática incremental ES -> EN con:
  - Caché por hash SHA-256 (data/i18n_cache.json): solo traduce textos nuevos o modificados.
  - Glosario técnico protegido (placeholders para no corromper frameworks, protocolos ni siglas).
  - Cascada de proveedores:
      1. Overrides manuales (en_overrides en projects_meta.json / data/i18n_overrides_en.json).
      2. Caché SHA-256 (pre-sembrada con las traducciones existentes de alta calidad en *_en.json).
      3. Gemini API (si existe GEMINI_API_KEY en entorno).
      4. deep_translator (si está instalado).
      5. Endpoint público Google Translate (gtx) vía requests con reintentos.
      6. Fallback seguro offline (preserva texto original + warning).

Uso:
    python3 tools/translate_i18n.py
    python3 tools/translate_i18n.py --offline
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import time
from pathlib import Path
from typing import Any

import requests

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = WORKSPACE_ROOT / "data"
CACHE_PATH = DATA_DIR / "i18n_cache.json"
OVERRIDES_PATH = DATA_DIR / "i18n_overrides_en.json"

PROFILE_ES = DATA_DIR / "profile_software.json"
PROFILE_EN = DATA_DIR / "profile_software_en.json"
CERTS_ES = DATA_DIR / "certifications.json"
CERTS_EN = DATA_DIR / "certifications_en.json"
PROJECTS_ES = DATA_DIR / "projects.json"
PROJECTS_EN = DATA_DIR / "projects_en.json"

# Términos técnicos invariantes protegidos durante la traducción
PROTECTED_TERMS = sorted(
    [
        "Oxford Placement Test",
        "Oxford University Press",
        "Universidad Autónoma de Occidente",
        "Dev Senior Code",
        "Jetpack Compose",
        "Health Connect",
        "Spring Boot 3",
        "Spring Data JPA",
        "Spring Boot",
        "GitHub Actions",
        "GitHub Pages",
        "Tailwind CSS",
        "OpenStreetMap",
        "Docker Compose",
        "Scikit-Learn",
        "SQLAlchemy",
        "PostgreSQL",
        "PostGIS",
        "FastAPI",
        "Next.js 14",
        "Next.js",
        "TypeScript",
        "JavaScript",
        "Kubernetes",
        "Terraform",
        "Prometheus",
        "Grafana",
        "OWASP ZAP",
        "Databricks",
        "Three.js",
        "WebGL",
        "Ollama",
        "LoRa Mesh",
        "LoRa",
        "DTN Queue",
        "DTN",
        "RIPS",
        "CUPS",
        "CIE-10",
        "RFC 7807",
        "CEFR C1",
        "C1 CEFR",
        "CI/CD",
        "RESTful",
        "OpenAPI",
        "NGINX",
        "Redis",
        "Firebase",
        "Room",
        "Kotlin",
        "Python",
        "Angular",
        "React 19",
        "React",
        "Node.js",
        "Vite",
        "Leaflet.js",
        "Vagrant",
        "VirtualBox",
        "IPTables",
        "Fail2ban",
        "GRUB",
        "GPL-3.0",
        "PWA",
        "JWT",
        "bcrypt",
        "ACID",
        "DAST",
        "IaC",
        "HCL",
        "SLM",
        "LLM",
        "RAG",
        "n8n",
        "UAO",
        "Kautivos Jeans",
        "VeraMarket",
        "SERVICIUDAD",
        "Win98",
        "Win97",
        "Windows 97",
        "Windows 98",
        "Ghostscript",
    ],
    key=len,
    reverse=True,
)

# Reemplazos directos rápidos para etiquetas recurrentes de UI/badge/estado
EXACT_GLOSSARY = {
    "Español": "Spanish",
    "Inglés": "English",
    "Nativo": "Native",
    "Lengua materna": "Mother tongue",
    "C1 Avanzado Profesional": "C1 Advanced Professional",
    "Fluido en conversación técnica, comprensión auditiva y redacción técnica": "Fluent in technical conversation, listening comprehension, and technical writing",
    "Especialista Certificado": "Certified Specialist",
    "Correo Electrónico": "Email",
    "En curso": "In Progress",
    "Graduado con Honores": "Graduated with Honors",
    "Inteligencia Artificial & Ciencia de Datos": "Artificial Intelligence & Data Science",
    "Backend & Arquitectura de Microservicios": "Backend & Microservices Architecture",
    "Cloud, DevOps & DevSecOps": "Cloud, DevOps & DevSecOps",
    "Bases de Datos & Persistencia Relacional": "Databases & Relational Persistence",
    "Frontend & Desarrollo Web": "Frontend & Web Development",
    "Sistemas Operativos, Redes & Seguridad": "Operating Systems, Networking & Security",
    "Privado": "Private",
    "Público": "Public",
    "Activo": "Active",
    "Archivado": "Archived",
    "Cali, Colombia": "Cali, Colombia",
    "Cali, Valle del Cauca, Colombia": "Cali, Valle del Cauca, Colombia",
    "2022 - Presente": "2022 – Present",
    "Noviembre 2021 - Diciembre 2021": "Nov 2021 – Dec 2021",
    "Repositorio privado y confidencial. Demostración técnica y acceso bajo solicitud profesional.": (
        "Private and confidential repository. Technical demonstration and access available upon professional request."
    ),
    "Repositorio privado y confidencial (proyecto local aún no publicado). Demostración técnica disponible bajo solicitud.": (
        "Private and confidential repository (local project pending publication). Technical demonstration available upon request."
    ),
}

# Claves que NO deben traducirse (identificadores, URLs, fechas, rutas)
SKIP_KEYS = {
    "id",
    "repo_name",
    "domain_tags",
    "origin",
    "visibility",
    "is_private",
    "featured",
    "source",
    "links",
    "topics",
    "pushed_at",
    "date",
    "primary_language",
    "code",
    "credential_url",
    "pdf_archive_path",
    "issue_date",
    "validity",
    "hours",
    "track",
    "photo",
    "banner",
    "email",
    "phone",
    "linkedin",
    "github",
    "platzi",
    "url",
    "icon",
    "signer",
    "institution",
    "organization",
    "company",
    "location",
    "tech_stack",
    "custom_svg",
    "en_overrides",
    "$schema",
    "_comment",
    "generated_at",
    "github_user",
    "summary",
    "image_svg_badge",
}


def load_json(path: Path, default: Any = None) -> Any:
    if not path.exists():
        return {} if default is None else default
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def text_hash(text: str) -> str:
    return hashlib.sha256(text.strip().encode("utf-8")).hexdigest()[:24]


def seed_cache_from_existing(cache: dict[str, str]) -> int:
    """Importa traducciones verificadas existentes para evitar re-traducir contenido curado."""
    added = 0

    def pair(es_val: Any, en_val: Any) -> None:
        nonlocal added
        if isinstance(es_val, str) and isinstance(en_val, str):
            es_s, en_s = es_val.strip(), en_val.strip()
            if es_s and en_s and es_s != en_s:
                h = text_hash(es_s)
                if h not in cache:
                    cache[h] = en_s
                    added += 1

    # 1. Certificaciones por ID
    c_es = {c["id"]: c for c in load_json(CERTS_ES, {}).get("certifications", []) if c.get("id")}
    c_en = {c["id"]: c for c in load_json(CERTS_EN, {}).get("certifications", []) if c.get("id")}
    for cid, es_item in c_es.items():
        if cid in c_en:
            en_item = c_en[cid]
            for k in ("title", "description", "level"):
                pair(es_item.get(k), en_item.get(k))
            es_sk = es_item.get("skills") or []
            en_sk = en_item.get("skills") or []
            if len(es_sk) == len(en_sk):
                for a, b in zip(es_sk, en_sk):
                    pair(a, b)

    # 2. Proyectos existentes por ID o repo_name
    p_es_list = load_json(PROJECTS_ES, {}).get("projects", [])
    p_en_list = load_json(PROJECTS_EN, {}).get("projects", [])
    p_en_by_id = {p.get("id"): p for p in p_en_list if p.get("id")}
    p_en_by_repo = {p.get("repo_name"): p for p in p_en_list if p.get("repo_name")}
    for es_item in p_es_list:
        en_item = p_en_by_id.get(es_item.get("id")) or p_en_by_repo.get(es_item.get("repo_name"))
        if not en_item:
            continue
        for k in ("title", "tagline", "summary_executive", "description", "sub_category", "architecture_details", "metrics", "access_note"):
            pair(es_item.get(k), en_item.get(k))
        es_hl = es_item.get("highlights") or []
        en_hl = en_item.get("highlights") or []
        if len(es_hl) == len(en_hl):
            for a, b in zip(es_hl, en_hl):
                pair(a, b)

    # 3. Perfil (personal summary, educación, experiencia, soft_skills)
    prof_es = load_json(PROFILE_ES, {})
    prof_en = load_json(PROFILE_EN, {})
    if prof_es and prof_en:
        for k in ("headline", "subtitle", "summary_hook"):
            pair((prof_es.get("personal") or {}).get(k), (prof_en.get("personal") or {}).get(k))
        for es_e, en_e in zip(prof_es.get("education") or [], prof_en.get("education") or []):
            for k in ("degree", "status"):
                pair(es_e.get(k), en_e.get(k))
        for es_x, en_x in zip(prof_es.get("experience") or [], prof_en.get("experience") or []):
            pair(es_x.get("role"), en_x.get("role"))
        for es_s, en_s in zip(prof_es.get("soft_skills") or [], prof_en.get("soft_skills") or []):
            pair(es_s, en_s)

    return added


def protect_terms(text: str) -> tuple[str, dict[str, str]]:
    """Reemplaza términos técnicos invariantes por placeholders."""
    tokens: dict[str, str] = {}
    out = text
    idx = 0
    for term in PROTECTED_TERMS:
        pattern = re.compile(re.escape(term))
        if pattern.search(out):
            tok = f"__TECHTERM{idx}__"
            out = pattern.sub(tok, out)
            tokens[tok] = term
            idx += 1
    return out, tokens


def restore_terms(text: str, tokens: dict[str, str]) -> str:
    out = text
    for tok, term in tokens.items():
        # Tolerar espacios insertados accidentalmente por traductores automáticos
        # y preservar separación legible cuando el traductor pega el token a una palabra.
        pattern = re.compile(re.escape(tok).replace("_", r"_\s*"), flags=re.IGNORECASE)

        def _repl(m: re.Match[str], _term: str = term) -> str:
            start, end = m.start(), m.end()
            s = m.string
            pre = " " if start > 0 and s[start - 1].isalnum() else ""
            post = " " if end < len(s) and s[end].isalnum() else ""
            return f"{pre}{_term}{post}"

        out = pattern.sub(_repl, out)
    # Limpiar espacios dobles y antes de puntuación
    out = re.sub(r"\s+([,.;:!?)\]])", r"\1", out)
    out = re.sub(r"([(\[])\s+", r"\1", out)
    out = re.sub(r"  +", " ", out).strip()
    return out


def fix_known_glued_terms(text: str) -> str:
    """Normaliza sistemáticamente espacios faltantes alrededor de términos protegidos y operadores."""
    if not isinstance(text, str) or not text.strip():
        return text
    out = text.replace("Habéas Data", "Habeas Data").replace("Habéas", "Habeas")

    # Separar sistemáticamente cualquier PROTECTED_TERM pegado a letras, dígitos o paréntesis/operadores
    for term in PROTECTED_TERMS:
        esc_t = re.escape(term)
        # Evitar partir compuestos válidos como Vitest (Vite+st)
        if term == "Vite":
            continue
        out = re.sub(rf"(?<![A-Za-z0-9])({esc_t})(?!(?:s\b|es\b|ed\b|ing\b))(?=[A-Za-z0-9])", r"\1 ", out)
        out = re.sub(rf"(?<![A-Za-z0-9])({esc_t})\(", r"\1 (", out)
        out = re.sub(rf"([a-z0-9])({esc_t})(?![A-Za-z0-9])", r"\1 \2", out)

    # Casos puntuales de dígitos/acronimos o compuestos específicos
    extra_fixes = [
        (r"\bVite st\b", "Vitest"),
        (r"\b(Win98|Windows 98)(aesthetics|Wellness)\b", r"\1 \2"),
        (r"\b(PWA)(Health|Serverless)\b", r"\1 \2"),
        (r"\b(Python)(3\.\d+|Scientist|CLI)\b", r"\1 \2"),
        (r"\b(Docker)(Volume|Compose)\b", r"\1 \2"),
        (r"\b(PostgreSQL|SQLAlchemy)(\d)", r"\1 \2"),
        (r"\b(SLM|LLM|DTN|RAG|IaC|DAST|CEFR|LoRa|API|RESTful|FastAPI|Redis|Ollama|Databricks|Kubernetes|Terraform|NGINX|Docker|React|Angular|Next\.js|Node\.js|GitHub|JavaScript|TypeScript|SQLAlchemy|PostGIS)([a-z]{2,})", r"\1 \2"),
        (r"\b(VS)(Code)\b", r"\1 \2"),
        (r"([A-Za-z0-9])(•)", r"\1 \2"),
        (r"(•)([A-Za-z0-9])", r"\1 \2"),
        (r"([A-Za-z0-9])(\+)(?=\s+[A-Za-z0-9])", r"\1 \2"),
        (r"([A-Za-z0-9])(&(?!\s|amp;|lt;|gt;|quot;|#))", r"\1 &"),
        (r"(&(?!amp;|lt;|gt;|quot;|#))([A-Za-z0-9])", r"& \2"),
        (r"([A-Za-z0-9])(\()(?!\s*\))", lambda m: m.group(0) if m.group(1) in {"O", "G", "V", "E", "F"} else f"{m.group(1)} ("),
    ]
    for pat, rep in extra_fixes:
        out = re.sub(pat, rep, out)

    out = re.sub(r"\s+([,.;:!?)\]])", r"\1", out)
    out = re.sub(r"([(\[])\s+", r"\1", out)
    out = re.sub(r"  +", " ", out).strip()
    return out


TECH_STACK_EN_MAP = {
    "RIPS (Salud)": "RIPS (Healthcare)",
    "Resolución 2275": "Resolution 2275",
    "Automatización": "Automation",
    "Auditoría Web": "Web Security Audit",
    "Teoría del Color": "Color Theory",
    "Guionismo Cinematográfico": "Screenwriting",
    "Ciberseguridad": "Cybersecurity",
    "Grafos / Dijkstra": "Graphs / Dijkstra",
    "Listas Dobles": "Doubly Linked Lists",
    "Pilas / Colas": "Stacks / Queues",
    "Ollama (SLM Local)": "Ollama (Local SLM)",
}


class TranslatorEngine:
    def __init__(self, cache: dict[str, str], overrides: dict[str, str], offline: bool = False) -> None:
        self.cache = cache
        self.overrides = overrides
        self.offline = offline
        self.gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
        self.api_calls = 0
        self.cache_hits = 0
        self.warnings = 0
        self._dt_client = None

        if not offline and not self.gemini_key:
            try:
                from deep_translator import GoogleTranslator  # type: ignore

                self._dt_client = GoogleTranslator(source="es", target="en")
            except Exception:
                self._dt_client = None

    def _call_gemini(self, text: str) -> str | None:
        if not self.gemini_key:
            return None
        url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent"
        headers = {"x-goog-api-key": self.gemini_key, "Content-Type": "application/json"}
        payload = {
            "contents": [
                {
                    "parts": [
                        {
                            "text": (
                                "Translate this Spanish software engineering CV text to concise, natural "
                                "professional English (C1 level). Keep placeholders like __TECHTERM0__, "
                                "bullets, punctuation, and URLs untouched. Return ONLY the translation.\n\n"
                                + text
                            )
                        }
                    ]
                }
            ],
            "generationConfig": {"temperature": 0.1},
        }
        try:
            resp = requests.post(url, headers=headers, json=payload, timeout=20)
            if resp.status_code == 200:
                data = resp.json()
                parts = data["candidates"][0]["content"]["parts"]
                return "".join(p.get("text", "") for p in parts).strip()
        except Exception:
            pass
        return None

    def _call_google_gtx(self, text: str) -> str | None:
        try:
            resp = requests.get(
                "https://translate.googleapis.com/translate_a/single",
                params={"client": "gtx", "sl": "es", "tl": "en", "dt": "t", "q": text},
                timeout=12,
            )
            if resp.status_code == 200:
                data = resp.json()
                if isinstance(data, list) and data and isinstance(data[0], list):
                    return "".join(seg[0] for seg in data[0] if seg and seg[0]).strip()
        except Exception:
            pass
        return None

    def translate(self, text: str) -> str:
        if not isinstance(text, str):
            return text
        stripped = text.strip()
        if not stripped:
            return text
        if stripped in self.overrides:
            self.cache_hits += 1
            return self.overrides[stripped]
        if stripped in EXACT_GLOSSARY:
            self.cache_hits += 1
            return EXACT_GLOSSARY[stripped]
        # No traducir strings puramente numéricas, URLs o emails
        if re.match(r"^(https?://|mailto:|[\d\s\-–/.:+•|]+$)", stripped):
            return text

        h = text_hash(stripped)
        if h in self.cache:
            self.cache_hits += 1
            return self.cache[h]

        if self.offline:
            self.warnings += 1
            return text

        protected, tokens = protect_terms(stripped)
        translated: str | None = None

        # 1. Gemini API si está configurada
        if self.gemini_key:
            translated = self._call_gemini(protected)

        # 2. deep_translator si está instalado
        if not translated and self._dt_client is not None:
            try:
                translated = self._dt_client.translate(protected)
            except Exception:
                translated = None

        # 3. Google Translate público (gtx) vía requests
        if not translated:
            translated = self._call_google_gtx(protected)
            time.sleep(0.08)

        if translated:
            restored = restore_terms(translated, tokens)
            self.cache[h] = restored
            self.api_calls += 1
            return restored

        self.warnings += 1
        return text


def translate_obj(obj: Any, engine: TranslatorEngine, key_name: str = "") -> Any:
    if key_name == "tech_stack" and isinstance(obj, list):
        return [TECH_STACK_EN_MAP.get(s, s) if isinstance(s, str) else s for s in obj]
    if key_name in SKIP_KEYS:
        return obj
    if key_name == "category" and isinstance(obj, str) and obj in {"software", "creative"}:
        return obj
    if key_name == "status" and isinstance(obj, str) and obj in {"active", "archived"}:
        return obj
    if key_name == "languages" and isinstance(obj, list) and obj and isinstance(obj[0], dict) and "pct" in obj[0]:
        return obj
    if key_name == "name" and isinstance(obj, str) and obj in {"Eduard Criollo Yule", "LinkedIn", "GitHub", "Platzi"}:
        return obj
    if isinstance(obj, str):
        return fix_known_glued_terms(engine.translate(obj))
    if isinstance(obj, list):
        return [translate_obj(item, engine, key_name) for item in obj]
    if isinstance(obj, dict):
        result: dict[str, Any] = {}
        en_ov = obj.get("en_overrides") if isinstance(obj.get("en_overrides"), dict) else {}
        for k, v in obj.items():
            if k == "en_overrides":
                continue
            if k in en_ov:
                result[k] = en_ov[k]
            else:
                result[k] = translate_obj(v, engine, k)
        return result
    return obj


def localize_svg_en(svg: str) -> str:
    """Ajusta etiquetas menores dentro de SVGs de proyecto para la edición EN."""
    if not svg:
        return svg
    return (
        svg.replace("REPOSITORIO PRIVADO", "PRIVATE REPOSITORY")
        .replace("Privado", "Private")
        .replace("Público", "Public")
        .replace("DONANTE", "DONOR")
        .replace("LOGÍSTICA", "LOGISTICS")
        .replace("COMEDOR", "KITCHEN")
        .replace("Primer Puesto Certamen de Cuento", "First Prize Short Story Contest")
    )


def run_translation(offline: bool = False) -> None:
    print("=" * 68)
    print(" TRADUCTOR AUTOMÁTICO INCREMENTAL ES -> EN // CACHÉ SHA-256")
    print("=" * 68)

    cache = {k: fix_known_glued_terms(v) for k, v in load_json(CACHE_PATH, {}).items()}
    seeded = seed_cache_from_existing(cache)
    overrides = load_json(OVERRIDES_PATH, {})
    engine = TranslatorEngine(cache=cache, overrides=overrides, offline=offline)

    if seeded:
        print(f"  [SEED] {seeded} traducciones existentes importadas al caché SHA-256.")

    # 1. Perfil Software
    prof_es = load_json(PROFILE_ES, {})
    if prof_es:
        prof_en = translate_obj(prof_es, engine)
        prof_en["_comment"] = (
            "AUTO-GENERATED from data/profile_software.json by tools/translate_i18n.py. "
            "Edit the Spanish source or data/i18n_overrides_en.json."
        )
        # Normalizar notas de contacto
        if "personal" in prof_en and "contact" in prof_en["personal"]:
            prof_en["personal"]["contact"]["phone_note"] = "Available upon professional request"
        save_json(PROFILE_EN, prof_en)

    # 2. Certificaciones
    certs_es = load_json(CERTS_ES, {})
    if certs_es:
        certs_en = translate_obj(certs_es, engine)
        certs_en["_comment"] = (
            "AUTO-GENERATED from data/certifications.json by tools/translate_i18n.py."
        )
        save_json(CERTS_EN, certs_en)

    # 3. Proyectos
    projs_es = load_json(PROJECTS_ES, {})
    if projs_es:
        projs_en = translate_obj(projs_es, engine)
        projs_en["_comment"] = (
            "AUTO-GENERATED from data/projects.json by tools/translate_i18n.py."
        )
        for p in projs_en.get("projects", []):
            if p.get("image_svg_badge"):
                p["image_svg_badge"] = localize_svg_en(p["image_svg_badge"])
            if p.get("links", {}).get("contact"):
                p["links"]["contact"] = p["links"]["contact"].replace(
                    "Solicitud%20de%20Demostraci%C3%B3n%20T%C3%A9cnica",
                    "Technical%20Demo%20Request",
                )
        save_json(PROJECTS_EN, projs_en)

    save_json(CACHE_PATH, dict(sorted(cache.items())))

    print(f"  [OK] Traducciones completadas:")
    print(f"       - Hits de caché/glosario : {engine.cache_hits}")
    print(f"       - Nuevas traducciones    : {engine.api_calls}")
    print(f"       - Warnings (offline/fb)  : {engine.warnings}")
    print(f"       - Total entradas caché   : {len(cache)}")
    print("=" * 68)


def main() -> None:
    parser = argparse.ArgumentParser(description="Traduce incrementalmente data/*.json de ES a EN.")
    parser.add_argument("--offline", action="store_true", help="Usar solo caché y glosario local.")
    args = parser.parse_args()
    run_translation(offline=args.offline)


if __name__ == "__main__":
    main()
