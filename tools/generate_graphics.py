#!/usr/bin/env python3
"""
tools/generate_graphics.py
==========================
Generador de gráficos vectoriales SVG de doble nivel (cero dependencias externas,
peso mínimo y nitidez perfecta tanto en navegador como en exportación PDF):

  1. Por proyecto (image_svg_badge en data/projects.json):
     Diagrama de arquitectura vectorial (viewBox 420x150) con paleta por disciplina,
     nodos conectados, badge PUBLIC / PRIVATE y barra proporcional de lenguajes.

  2. Panel analítico global (data/analytics.json):
     Estadísticas reales del portafolio + 4 variantes SVG vectoriales:
     ES/EN × tema claro (CV Web / PDF) y tema oscuro (Portafolio Win97 / Portal).

Uso:
    python3 tools/generate_graphics.py
"""

from __future__ import annotations

import html
import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = WORKSPACE_ROOT / "data"
PROJECTS_PATH = DATA_DIR / "projects.json"
ANALYTICS_PATH = DATA_DIR / "analytics.json"

# Paletas por dominio técnico
DOMAIN_PALETTES = {
    "ai": {"accent": "#22d3ee", "secondary": "#a78bfa", "bg": "#0b1020", "label": "AI & DATA"},
    "mobile": {"accent": "#34d399", "secondary": "#38bdf8", "bg": "#081415", "label": "MOBILE & HEALTH"},
    "devops": {"accent": "#60a5fa", "secondary": "#10b981", "bg": "#09111e", "label": "CLOUD & DEVOPS"},
    "systems": {"accent": "#f59e0b", "secondary": "#f87171", "bg": "#15100b", "label": "SYSTEMS & SEC"},
    "backend": {"accent": "#38bdf8", "secondary": "#818cf8", "bg": "#0a101d", "label": "BACKEND & API"},
    "fullstack": {"accent": "#60a5fa", "secondary": "#14b8a6", "bg": "#090f1a", "label": "FULL STACK"},
    "creative": {"accent": "#fb7185", "secondary": "#f59e0b", "bg": "#140c13", "label": "CREATIVE TECH"},
}

LANG_COLORS = {
    "Python": "#3572A5",
    "TypeScript": "#3178C6",
    "JavaScript": "#eab308",
    "Kotlin": "#A97BFF",
    "HTML": "#e34c26",
    "CSS": "#563d7c",
    "Java": "#b07219",
    "C": "#64748b",
    "Shell": "#10b981",
    "Jupyter Notebook": "#DA5B0B",
    "PowerShell": "#012456",
    "Dockerfile": "#2496ed",
    "HCL": "#7b42bc",
    "Ruby": "#CC342D",
}

DISCIPLINE_LABELS = {
    "ai": ("IA, ML & Edge AI", "AI, ML & Edge AI"),
    "fullstack": ("Full Stack & SaaS", "Full Stack & SaaS"),
    "backend": ("Backend & APIs", "Backend & APIs"),
    "devops": ("Cloud & DevOps", "Cloud & DevOps"),
    "systems": ("Sistemas, Redes & EDA", "Systems, Net & DSA"),
    "mobile": ("Android & Salud", "Android & Health"),
    "creative": ("Creative Tech", "Creative Tech"),
}


def esc(text: str) -> str:
    return html.escape(str(text or ""), quote=True)


def shorten(text: str, max_len: int = 18) -> str:
    s = str(text or "").strip()
    if len(s) <= max_len:
        return s
    return s[: max_len - 1].rstrip() + "…"


def pick_palette(project: dict[str, Any]) -> dict[str, str]:
    tags = project.get("domain_tags") or []
    for key in ("mobile", "ai", "devops", "systems", "creative", "backend", "fullstack"):
        if key in tags:
            return DOMAIN_PALETTES[key]
    return DOMAIN_PALETTES["fullstack"]


def infer_arch_nodes(project: dict[str, Any]) -> list[tuple[str, str]]:
    """Deriva 3 nodos técnicos claros para el diagrama de arquitectura SVG."""
    custom_nodes = project.get("architecture_nodes")
    if isinstance(custom_nodes, list) and len(custom_nodes) >= 2:
        out: list[tuple[str, str]] = []
        for n in custom_nodes[:3]:
            if isinstance(n, dict):
                out.append((shorten(n.get("title", "NODE"), 16), shorten(n.get("sub", ""), 18)))
            elif isinstance(n, (list, tuple)) and len(n) >= 2:
                out.append((shorten(n[0], 16), shorten(n[1], 18)))
            else:
                out.append((shorten(str(n), 16), ""))
        if out:
            return out

    stack = [str(s) for s in (project.get("tech_stack") or [])]
    primary = project.get("primary_language") or (stack[0] if stack else "CODE")
    tags = set(project.get("domain_tags") or [])

    if "mobile" in tags:
        return [
            ("ANDROID UI", shorten(stack[1] if len(stack) > 1 else "Compose", 16)),
            ("CORE APP", shorten(primary, 16)),
            ("SYNC / CLOUD", shorten(stack[2] if len(stack) > 2 else "Health API", 16)),
        ]
    if "devops" in tags:
        return [
            ("IAC / CODE", shorten(stack[0] if stack else "Terraform", 16)),
            ("PIPELINE", shorten(stack[1] if len(stack) > 1 else "Docker / k8s", 16)),
            ("MONITOR / SEC", shorten(stack[2] if len(stack) > 2 else "Observability", 16)),
        ]
    if "ai" in tags:
        return [
            ("DATA / INPUT", shorten(stack[1] if len(stack) > 1 else "Pipelines", 16)),
            ("MODEL / SLM", shorten(primary, 16)),
            ("API / ACTION", shorten(stack[2] if len(stack) > 2 else "Inference", 16)),
        ]
    if "systems" in tags:
        return [
            ("INTERFACE", shorten(stack[0] if stack else "CLI / Web", 16)),
            ("CORE ENGINE", shorten(primary, 16)),
            ("RUNTIME / OS", shorten(stack[1] if len(stack) > 1 else "Linux / Net", 16)),
        ]

    return [
        ("FRONTEND", shorten(stack[0] if stack else "Web UI", 16)),
        ("BACKEND", shorten(stack[1] if len(stack) > 1 else primary, 16)),
        ("STORAGE", shorten(stack[2] if len(stack) > 2 else "Database", 16)),
    ]


def build_project_svg(project: dict[str, Any]) -> str:
    """Genera un diagrama SVG compacto de arquitectura para un proyecto."""
    if project.get("custom_svg"):
        return project["custom_svg"]

    pal = pick_palette(project)
    accent = pal["accent"]
    secondary = pal["secondary"]
    bg = pal["bg"]
    is_private = bool(project.get("is_private"))
    status = project.get("status", "active")

    repo_label = (project.get("repo_name") or project.get("title") or "PROJECT").upper()
    repo_label = re.sub(r"[^A-Z0-9 _\-/.]", "", repo_label)
    repo_label = shorten(repo_label, 28)

    badge_fill = "#451a03" if is_private else "#052e16"
    badge_stroke = "#f59e0b" if is_private else "#10b981"
    badge_text = "PRIVATE" if is_private else "PUBLIC"

    nodes = infer_arch_nodes(project)
    node_xs = [22, 152, 282] if len(nodes) == 3 else [68, 238]
    node_w = 116 if len(nodes) == 3 else 118

    node_svgs: list[str] = []
    for idx, (ntitle, nsub) in enumerate(nodes):
        x = node_xs[idx]
        stroke = accent if idx == 0 else (secondary if idx == 1 else badge_stroke)
        node_svgs.append(
            f"<rect x='{x}' y='48' width='{node_w}' height='56' rx='6' fill='#111827' stroke='{stroke}' stroke-width='1.5'/>"
            f"<text x='{x + node_w/2:.1f}' y='72' text-anchor='middle' fill='#f8fafc' font-family='monospace' font-size='9.5' font-weight='bold'>{esc(ntitle)}</text>"
            f"<text x='{x + node_w/2:.1f}' y='89' text-anchor='middle' fill='#94a3b8' font-family='sans-serif' font-size='8.5'>{esc(nsub)}</text>"
        )
        if idx < len(nodes) - 1:
            x1 = x + node_w
            x2 = node_xs[idx + 1]
            mid_y = 76
            node_svgs.append(
                f"<line x1='{x1}' y1='{mid_y}' x2='{x2 - 4}' y2='{mid_y}' stroke='{stroke}' stroke-width='1.6'/>"
                f"<polygon points='{x2},{mid_y} {x2 - 5},{mid_y - 3.5} {x2 - 5},{mid_y + 3.5}' fill='{stroke}'/>"
            )

    # Barra proporcional de lenguajes
    langs = project.get("languages") or []
    if not langs and project.get("primary_language"):
        langs = [{"name": project["primary_language"], "pct": 100.0}]
    bar_x = 22
    bar_w = 376
    bar_y = 122
    bar_parts: list[str] = []
    cur_x = float(bar_x)
    total_pct = sum(float(l.get("pct", 0)) for l in langs) or 100.0
    for l in langs[:4]:
        lname = l.get("name", "Code")
        seg_w = (float(l.get("pct", 0)) / total_pct) * bar_w
        if seg_w < 2:
            continue
        col = LANG_COLORS.get(lname, accent)
        bar_parts.append(
            f"<rect x='{cur_x:.1f}' y='{bar_y}' width='{seg_w:.1f}' height='5' fill='{col}'/>"
        )
        cur_x += seg_w
    if not bar_parts:
        bar_parts.append(f"<rect x='{bar_x}' y='{bar_y}' width='{bar_w}' height='5' fill='{accent}' opacity='0.5'/>")

    footer_left = " • ".join(
        f"{l.get('name')} {round(float(l.get('pct', 0)))}%" for l in langs[:3] if l.get("name")
    ) or shorten(" • ".join((project.get("tech_stack") or [])[:3]), 42)
    status_label = "ACTIVE" if status == "active" else "ARCHIVED"
    year_str = esc(project.get("date", "2026"))

    svg = (
        f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 420 150' class='project-preview-svg' role='img' aria-label='{esc(project.get('title', repo_label))}'>"
        f"<defs><linearGradient id='g-{esc(project.get('id', 'p'))}' x1='0' y1='0' x2='1' y2='1'>"
        f"<stop offset='0%' stop-color='{bg}'/><stop offset='100%' stop-color='#0f172a'/></linearGradient></defs>"
        f"<rect width='420' height='150' rx='8' fill='url(#g-{esc(project.get('id', 'p'))})'/>"
        f"<rect x='1' y='1' width='418' height='148' rx='7' fill='none' stroke='#1e293b' stroke-width='1'/>"
        f"<text x='22' y='26' fill='{accent}' font-family='monospace' font-size='9.5' font-weight='bold'>{esc(repo_label)}</text>"
        f"<rect x='324' y='13' width='74' height='18' rx='9' fill='{badge_fill}' stroke='{badge_stroke}' stroke-width='1'/>"
        f"<text x='361' y='25' text-anchor='middle' fill='{badge_stroke}' font-family='monospace' font-size='8.5' font-weight='bold'>{badge_text}</text>"
        f"<line x1='22' y1='36' x2='398' y2='36' stroke='#1e293b' stroke-width='1'/>"
        + "".join(node_svgs)
        + f"<rect x='{bar_x}' y='{bar_y}' width='{bar_w}' height='5' rx='2.5' fill='#1e293b'/>"
        + "".join(bar_parts)
        + f"<text x='22' y='140' fill='#94a3b8' font-family='monospace' font-size='8'>{esc(shorten(footer_left, 44))}</text>"
        f"<text x='398' y='140' text-anchor='end' fill='{accent}' font-family='monospace' font-size='8'>{status_label} • {year_str}</text>"
        f"</svg>"
    )
    return svg


def compute_analytics(projects: list[dict[str, Any]]) -> dict[str, Any]:
    """Calcula métricas reales sobre los proyectos de software sincronizados."""
    sw = [p for p in projects if p.get("category") == "software"]
    total = len(sw) or 1
    pub = sum(1 for p in sw if not p.get("is_private"))
    priv = sum(1 for p in sw if p.get("is_private"))
    active = sum(1 for p in sw if p.get("status") == "active")
    archived = len(sw) - active

    lang_counter: Counter[str] = Counter()
    disc_counter: Counter[str] = Counter()
    for p in sw:
        pl = p.get("primary_language")
        if pl and pl != "N/A":
            lang_counter[pl] += 1
        elif p.get("tech_stack"):
            lang_counter[p["tech_stack"][0].split("(")[0].strip()] += 1

        tags = p.get("domain_tags") or ["fullstack"]
        # Asignar categoría primaria determinista para gráfico sin doble conteo
        for key in ("mobile", "ai", "devops", "systems", "backend", "fullstack", "creative"):
            if key in tags:
                disc_counter[key] += 1
                break

    top_langs = [
        {"name": name, "count": cnt, "pct": round((cnt / total) * 100, 1), "color": LANG_COLORS.get(name, "#3b82f6")}
        for name, cnt in lang_counter.most_common(6)
    ]

    disciplines = [
        {
            "key": k,
            "label_es": DISCIPLINE_LABELS.get(k, (k.title(), k.title()))[0],
            "label_en": DISCIPLINE_LABELS.get(k, (k.title(), k.title()))[1],
            "count": cnt,
            "pct": round((cnt / total) * 100, 1),
            "color": DOMAIN_PALETTES.get(k, DOMAIN_PALETTES["fullstack"])["accent"],
        }
        for k, cnt in disc_counter.most_common(6)
    ]

    return {
        "total": len(sw),
        "public_count": pub,
        "private_count": priv,
        "active_count": active,
        "archived_count": archived,
        "public_pct": round((pub / total) * 100, 1),
        "private_pct": round((priv / total) * 100, 1),
        "top_languages": top_langs,
        "disciplines": disciplines,
    }


def render_global_analytics_svg(stats: dict[str, Any], lang: str = "es", theme: str = "light") -> str:
    """Genera el panel analítico SVG global (viewBox 760x208) en tema claro o oscuro."""
    is_en = lang == "en"
    is_dark = theme == "dark"

    bg = "#0d1321" if is_dark else "#f8fafc"
    card_bg = "#151d30" if is_dark else "#ffffff"
    border = "#28354f" if is_dark else "#e2e8f0"
    text_main = "#f1f5f9" if is_dark else "#0f172a"
    text_muted = "#94a3b8" if is_dark else "#64748b"
    track_bg = "#1e293b" if is_dark else "#e2e8f0"
    pub_col = "#10b981"
    priv_col = "#f59e0b"
    act_col = "#3b82f6"

    title = (
        "PORTFOLIO TELEMETRY // PUBLIC & PRIVATE REPOSITORIES"
        if is_en
        else "PANORAMA TÉCNICO // REPOSITORIOS PÚBLICOS Y PRIVADOS"
    )
    lbl_total = "Total" if is_en else "Total"
    lbl_pub = "Public" if is_en else "Públicos"
    lbl_priv = "Private" if is_en else "Privados"
    lbl_act = "Active" if is_en else "Activos"
    lbl_lang_sec = "Primary Stack Distribution" if is_en else "Distribución por Lenguaje Principal"
    lbl_disc_sec = "Engineering Domains" if is_en else "Áreas de Ingeniería"
    lbl_vis_sec = "Repository Visibility" if is_en else "Visibilidad de Repositorios"

    total = max(1, stats["total"])
    pub_w = (stats["public_count"] / total) * 196
    priv_w = (stats["private_count"] / total) * 196

    # KPI boxes (left column)
    kpis = [
        (lbl_total, stats["total"], act_col, 20),
        (lbl_pub, stats["public_count"], pub_col, 72),
        (lbl_priv, stats["private_count"], priv_col, 124),
        (lbl_act, stats["active_count"], "#06b6d4", 176),
    ]
    kpi_svg = []
    for label, val, col, x in kpis:
        kpi_svg.append(
            f"<rect x='{x}' y='42' width='46' height='46' rx='6' fill='{card_bg}' stroke='{border}' stroke-width='1'/>"
            f"<text x='{x + 23}' y='64' text-anchor='middle' fill='{col}' font-family='monospace' font-size='15' font-weight='bold'>{val}</text>"
            f"<text x='{x + 23}' y='79' text-anchor='middle' fill='{text_muted}' font-family='sans-serif' font-size='8'>{esc(label)}</text>"
        )

    # Stacked visibility bar below KPIs
    vis_svg = (
        f"<text x='20' y='112' fill='{text_main}' font-family='sans-serif' font-size='9.5' font-weight='bold'>{esc(lbl_vis_sec)}</text>"
        f"<rect x='20' y='122' width='202' height='12' rx='6' fill='{track_bg}'/>"
        f"<rect x='20' y='122' width='{max(4, pub_w):.1f}' height='12' rx='4' fill='{pub_col}'/>"
        f"<rect x='{20 + pub_w:.1f}' y='122' width='{max(0, priv_w):.1f}' height='12' rx='4' fill='{priv_col}'/>"
        f"<circle cx='25' cy='151' r='4' fill='{pub_col}'/>"
        f"<text x='33' y='154' fill='{text_muted}' font-family='sans-serif' font-size='9'>{esc(lbl_pub)}: {stats['public_count']} ({stats['public_pct']}%)</text>"
        f"<circle cx='126' cy='151' r='4' fill='{priv_col}'/>"
        f"<text x='134' y='154' fill='{text_muted}' font-family='sans-serif' font-size='9'>{esc(lbl_priv)}: {stats['private_count']} ({stats['private_pct']}%)</text>"
        f"<text x='20' y='178' fill='{text_muted}' font-family='monospace' font-size='8'>● {lbl_act}: {stats['active_count']} | {('Archived' if is_en else 'Archivados')}: {stats['archived_count']}</text>"
    )

    # Middle column: Top languages horizontal bars
    lang_rows = []
    langs = stats["top_languages"]
    max_cnt = max([l["count"] for l in langs], default=1)
    for i, item in enumerate(langs[:6]):
        y = 58 + i * 23
        bw = (item["count"] / max_cnt) * 120
        lang_rows.append(
            f"<text x='250' y='{y + 9}' fill='{text_main}' font-family='sans-serif' font-size='9'>{esc(shorten(item['name'], 14))}</text>"
            f"<rect x='336' y='{y + 1}' width='120' height='10' rx='5' fill='{track_bg}'/>"
            f"<rect x='336' y='{y + 1}' width='{max(4, bw):.1f}' height='10' rx='5' fill='{item['color']}'/>"
            f"<text x='462' y='{y + 9}' fill='{text_muted}' font-family='monospace' font-size='8.5'>{item['count']}</text>"
        )

    # Right column: Domains horizontal bars
    disc_rows = []
    discs = stats["disciplines"]
    max_d = max([d["count"] for d in discs], default=1)
    for i, item in enumerate(discs[:6]):
        y = 58 + i * 23
        label = item["label_en"] if is_en else item["label_es"]
        bw = (item["count"] / max_d) * 95
        disc_rows.append(
            f"<text x='505' y='{y + 9}' fill='{text_main}' font-family='sans-serif' font-size='9'>{esc(shorten(label, 18))}</text>"
            f"<rect x='614' y='{y + 1}' width='95' height='10' rx='5' fill='{track_bg}'/>"
            f"<rect x='614' y='{y + 1}' width='{max(4, bw):.1f}' height='10' rx='5' fill='{item['color']}'/>"
            f"<text x='715' y='{y + 9}' fill='{text_muted}' font-family='monospace' font-size='8.5'>{item['count']}</text>"
        )

    return (
        f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 760 206' class='analytics-global-svg' role='img' aria-label='{esc(title)}'>"
        f"<rect width='760' height='206' rx='10' fill='{bg}' stroke='{border}' stroke-width='1.5'/>"
        f"<text x='20' y='25' fill='{text_muted}' font-family='monospace' font-size='9.5' font-weight='bold'>{esc(title)}</text>"
        f"<line x1='20' y1='33' x2='740' y2='33' stroke='{border}' stroke-width='1'/>"
        f"<line x1='236' y1='42' x2='236' y2='190' stroke='{border}' stroke-width='1'/>"
        f"<line x1='490' y1='42' x2='490' y2='190' stroke='{border}' stroke-width='1'/>"
        + "".join(kpi_svg)
        + vis_svg
        + f"<text x='250' y='49' fill='{text_main}' font-family='sans-serif' font-size='9.5' font-weight='bold'>{esc(lbl_lang_sec)}</text>"
        + "".join(lang_rows)
        + f"<text x='505' y='49' fill='{text_main}' font-family='sans-serif' font-size='9.5' font-weight='bold'>{esc(lbl_disc_sec)}</text>"
        + "".join(disc_rows)
        + "</svg>"
    )


def render_win97_analytics_svg(stats: dict[str, Any], lang: str = "es") -> str:
    """Genera el panel analítico global en estilo auténtico Windows 97/98 (biseles 3D, 0px radius, barras segmentadas)."""
    is_en = lang == "en"
    title = (
        "PROJECTS TELEMETRY MONITOR — PUBLIC & PRIVATE REPOSITORIES"
        if is_en
        else "MONITOR DE TELEMETRÍA — REPOSITORIOS PÚBLICOS Y PRIVADOS"
    )
    lbl_total = "Total"
    lbl_pub = "Public" if is_en else "Públicos"
    lbl_priv = "Private" if is_en else "Privados"
    lbl_act = "Active" if is_en else "Activos"
    lbl_arch = "Archived" if is_en else "Archivados"
    lbl_vis_sec = "Repository Visibility" if is_en else "Visibilidad de Repositorios"
    lbl_lang_sec = "Primary Languages" if is_en else "Lenguaje Principal"
    lbl_disc_sec = "Engineering Domains" if is_en else "Áreas de Ingeniería"

    def bevel_sunken(x: float, y: float, w: float, h: float, fill: str = "#ffffff") -> str:
        return (
            f"<rect x='{x}' y='{y}' width='{w}' height='{h}' fill='{fill}'/>"
            f"<line x1='{x}' y1='{y}' x2='{x + w}' y2='{y}' stroke='#808080' stroke-width='1'/>"
            f"<line x1='{x}' y1='{y}' x2='{x}' y2='{y + h}' stroke='#808080' stroke-width='1'/>"
            f"<line x1='{x + 1}' y1='{y + 1}' x2='{x + w - 1}' y2='{y + 1}' stroke='#000000' stroke-width='1'/>"
            f"<line x1='{x + 1}' y1='{y + 1}' x2='{x + 1}' y2='{y + h - 1}' stroke='#000000' stroke-width='1'/>"
            f"<line x1='{x}' y1='{y + h}' x2='{x + w}' y2='{y + h}' stroke='#ffffff' stroke-width='1'/>"
            f"<line x1='{x + w}' y1='{y}' x2='{x + w}' y2='{y + h}' stroke='#ffffff' stroke-width='1'/>"
        )

    def win97_segmented_bar(x: float, y: float, track_w: float, fill_w: float, color: str, h: int = 10) -> str:
        """Barra de progreso clásica segmentada de Windows 95/97/98."""
        parts = [bevel_sunken(x, y, track_w, h, "#ffffff")]
        inner_x = x + 2
        inner_w = max(0.0, min(fill_w, track_w - 4))
        seg_w = 6
        gap = 2
        cur = 0.0
        while cur + 2 <= inner_w:
            sw = min(seg_w, inner_w - cur)
            parts.append(f"<rect x='{inner_x + cur:.1f}' y='{y + 2}' width='{sw:.1f}' height='{h - 4}' fill='{color}'/>")
            cur += seg_w + gap
        return "".join(parts)

    total = max(1, stats["total"])
    pub_w = (stats["public_count"] / total) * 202
    priv_w = (stats["private_count"] / total) * 202

    # 4 contadores KPI estilo pozo hundido clásico
    kpis = [
        (lbl_total, stats["total"], "#000080", 14),
        (lbl_pub, stats["public_count"], "#006400", 67),
        (lbl_priv, stats["private_count"], "#8b4513", 120),
        (lbl_act, stats["active_count"], "#008080", 173),
    ]
    kpi_svg = []
    for label, val, col, x in kpis:
        kpi_svg.append(
            bevel_sunken(x, 38, 48, 44, "#ffffff")
            + f"<text x='{x + 24}' y='60' text-anchor='middle' fill='{col}' font-family='Courier New, monospace' font-size='15' font-weight='bold'>{val}</text>"
            + f"<text x='{x + 24}' y='75' text-anchor='middle' fill='#000000' font-family='Tahoma, Arial, sans-serif' font-size='8.5'>{esc(label)}</text>"
        )

    # Barra apilada de visibilidad con bisel hundido Win97
    vis_svg = (
        f"<text x='14' y='103' fill='#000080' font-family='Tahoma, Arial, sans-serif' font-size='9.5' font-weight='bold'>{esc(lbl_vis_sec)}</text>"
        + bevel_sunken(14, 110, 207, 14, "#ffffff")
        + f"<rect x='16' y='112' width='{max(4, pub_w):.1f}' height='10' fill='#008000'/>"
        + f"<rect x='{16 + pub_w:.1f}' y='112' width='{max(0, priv_w):.1f}' height='10' fill='#b45309'/>"
        + f"<rect x='14' y='133' width='8' height='8' fill='#008000' stroke='#000000' stroke-width='0.7'/>"
        + f"<text x='26' y='140' fill='#000000' font-family='Tahoma, Arial, sans-serif' font-size='9'>{esc(lbl_pub)}: {stats['public_count']} ({stats['public_pct']}%)</text>"
        + f"<rect x='122' y='133' width='8' height='8' fill='#b45309' stroke='#000000' stroke-width='0.7'/>"
        + f"<text x='134' y='140' fill='#000000' font-family='Tahoma, Arial, sans-serif' font-size='9'>{esc(lbl_priv)}: {stats['private_count']} ({stats['private_pct']}%)</text>"
        + bevel_sunken(14, 152, 207, 22, "#dfdfdf")
        + f"<text x='22' y='166' fill='#000000' font-family='Courier New, monospace' font-size='8.5'>{esc(lbl_act)}: {stats['active_count']} | {esc(lbl_arch)}: {stats['archived_count']}</text>"
    )

    # Columna central: Lenguajes con barras segmentadas Win97
    win97_lang_colors = ["#000080", "#008080", "#006400", "#800000", "#4b0082", "#8b4513"]
    lang_rows = []
    langs = stats["top_languages"]
    max_cnt = max([l["count"] for l in langs], default=1)
    for i, item in enumerate(langs[:6]):
        y = 54 + i * 21
        bw = (item["count"] / max_cnt) * 124
        col = win97_lang_colors[i % len(win97_lang_colors)]
        lang_rows.append(
            f"<text x='242' y='{y + 9}' fill='#000000' font-family='Tahoma, Arial, sans-serif' font-size='9'>{esc(shorten(item['name'], 13))}</text>"
            + win97_segmented_bar(326, y, 128, bw, col, h=11)
            + f"<text x='460' y='{y + 9}' fill='#000080' font-family='Courier New, monospace' font-size='9' font-weight='bold'>{item['count']}</text>"
        )

    # Columna derecha: Dominios con barras segmentadas Win97
    disc_rows = []
    discs = stats["disciplines"]
    max_d = max([d["count"] for d in discs], default=1)
    for i, item in enumerate(discs[:6]):
        y = 54 + i * 21
        label = item["label_en"] if is_en else item["label_es"]
        bw = (item["count"] / max_d) * 100
        col = "#000080" if i % 2 == 0 else "#008080"
        disc_rows.append(
            f"<text x='496' y='{y + 9}' fill='#000000' font-family='Tahoma, Arial, sans-serif' font-size='9'>{esc(shorten(label, 18))}</text>"
            + win97_segmented_bar(610, y, 104, bw, col, h=11)
            + f"<text x='720' y='{y + 9}' fill='#000080' font-family='Courier New, monospace' font-size='9' font-weight='bold'>{item['count']}</text>"
        )

    return (
        f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 760 190' class='analytics-global-svg win97-analytics-svg' role='img' aria-label='{esc(title)}'>"
        "<defs><linearGradient id='win97bar' x1='0' y1='0' x2='1' y2='0'>"
        "<stop offset='0%' stop-color='#000080'/><stop offset='100%' stop-color='#1084d0'/></linearGradient></defs>"
        "<rect width='760' height='190' fill='#c0c0c0'/>"
        "<rect x='1' y='1' width='758' height='188' fill='none' stroke='#808080' stroke-width='1'/>"
        "<rect x='3' y='3' width='754' height='22' fill='url(#win97bar)'/>"
        f"<text x='12' y='18' fill='#ffffff' font-family='Tahoma, Arial, sans-serif' font-size='10' font-weight='bold'>{esc(title)}</text>"
        "<line x1='231' y1='34' x2='231' y2='180' stroke='#808080' stroke-width='1'/>"
        "<line x1='232' y1='34' x2='232' y2='180' stroke='#ffffff' stroke-width='1'/>"
        "<line x1='485' y1='34' x2='485' y2='180' stroke='#808080' stroke-width='1'/>"
        "<line x1='486' y1='34' x2='486' y2='180' stroke='#ffffff' stroke-width='1'/>"
        + "".join(kpi_svg)
        + vis_svg
        + f"<text x='242' y='45' fill='#000080' font-family='Tahoma, Arial, sans-serif' font-size='9.5' font-weight='bold'>{esc(lbl_lang_sec)}</text>"
        + "".join(lang_rows)
        + f"<text x='496' y='45' fill='#000080' font-family='Tahoma, Arial, sans-serif' font-size='9.5' font-weight='bold'>{esc(lbl_disc_sec)}</text>"
        + "".join(disc_rows)
        + "</svg>"
    )


def generate_graphics() -> None:
    print("=" * 68)
    print(" GENERADOR DE GRÁFICOS VECTORIALES SVG (PROYECTO + GLOBAL)")
    print("=" * 68)

    if not PROJECTS_PATH.exists():
        raise FileNotFoundError(f"No existe {PROJECTS_PATH}. Ejecuta primero sync_projects.py.")

    doc = json.loads(PROJECTS_PATH.read_text(encoding="utf-8"))
    projects = doc.get("projects") or []

    svg_count = 0
    for proj in projects:
        if proj.get("category") == "software":
            proj["image_svg_badge"] = build_project_svg(proj)
            svg_count += 1
        elif not proj.get("image_svg_badge"):
            proj["image_svg_badge"] = build_project_svg(proj)
            svg_count += 1

    PROJECTS_PATH.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    stats = compute_analytics(projects)
    analytics_doc = {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "stats": stats,
        "es": {
            "stats": stats,
            "svg_light": render_global_analytics_svg(stats, lang="es", theme="light"),
            "svg_dark": render_global_analytics_svg(stats, lang="es", theme="dark"),
            "svg_win97": render_win97_analytics_svg(stats, lang="es"),
        },
        "en": {
            "stats": stats,
            "svg_light": render_global_analytics_svg(stats, lang="en", theme="light"),
            "svg_dark": render_global_analytics_svg(stats, lang="en", theme="dark"),
            "svg_win97": render_win97_analytics_svg(stats, lang="en"),
        },
    }
    ANALYTICS_PATH.write_text(json.dumps(analytics_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"  [OK] SVGs de proyecto generados/actualizados : {svg_count}")
    print(f"  [OK] Panel analítico global guardado en      : data/analytics.json")
    print(
        f"  [STATS] Total: {stats['total']} | Públicos: {stats['public_count']} | "
        f"Privados: {stats['private_count']} | Activos: {stats['active_count']}"
    )
    print("=" * 68)


if __name__ == "__main__":
    generate_graphics()
