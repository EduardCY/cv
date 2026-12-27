/**
 * @fileoverview Motor bilingüe (ES/EN) y Gestor de Ventanas para Windows 97 Edition.
 * Consume window.CV_DATA (bundle.js) + window.CV_I18N (i18n_core.js).
 * Soporta filtrado por dominio técnico y visibilidad (público/privado),
 * panel analítico SVG global, redimensionamiento 8D y auto-snapping.
 */

let highestZIndex = 20;
let currentFilter = 'all';
let currentVisibility = 'all';
let currentLang = window.CV_I18N ? window.CV_I18N.getLang('es') : 'es';
let allSoftwareProjects = [];
let allCertifications = [];
const windowStates = {};
let pendingSnapAction = null;

const WIN97_I18N = {
    es: {
        page_title: 'Eduard Criollo Yule — Portafolio Windows 97 (ES)',
        icon_pc: 'Mi PC',
        icon_projects: 'Mis Proyectos',
        icon_certs: 'Certificados.mdb',
        icon_viewer: 'Visor Multimedia',
        icon_ie: 'Internet Explorer',
        icon_cv: 'CV_Software.doc',
        icon_trash: 'Papelera',
        win_profile_title: 'Propiedades del Sistema — Eduard Criollo Yule',
        win_projects_title: 'Explorando — C:\\Eduard_Yule\\Proyectos_Software',
        win_certs_title: 'Certificaciones.mdb — Catálogo de Acreditaciones',
        win_viewer_title: 'Visor de Imágenes — Activos Optimizados',
        win_browser_title: 'Internet Explorer — Red Profesional',
        menu_file: 'Archivo',
        menu_view: 'Ver',
        menu_lang: 'Idioma (ES/EN)',
        menu_help: 'Ayuda',
        tab_general: 'General',
        tab_metrics: 'Métricas & Idiomas',
        tab_stack: 'Pila Técnica',
        tab_contact: 'Contacto & Redes',
        tab_arch: 'Arquitectura',
        tab_tech: 'Tecnologías',
        tab_banner: 'Banner (banner_1600.jpg)',
        tab_photo: 'Perfil (profile_512.jpg)',
        legend_summary: 'Resumen Ejecutivo',
        legend_sys: 'Sistema Operativo Profesional',
        legend_edu: 'Formación Académica',
        legend_accred: 'Acreditaciones & Métricas',
        legend_langs: 'Competencia Lingüística',
        legend_stack: 'Controladores & Tecnologías Instaladas',
        legend_contact: 'Comunicaciones & Enlaces Externos',
        btn_view_projects: 'Ver Proyectos ›',
        btn_open_cv: 'Abrir CV Web',
        btn_ok: 'Aceptar',
        btn_close: 'Cerrar',
        btn_analytics: 'Analítica',
        btn_layout: 'Organizar',
        status_ready: 'Sistema preparado • SSOT Bilingüe',
        status_readonly: 'Solo Lectura',
        flt_all: 'Todos',
        flt_ai: 'IA & ML',
        flt_fullstack: 'Full Stack',
        flt_backend: 'Backend',
        flt_devops: 'DevOps',
        flt_systems: 'Sistemas',
        flt_mobile: 'Mobile',
        lbl_visibility: 'Visibilidad:',
        vis_all: 'Todos',
        vis_public: '🌐 Públicos',
        vis_private: '🔒 Privados',
        lbl_address: 'Dirección:',
        tree_projects: 'Proyectos',
        tree_certs: 'Certificaciones',
        tree_media: 'Multimedia',
        certs_intro: 'Registros verificados. Doble clic en cualquier fila para abrir el PDF oficial redactado.',
        th_issuer: 'Institución',
        th_title: 'Acreditación / Título',
        th_date: 'Fecha / ID',
        th_verify: 'Verificación',
        ie_legend: 'Portales & Documentos de Software',
        ie_portal_t: 'Portal Principal',
        ie_portal_d: 'Centro de control y accesos rápidos.',
        ie_cv_t: 'CV Web (Completo & 2P)',
        ie_cv_d: 'Versión interactiva con PDFs < 1.5 MB.',
        ie_ats_t: 'Visor ATS (Texto Plano)',
        ie_ats_d: 'Formato estandarizado para ATS.',
        trash_legend: 'Elementos Depurados',
        start_btn: 'Inicio',
        start_wallpaper: 'Cambiar Fondo...',
        start_about: 'Acerca de...',
        start_shutdown: 'Salir al Portal...',
        ctx_cascade: 'Cascada',
        ctx_tile_h: 'Mosaico horizontal',
        ctx_tile_v: 'Mosaico vertical',
        ctx_autofit: 'Autoajustar',
        ctx_min_all: 'Minimizar todas',
        ctx_restore: 'Restaurar todas',
        card_props: 'Propiedades...',
        card_pub: '🌐 PÚBLICO',
        card_priv: '🔒 PRIVADO',
        card_active: 'Activo',
        card_archived: 'Archivado',
        card_github: 'GitHub',
        card_demo: 'Demo',
        card_request: 'Solicitar',
        empty_folder: '📂 Carpeta vacía — No hay proyectos para este filtro.',
        modal_prefix: 'Propiedades de:',
        modal_conf_legend: '🔒 Repositorio Privado / Confidencial',
        modal_desc_legend: 'Descripción Ejecutiva',
        modal_metrics_legend: 'Métricas',
        modal_arch_legend: 'Aspectos Clave de Arquitectura',
        modal_note_legend: 'Nota Técnica',
        modal_stack_legend: 'Pila Técnica & Dependencias',
        modal_links_gh_priv: 'GitHub (Privado)',
        modal_req_access: '✉ Solicitar Demo',
        certs_total: (n) => `Total registros: ${n}`,
        objs_status: (n) => `${n} proyecto(s) mostrados`,
        vis_summary: (p, pr) => `${p} públicos • ${pr} privados`,
        about_text: 'Windows 97 Professional — Portafolio de Eduard Criollo Yule\n\n• Full Stack Developer & AI Specialist\n• Inglés C1 CEFR (Oxford 93/120)\n• Proyectos sincronizados automáticamente desde GitHub API (públicos y privados)',
        shutdown_text: '¿Desea salir de Windows 97 y regresar al Portal Principal?',
    },
    en: {
        page_title: 'Eduard Criollo Yule — Windows 97 Portfolio (EN)',
        icon_pc: 'My Computer',
        icon_projects: 'My Projects',
        icon_certs: 'Certs.mdb',
        icon_viewer: 'Media Viewer',
        icon_ie: 'Internet Explorer',
        icon_cv: 'CV_Software.doc',
        icon_trash: 'Recycle Bin',
        win_profile_title: 'System Properties — Eduard Criollo Yule',
        win_projects_title: 'Exploring — C:\\Eduard_Yule\\Software_Projects',
        win_certs_title: 'Certifications.mdb — Accredited Records',
        win_viewer_title: 'Image Viewer — Optimized Assets',
        win_browser_title: 'Internet Explorer — Professional Network',
        menu_file: 'File',
        menu_view: 'View',
        menu_lang: 'Language (ES/EN)',
        menu_help: 'Help',
        tab_general: 'General',
        tab_metrics: 'Metrics & Languages',
        tab_stack: 'Tech Stack',
        tab_contact: 'Contact & Links',
        tab_arch: 'Architecture',
        tab_tech: 'Technologies',
        tab_banner: 'Banner (banner_1600.jpg)',
        tab_photo: 'Profile (profile_512.jpg)',
        legend_summary: 'Executive Summary',
        legend_sys: 'Professional Operating System',
        legend_edu: 'Formal Education',
        legend_accred: 'Accreditations & Metrics',
        legend_langs: 'Language Proficiency',
        legend_stack: 'Installed Drivers & Tech Stack',
        legend_contact: 'Communications & External Links',
        btn_view_projects: 'View Projects ›',
        btn_open_cv: 'Open Web CV',
        btn_ok: 'OK',
        btn_close: 'Close',
        btn_analytics: 'Analytics',
        btn_layout: 'Arrange',
        status_ready: 'System ready • Bilingual SSOT',
        status_readonly: 'Read Only',
        flt_all: 'All',
        flt_ai: 'AI & ML',
        flt_fullstack: 'Full Stack',
        flt_backend: 'Backend',
        flt_devops: 'DevOps',
        flt_systems: 'Systems',
        flt_mobile: 'Mobile',
        lbl_visibility: 'Visibility:',
        vis_all: 'All',
        vis_public: '🌐 Public',
        vis_private: '🔒 Private',
        lbl_address: 'Address:',
        tree_projects: 'Projects',
        tree_certs: 'Certifications',
        tree_media: 'Media',
        certs_intro: 'Verified credentials. Double-click any row to open the redacted official PDF.',
        th_issuer: 'Issuer',
        th_title: 'Credential / Title',
        th_date: 'Date / ID',
        th_verify: 'Verification',
        ie_legend: 'Software Portals & Documents',
        ie_portal_t: 'Main Portal',
        ie_portal_d: 'Executive control center and quick links.',
        ie_cv_t: 'Web CV (Full & 2P)',
        ie_cv_d: 'Interactive résumé with PDFs < 1.5 MB.',
        ie_ats_t: 'ATS Viewer (Plain Text)',
        ie_ats_d: 'Standardized parser-friendly format.',
        trash_legend: 'Cleaned Items',
        start_btn: 'Start',
        start_wallpaper: 'Change Wallpaper...',
        start_about: 'About...',
        start_shutdown: 'Return to Portal...',
        ctx_cascade: 'Cascade',
        ctx_tile_h: 'Tile Horizontally',
        ctx_tile_v: 'Tile Vertically',
        ctx_autofit: 'Auto-fit Window',
        ctx_min_all: 'Minimize All',
        ctx_restore: 'Restore All',
        card_props: 'Properties...',
        card_pub: '🌐 PUBLIC',
        card_priv: '🔒 PRIVATE',
        card_active: 'Active',
        card_archived: 'Archived',
        card_github: 'GitHub',
        card_demo: 'Demo',
        card_request: 'Request',
        empty_folder: '📂 Empty folder — No projects match this filter.',
        modal_prefix: 'Properties of:',
        modal_conf_legend: '🔒 Private / Confidential Repository',
        modal_desc_legend: 'Executive Description',
        modal_metrics_legend: 'Metrics',
        modal_arch_legend: 'Key Architecture Highlights',
        modal_note_legend: 'Technical Note',
        modal_stack_legend: 'Tech Stack & Dependencies',
        modal_links_gh_priv: 'GitHub (Private)',
        modal_req_access: '✉ Request Demo',
        certs_total: (n) => `Total records: ${n}`,
        objs_status: (n) => `${n} project(s) shown`,
        vis_summary: (p, pr) => `${p} public • ${pr} private`,
        about_text: 'Windows 97 Professional — Eduard Criollo Yule Portfolio\n\n• Full Stack Developer & AI Specialist\n• C1 CEFR English (Oxford 93/120)\n• Projects auto-synced from GitHub API (public & private)',
        shutdown_text: 'Exit Windows 97 and return to the Main Portal?',
    },
};

function t(key) {
    const dict = WIN97_I18N[currentLang] || WIN97_I18N.es;
    return dict[key] !== undefined ? dict[key] : key;
}

function esc(v) {
    return window.CV_I18N ? window.CV_I18N.escapeHtml(v) : String(v == null ? '' : v);
}

document.addEventListener('DOMContentLoaded', () => {
    initClock();
    initDraggableWindows();
    initResizableWindows();
    initWindowSnappingAndLayouts();
    initDesktopIcons();
    initClickOutside();
    applyWin97Language(currentLang);
});

function setWin97Language(lang) {
    currentLang = window.CV_I18N ? window.CV_I18N.setLang(lang) : (lang === 'en' ? 'en' : 'es');
    applyWin97Language(currentLang);
}

function toggleWin97Language() {
    setWin97Language(currentLang === 'es' ? 'en' : 'es');
}

function applyWin97Language(lang) {
    currentLang = lang === 'en' ? 'en' : 'es';
    document.documentElement.lang = currentLang;
    document.title = t('page_title');

    document.querySelectorAll('[data-i18n]').forEach((el) => {
        const key = el.getAttribute('data-i18n');
        const val = t(key);
        if (typeof val === 'string') el.textContent = val;
    });

    const trayBtn = document.getElementById('trayLangBtn');
    if (trayBtn) trayBtn.textContent = currentLang.toUpperCase();

    const cvLink = document.getElementById('ieCvLink');
    const atsLink = document.getElementById('ieAtsLink');
    if (cvLink) cvLink.setAttribute('data-base-href', currentLang === 'en' ? '../../cv_web/cv_software_en.html' : '../../cv_web/cv_software.html');
    if (atsLink) atsLink.setAttribute('data-base-href', currentLang === 'en' ? '../../cv_plain_text/viewer_en.html' : '../../cv_plain_text/viewer.html');

    if (window.CV_I18N) {
        window.CV_I18N.syncSegmentedButtons(currentLang);
        window.CV_I18N.syncLinks(currentLang);
    }

    loadSystemData();
}

function goToCvWeb() {
    const file = currentLang === 'en' ? 'cv_software_en.html' : 'cv_software.html';
    window.location.href = `../../cv_web/${file}?lang=${currentLang}`;
}

function goToPortal() {
    window.location.href = `../../../index.html?lang=${currentLang}`;
}

function loadSystemData() {
    const ds = window.CV_I18N ? window.CV_I18N.getDataset(currentLang) : (window.CV_DATA || {});
    allSoftwareProjects = (ds.projects || []).filter((p) => p.category === 'software');
    allCertifications = (ds.certifications || []).filter((c) => (c.track || []).includes('software') || (c.track || []).includes('both'));

    renderProfileWindow(ds.profile_software || {});
    renderAnalyticsBar(ds.analytics || {});
    applyFilters();
    renderCertificationsTable(allCertifications);
}

function renderProfileWindow(prof) {
    const p = prof.personal || {};
    const sysInfo = document.getElementById('profileSysInfo');
    if (sysInfo) {
        const eduHtml = (prof.education || []).slice(0, 2).map((e) =>
            `<p class="sys-detail"><strong>${esc(e.degree)}:</strong> ${esc(e.institution)} (${esc(e.period)})</p>`
        ).join('');
        sysInfo.innerHTML = `
            <fieldset class="win97-groupbox">
                <legend>${esc(t('legend_sys'))}</legend>
                <p class="sys-strong">${esc(p.name || 'Eduard Criollo Yule')}</p>
                <p class="sys-detail">${esc(p.headline || '')}</p>
                <p class="sys-detail">${esc(p.location || '')}</p>
            </fieldset>
            <fieldset class="win97-groupbox" style="margin-top:8px;">
                <legend>${esc(t('legend_edu'))}</legend>
                ${eduHtml}
            </fieldset>`;
    }

    const sumEl = document.getElementById('sysSummaryText');
    if (sumEl && p.summary_hook) {
        sumEl.textContent = p.summary_hook.split(/\r?\n\r?\n/)[0];
    }

    const metricsTab = document.getElementById('metricsTab');
    if (metricsTab) {
        metricsTab.innerHTML = `
            <fieldset class="win97-groupbox">
                <legend>${esc(t('legend_accred'))}</legend>
                <div class="metrics-sys-list">
                    ${(prof.metrics || []).map((m) => `
                        <div class="metric-row">
                            <span class="m-icon">🏆</span>
                            <div class="m-text"><strong>${esc(m.title)} — ${esc(m.score)}</strong><p>${esc(m.breakdown || m.level || '')}</p></div>
                        </div>`).join('')}
                </div>
            </fieldset>
            <fieldset class="win97-groupbox" style="margin-top:10px;">
                <legend>${esc(t('legend_langs'))}</legend>
                ${(prof.languages || []).map((l) => `<p class="sys-detail"><strong>${esc(l.language)}:</strong> ${esc(l.level)} ${l.certification ? '— ' + esc(l.certification) : ''}</p>`).join('')}
            </fieldset>`;
    }

    const hwTab = document.getElementById('hardwareTab');
    if (hwTab) {
        hwTab.innerHTML = `
            <fieldset class="win97-groupbox">
                <legend>${esc(t('legend_stack'))}</legend>
                <div class="tech-tree">
                    ${Object.values(prof.skills_matrix || {}).map((g) => `
                        <div class="tree-node"><span class="tree-bullet">📁</span> <strong>${esc(g.category)}:</strong> <span class="tree-val">${esc((g.skills || []).join(', '))}</span></div>`).join('')}
                </div>
            </fieldset>`;
    }

    const cTab = document.getElementById('contactTab');
    if (cTab) {
        const c = p.contact || {};
        cTab.innerHTML = `
            <fieldset class="win97-groupbox">
                <legend>${esc(t('legend_contact'))}</legend>
                <div class="social-sys-buttons">
                    <a href="${esc(c.linkedin || '#')}" target="_blank" rel="noopener noreferrer" class="win97-btn social-link">💼 LinkedIn</a>
                    <a href="${esc(c.github || '#')}" target="_blank" rel="noopener noreferrer" class="win97-btn social-link">🐙 GitHub</a>
                    <a href="${esc(c.platzi || '#')}" target="_blank" rel="noopener noreferrer" class="win97-btn social-link">🟢 Platzi</a>
                    <a href="mailto:${esc(c.email || 'eduardcriolloyule2004@gmail.com')}" class="win97-btn social-link">✉️ Email</a>
                </div>
            </fieldset>`;
    }
}

function renderAnalyticsBar(analytics) {
    const wrap = document.getElementById('explorerAnalyticsWrap');
    if (!wrap) return;
    wrap.innerHTML = analytics.svg_win97 || analytics.svg_light || '';
}

function toggleAnalyticsBar() {
    const wrap = document.getElementById('explorerAnalyticsWrap');
    const btn = document.getElementById('btnToggleAnalytics');
    if (!wrap) return;
    const collapsed = wrap.classList.toggle('is-collapsed');
    if (btn) btn.classList.toggle('active', !collapsed);
}

function applyFilters() {
    const pubTotal = allSoftwareProjects.filter((p) => !p.is_private).length;
    const privTotal = allSoftwareProjects.filter((p) => p.is_private).length;
    const visLbl = document.getElementById('visSummaryLabel');
    if (visLbl) visLbl.textContent = t('vis_summary')(pubTotal, privTotal);

    let filtered = allSoftwareProjects.slice();
    if (currentFilter !== 'all') {
        filtered = filtered.filter((p) => (p.domain_tags || []).includes(currentFilter));
    }
    if (currentVisibility === 'public') {
        filtered = filtered.filter((p) => !p.is_private);
    } else if (currentVisibility === 'private') {
        filtered = filtered.filter((p) => p.is_private);
    }

    const address = document.getElementById('addressInput');
    if (address) {
        const suffix = currentFilter === 'all' ? '' : `\\${currentFilter.toUpperCase()}`;
        const vSuffix = currentVisibility === 'all' ? '' : ` [${currentVisibility.toUpperCase()}]`;
        address.textContent = `C:\\Eduard_Yule\\${currentLang === 'en' ? 'Software_Projects' : 'Proyectos_Software'}${suffix}${vSuffix}`;
    }

    renderProjects(filtered);
}

function filterProjects(category) {
    currentFilter = category;
    const btnMap = {
        all: 'btnFilterAll', ai: 'btnFilterAI', fullstack: 'btnFilterFullstack',
        backend: 'btnFilterBackend', devops: 'btnFilterDevops', systems: 'btnFilterSystems', mobile: 'btnFilterMobile',
    };
    Object.values(btnMap).forEach((id) => { const el = document.getElementById(id); if (el) el.classList.remove('active'); });
    const active = document.getElementById(btnMap[category]);
    if (active) active.classList.add('active');
    applyFilters();
}

function filterVisibility(vis) {
    currentVisibility = vis;
    const map = { all: 'visAllBtn', public: 'visPubBtn', private: 'visPrivBtn' };
    Object.values(map).forEach((id) => { const el = document.getElementById(id); if (el) el.classList.remove('active'); });
    const active = document.getElementById(map[vis]);
    if (active) active.classList.add('active');
    applyFilters();
}

function renderProjects(projects) {
    const container = document.getElementById('projectsContainer');
    const statusCell = document.getElementById('projectsCountStatus');
    if (!container) return;

    if (statusCell) statusCell.textContent = t('objs_status')(projects.length);

    if (!projects.length) {
        container.innerHTML = `<div style="grid-column:1/-1; text-align:center; padding:30px; color:#666;">${esc(t('empty_folder'))}</div>`;
        return;
    }

    container.innerHTML = projects.map((p) => {
        const links = p.links || {};
        const badgeCls = p.is_private ? 'project-card-badge-priv' : 'project-card-badge-pub';
        const badgeTxt = p.is_private ? t('card_priv') : t('card_pub');
        const stTxt = p.status === 'active' ? t('card_active') : t('card_archived');

        return `
        <article class="win97-project-card" data-project-id="${esc(p.id)}">
            <div>
                <div class="project-card-header">
                    <span class="${badgeCls}">${badgeTxt}</span>
                    <span>${esc(stTxt)} • ${esc(p.date || '2026')}</span>
                </div>
                ${p.image_svg_badge ? `<div class="project-preview-wrap">${p.image_svg_badge}</div>` : ''}
                <h3 class="project-card-title">${esc(p.title)}</h3>
                <p class="project-card-desc">${esc(p.summary_executive || p.description || p.tagline)}</p>
                <div class="project-card-chips">
                    ${(p.tech_stack || []).slice(0, 4).map((tech) => `<span class="win97-chip">${esc(tech)}</span>`).join('')}
                </div>
            </div>
            <div class="project-card-actions">
                <button class="win97-btn default-btn" onclick="openProjectProperties('${esc(p.id)}')">${esc(t('card_props'))}</button>
                ${links.github ? `<a href="${esc(links.github)}" target="_blank" rel="noopener noreferrer" class="win97-btn" style="text-decoration:none;" title="${p.is_private ? 'Private GitHub repository' : 'Public GitHub repository'}">${esc(t('card_github'))}</a>` : ''}
                ${links.demo ? `<a href="${esc(links.demo)}" target="_blank" rel="noopener noreferrer" class="win97-btn" style="text-decoration:none;">↗ ${esc(t('card_demo'))}</a>` : ''}
                ${p.is_private && links.contact ? `<a href="${esc(links.contact)}" class="win97-btn" style="text-decoration:none;">✉ ${esc(t('card_request'))}</a>` : ''}
            </div>
        </article>`;
    }).join('');
}

function renderCertificationsTable(certs) {
    const tbody = document.getElementById('certsTableBody');
    const status = document.getElementById('certsStatusCell');
    if (!tbody) return;
    if (status) status.textContent = t('certs_total')(certs.length);
    if (!certs.length) { tbody.innerHTML = '<tr><td colspan="4" style="text-align:center;">—</td></tr>'; return; }

    tbody.innerHTML = certs.map((c) => {
        const pdfLink = c.pdf_archive_path
            ? `<a href="../../../${esc(c.pdf_archive_path)}" target="_blank" rel="noopener noreferrer" class="win97-table-link" style="color:#000080; font-weight:bold; margin-right:6px;">📄 PDF</a>` : '';
        const verifyLink = c.credential_url
            ? `<a href="${esc(c.credential_url)}" target="_blank" rel="noopener noreferrer" class="win97-table-link">🔗 Online</a>` : '';
        const dbl = c.pdf_archive_path ? `ondblclick="window.open('../../../${esc(c.pdf_archive_path)}', '_blank')"` : '';
        return `<tr ${dbl} style="cursor:pointer;">
            <td><strong>${esc(c.institution)}</strong></td>
            <td>${esc(c.title)}</td>
            <td style="font-family:var(--win-font-mono); font-size:10px;">${esc(c.issue_date || '')} ${c.score ? `(${esc(c.score)})` : ''}</td>
            <td>${pdfLink}${verifyLink || (!pdfLink ? '—' : '')}</td>
        </tr>`;
    }).join('');
}

function openProjectProperties(projectId) {
    const project = allSoftwareProjects.find((p) => p.id === projectId);
    if (!project) return;
    const modal = document.getElementById('projectModal');
    const content = document.getElementById('modalContentArea');
    const titlebar = document.getElementById('modalTitlebarText');
    const githubBtn = document.getElementById('modalGithubBtn');
    const demoBtn = document.getElementById('modalDemoBtn');
    const reqBtn = document.getElementById('modalRequestBtn');

    if (titlebar) titlebar.textContent = `${t('modal_prefix')} ${project.title}`;
    const links = project.links || {};
    if (githubBtn) {
        if (links.github) { githubBtn.href = links.github; githubBtn.textContent = project.is_private ? t('modal_links_gh_priv') : 'GitHub'; githubBtn.style.display = 'inline-flex'; }
        else githubBtn.style.display = 'none';
    }
    if (demoBtn) {
        if (links.demo) { demoBtn.href = links.demo; demoBtn.textContent = `↗ ${t('card_demo')}`; demoBtn.style.display = 'inline-flex'; }
        else demoBtn.style.display = 'none';
    }
    if (reqBtn) {
        if (project.is_private && links.contact) { reqBtn.href = links.contact; reqBtn.textContent = t('modal_req_access'); reqBtn.style.display = 'inline-flex'; }
        else reqBtn.style.display = 'none';
    }

    if (content) {
        content.innerHTML = `
            <div class="tab-pane active" id="modGeneral">
                <div style="display:flex; gap:10px; margin-bottom:8px; align-items:center;">
                    <span style="font-size:28px;">${project.is_private ? '🔒' : '💾'}</span>
                    <div>
                        <h3 style="color:var(--win-navy); font-size:13px; font-weight:bold;">${esc(project.title)}</h3>
                        <p style="color:#555; font-size:10px;">${esc(project.sub_category || '')} • ${esc(project.date || '2026')} • ${project.is_private ? t('card_priv') : t('card_pub')}</p>
                    </div>
                </div>
                ${project.is_private ? `<fieldset class="win97-groupbox" style="margin-bottom:8px;"><legend style="color:#92400e;">${esc(t('modal_conf_legend'))}</legend><p style="font-size:11px; color:#78350f;">${esc(project.access_note || '')}</p></fieldset>` : ''}
                ${project.image_svg_badge ? `<div style="background:#090d14; border:1px solid var(--win-gray-dark); margin-bottom:8px; overflow:hidden;">${project.image_svg_badge}</div>` : ''}
                <fieldset class="win97-groupbox"><legend>${esc(t('modal_desc_legend'))}</legend><p style="line-height:1.4; font-size:11px;">${esc(project.description || project.summary_executive || '')}</p></fieldset>
                ${project.metrics ? `<fieldset class="win97-groupbox" style="margin-top:6px;"><legend>${esc(t('modal_metrics_legend'))}</legend><p style="font-weight:bold; color:#000080;">${esc(project.metrics)}</p></fieldset>` : ''}
            </div>
            <div class="tab-pane" id="modArch">
                <fieldset class="win97-groupbox"><legend>${esc(t('modal_arch_legend'))}</legend><ul style="padding-left:18px; line-height:1.6; font-size:11px;">${(project.highlights || []).map((h) => `<li>${esc(h)}</li>`).join('')}</ul></fieldset>
                ${project.architecture_details ? `<fieldset class="win97-groupbox" style="margin-top:8px;"><legend>${esc(t('modal_note_legend'))}</legend><p style="font-family:var(--win-font-mono); font-size:10px; color:#003366;">${esc(project.architecture_details)}</p></fieldset>` : ''}
            </div>
            <div class="tab-pane" id="modTech">
                <fieldset class="win97-groupbox"><legend>${esc(t('modal_stack_legend'))}</legend><div style="display:flex; flex-wrap:wrap; gap:4px;">${(project.tech_stack || []).map((s) => `<span class="win97-chip" style="padding:3px 6px;">📦 ${esc(s)}</span>`).join('')}</div></fieldset>
            </div>`;
    }
    if (modal) modal.classList.add('active');
}

function closeProjectModal() { const m = document.getElementById('projectModal'); if (m) m.classList.remove('active'); }
function closeModalOnBackdrop(e) { if (e.target.id === 'projectModal') closeProjectModal(); }

function switchModalTab(paneId, btn) {
    const c = btn.closest('.modal-window'); if (!c) return;
    c.querySelectorAll('.tab-button').forEach((b) => b.classList.remove('active'));
    btn.classList.add('active');
    c.querySelectorAll('.tab-pane').forEach((p) => p.classList.remove('active'));
    const target = c.querySelector(`#${paneId}`); if (target) target.classList.add('active');
}

function switchProfileTab(paneId, btn) {
    const win = document.getElementById('winProfile'); if (!win) return;
    win.querySelectorAll('.tab-button').forEach((b) => b.classList.remove('active'));
    btn.classList.add('active');
    win.querySelectorAll('.tab-pane').forEach((p) => p.classList.remove('active'));
    const target = document.getElementById(paneId); if (target) target.classList.add('active');
}

function switchViewerTab(displayId, btn) {
    const win = document.getElementById('winViewer'); if (!win) return;
    win.querySelectorAll('.tab-button').forEach((b) => b.classList.remove('active'));
    btn.classList.add('active');
    document.getElementById('viewBanner').style.display = displayId === 'viewBanner' ? 'block' : 'none';
    document.getElementById('viewPhoto').style.display = displayId === 'viewPhoto' ? 'block' : 'none';
}

function initClock() {
    const el = document.getElementById('systemClock'); if (!el) return;
    const upd = () => {
        const now = new Date();
        let h = now.getHours();
        const m = String(now.getMinutes()).padStart(2, '0');
        const ap = h >= 12 ? 'PM' : 'AM';
        h = h % 12 || 12;
        el.textContent = `${h}:${m} ${ap}`;
    };
    upd(); setInterval(upd, 1000);
}

function openWindow(winId) {
    const win = document.getElementById(winId);
    const tab = document.getElementById(`tab-${winId}`);
    if (!win) return;
    win.classList.remove('hidden-window', 'minimized');
    win.style.removeProperty('display');
    win.style.display = 'flex';
    if (tab) { tab.classList.remove('hidden-tab'); tab.classList.add('active'); }
    bringToFront(winId);
    if (window.innerWidth <= 768) {
        win.style.top = '0px'; win.style.left = '0px'; win.style.width = '100vw'; win.style.height = 'calc(100vh - var(--taskbar-height))';
    }
}

function closeWindow(winId) {
    const win = document.getElementById(winId);
    const tab = document.getElementById(`tab-${winId}`);
    if (win) { win.classList.remove('active', 'maximized'); win.classList.add('hidden-window'); win.style.setProperty('display', 'none', 'important'); }
    if (tab) { tab.classList.add('hidden-tab'); tab.classList.remove('active'); }
    const rem = Array.from(document.querySelectorAll('.win97-window')).filter((w) => w.id !== winId && w.style.display !== 'none' && !w.classList.contains('hidden-window') && !w.classList.contains('minimized'));
    if (rem.length) bringToFront(rem[rem.length - 1].id);
}

function minimizeWindow(winId) {
    const win = document.getElementById(winId);
    const tab = document.getElementById(`tab-${winId}`);
    if (win) { win.classList.remove('active'); win.classList.add('minimized'); win.style.setProperty('display', 'none', 'important'); }
    if (tab) tab.classList.remove('active');
}

function maximizeWindow(winId) {
    const win = document.getElementById(winId); if (!win) return;
    if (win.classList.contains('maximized')) {
        const st = windowStates[winId] || { top: '40px', left: '96px', width: '760px', height: '500px' };
        win.classList.remove('maximized');
        Object.assign(win.style, st);
    } else {
        windowStates[winId] = { top: win.style.top, left: win.style.left, width: win.style.width, height: win.style.height };
        win.classList.add('maximized');
        win.style.top = '0px'; win.style.left = '0px'; win.style.width = '100vw'; win.style.height = 'calc(100vh - var(--taskbar-height))';
    }
    bringToFront(winId);
}

function bringToFront(winId) {
    const win = document.getElementById(winId); if (!win) return;
    highestZIndex += 1; win.style.zIndex = highestZIndex;
    document.querySelectorAll('.win97-window').forEach((w) => w.classList.remove('active'));
    win.classList.add('active');
    document.querySelectorAll('.taskbar-tab').forEach((tb) => tb.classList.remove('active'));
    const tab = document.getElementById(`tab-${winId}`);
    if (tab) { tab.classList.remove('hidden-tab'); tab.classList.add('active'); }
}

function toggleWindowFromTaskbar(winId) {
    const win = document.getElementById(winId); if (!win) return;
    if (win.style.display === 'none' || win.classList.contains('minimized') || win.classList.contains('hidden-window')) openWindow(winId);
    else if (win.classList.contains('active')) minimizeWindow(winId);
    else bringToFront(winId);
}

function initDraggableWindows() {
    document.querySelectorAll('.win97-window').forEach((win) => {
        const handle = win.querySelector('[data-drag-handle]'); if (!handle) return;
        win.addEventListener('pointerdown', () => bringToFront(win.id));
        let drag = false, sx = 0, sy = 0, il = 0, it = 0;
        handle.addEventListener('pointerdown', (e) => {
            if (e.target.closest('.win97-btn-box') || window.innerWidth <= 768 || win.classList.contains('maximized')) return;
            drag = true; sx = e.clientX; sy = e.clientY;
            const r = win.getBoundingClientRect(); il = r.left; it = r.top;
            handle.setPointerCapture(e.pointerId); bringToFront(win.id);
        });
        handle.addEventListener('pointermove', (e) => {
            if (!drag) return;
            const desk = document.getElementById('desktop');
            const dw = desk.clientWidth, dh = desk.clientHeight;
            win.style.left = `${Math.max(0, Math.min(il + (e.clientX - sx), dw - 60))}px`;
            win.style.top = `${Math.max(0, Math.min(it + (e.clientY - sy), dh - 60))}px`;
            const ghost = document.getElementById('snapPreview');
            pendingSnapAction = null;
            if (e.clientY <= 18) { pendingSnapAction = { type: 'maximize', winId: win.id }; if (ghost) { Object.assign(ghost.style, { left: '2px', top: '2px', width: `${dw - 4}px`, height: `${dh - 4}px` }); ghost.classList.add('active'); } }
            else if (e.clientX <= 18) { pendingSnapAction = { type: 'left', winId: win.id }; if (ghost) { Object.assign(ghost.style, { left: '2px', top: '2px', width: `${Math.floor(dw / 2) - 4}px`, height: `${dh - 4}px` }); ghost.classList.add('active'); } }
            else if (e.clientX >= dw - 18) { pendingSnapAction = { type: 'right', winId: win.id }; if (ghost) { Object.assign(ghost.style, { left: `${Math.floor(dw / 2) + 2}px`, top: '2px', width: `${Math.floor(dw / 2) - 4}px`, height: `${dh - 4}px` }); ghost.classList.add('active'); } }
            else if (ghost) ghost.classList.remove('active');
        });
        const stop = (e) => {
            if (!drag) return; drag = false;
            try { handle.releasePointerCapture(e.pointerId); } catch (_) {}
            const ghost = document.getElementById('snapPreview'); if (ghost) ghost.classList.remove('active');
            if (pendingSnapAction && pendingSnapAction.winId === win.id) {
                const desk = document.getElementById('desktop'); const dw = desk.clientWidth, dh = desk.clientHeight;
                if (pendingSnapAction.type === 'maximize') maximizeWindow(win.id);
                else if (pendingSnapAction.type === 'left') { win.classList.remove('maximized'); Object.assign(win.style, { left: '2px', top: '2px', width: `${Math.floor(dw / 2) - 4}px`, height: `${dh - 4}px` }); }
                else if (pendingSnapAction.type === 'right') { win.classList.remove('maximized'); Object.assign(win.style, { left: `${Math.floor(dw / 2) + 2}px`, top: '2px', width: `${Math.floor(dw / 2) - 4}px`, height: `${dh - 4}px` }); }
                pendingSnapAction = null;
            }
        };
        handle.addEventListener('pointerup', stop);
        handle.addEventListener('pointercancel', stop);
    });
}

function initResizableWindows() {
    const dirs = ['t', 'b', 'l', 'r', 'tl', 'tr', 'bl', 'br'];
    document.querySelectorAll('.win97-window').forEach((win) => {
        if (win.querySelector('.win97-resizer')) return;
        dirs.forEach((dir) => {
            const rs = document.createElement('div');
            rs.className = `win97-resizer resizer-${dir}`;
            win.appendChild(rs);
            rs.addEventListener('pointerdown', (e) => {
                if (window.innerWidth <= 768 || win.classList.contains('maximized')) return;
                e.stopPropagation(); bringToFront(win.id);
                const r = win.getBoundingClientRect();
                const sx = e.clientX, sy = e.clientY, sw = r.width, sh = r.height, sl = r.left, st = r.top;
                rs.setPointerCapture(e.pointerId);
                const move = (m) => {
                    const dx = m.clientX - sx, dy = m.clientY - sy;
                    if (dir.includes('r')) win.style.width = `${Math.max(320, sw + dx)}px`;
                    if (dir.includes('l')) { const nw = Math.max(320, sw - dx); win.style.width = `${nw}px`; win.style.left = `${Math.max(0, sl + (sw - nw))}px`; }
                    if (dir.includes('b')) win.style.height = `${Math.max(220, sh + dy)}px`;
                    if (dir.includes('t')) { const nh = Math.max(220, sh - dy); win.style.height = `${nh}px`; win.style.top = `${Math.max(0, st + (sh - nh))}px`; }
                };
                const up = (u) => { try { rs.releasePointerCapture(u.pointerId); } catch (_) {} rs.removeEventListener('pointermove', move); rs.removeEventListener('pointerup', up); };
                rs.addEventListener('pointermove', move); rs.addEventListener('pointerup', up);
            });
        });
    });
}

function initDesktopIcons() {
    const icons = document.querySelectorAll('.desktop-icon');
    icons.forEach((icon) => {
        icon.addEventListener('click', () => {
            icons.forEach((i) => i.classList.remove('active-icon'));
            icon.classList.add('active-icon');
            if (window.innerWidth <= 768 && icon.dataset.window) openWindow(icon.dataset.window);
        });
        icon.addEventListener('dblclick', () => { if (icon.dataset.window) openWindow(icon.dataset.window); });
        icon.addEventListener('keydown', (e) => { if (e.key === 'Enter' && icon.dataset.window) openWindow(icon.dataset.window); });
    });
}

function toggleStartMenu() {
    document.getElementById('startMenu')?.classList.toggle('active');
    document.getElementById('startButton')?.classList.toggle('active');
}

function initClickOutside() {
    document.addEventListener('click', (e) => {
        const sm = document.getElementById('startMenu'), sb = document.getElementById('startButton');
        if (sm && sm.classList.contains('active') && !sm.contains(e.target) && !sb.contains(e.target)) {
            sm.classList.remove('active'); sb.classList.remove('active');
        }
        const cm = document.getElementById('taskbarContextMenu'), lb = document.getElementById('btnWindowLayouts');
        if (cm && cm.classList.contains('active') && !cm.contains(e.target) && (!lb || !lb.contains(e.target))) {
            cm.classList.remove('active'); lb?.classList.remove('active');
        }
    });
}

function initWindowSnappingAndLayouts() {
    document.querySelectorAll('.win97-titlebar').forEach((tb) => {
        tb.addEventListener('dblclick', (e) => {
            if (e.target.closest('.win97-btn-box')) return;
            const win = tb.closest('.win97-window'); if (win) maximizeWindow(win.id);
        });
    });
}

function toggleTaskbarContextMenu(e) {
    e.stopPropagation();
    const cm = document.getElementById('taskbarContextMenu'), btn = document.getElementById('btnWindowLayouts');
    if (!cm) return;
    if (cm.classList.contains('active')) { cm.classList.remove('active'); btn?.classList.remove('active'); }
    else {
        const r = btn.getBoundingClientRect();
        cm.style.left = `${Math.max(5, Math.min(r.left, window.innerWidth - 210))}px`;
        cm.style.top = `${Math.max(5, r.top - 180)}px`;
        cm.classList.add('active'); btn?.classList.add('active');
    }
}

function getVisibleWindows() {
    return Array.from(document.querySelectorAll('.win97-window')).filter((w) => w.style.display !== 'none' && !w.classList.contains('minimized'));
}

function cascadeWindows() {
    document.getElementById('taskbarContextMenu')?.classList.remove('active');
    const desk = document.getElementById('desktop'), dw = desk.clientWidth, dh = desk.clientHeight;
    let wins = getVisibleWindows(); if (!wins.length) { openWindow('winProfile'); openWindow('winProjects'); wins = getVisibleWindows(); }
    wins.forEach((w, i) => { w.classList.remove('maximized'); Object.assign(w.style, { left: `${24 + i * 26}px`, top: `${20 + i * 26}px`, width: `${Math.min(720, dw - 80)}px`, height: `${Math.min(500, dh - 60)}px` }); bringToFront(w.id); });
}
function tileWindowsHorizontally() {
    document.getElementById('taskbarContextMenu')?.classList.remove('active');
    const desk = document.getElementById('desktop'), dw = desk.clientWidth, dh = desk.clientHeight;
    const wins = getVisibleWindows(); if (!wins.length) return;
    const rh = Math.floor(dh / wins.length);
    wins.forEach((w, i) => { w.classList.remove('maximized'); Object.assign(w.style, { left: '4px', top: `${i * rh + 2}px`, width: `${dw - 8}px`, height: `${rh - 4}px` }); });
}
function tileWindowsVertically() {
    document.getElementById('taskbarContextMenu')?.classList.remove('active');
    const desk = document.getElementById('desktop'), dw = desk.clientWidth, dh = desk.clientHeight;
    const wins = getVisibleWindows(); if (!wins.length) return;
    const cw = Math.floor(dw / wins.length);
    wins.forEach((w, i) => { w.classList.remove('maximized'); Object.assign(w.style, { left: `${i * cw + 2}px`, top: '4px', width: `${cw - 4}px`, height: `${dh - 8}px` }); });
}
function autoFitActiveWindow() {
    document.getElementById('taskbarContextMenu')?.classList.remove('active');
    const w = document.querySelector('.win97-window.active') || getVisibleWindows()[0]; if (!w) return;
    const desk = document.getElementById('desktop'), ow = Math.min(880, Math.floor(desk.clientWidth * 0.82)), oh = Math.min(580, Math.floor(desk.clientHeight * 0.8));
    w.classList.remove('maximized');
    Object.assign(w.style, { width: `${ow}px`, height: `${oh}px`, left: `${Math.floor((desk.clientWidth - ow) / 2)}px`, top: `${Math.floor((desk.clientHeight - oh) / 2)}px` });
}
function minimizeAllWindows() { document.getElementById('taskbarContextMenu')?.classList.remove('active'); getVisibleWindows().forEach((w) => minimizeWindow(w.id)); }
function restoreAllWindows() { document.getElementById('taskbarContextMenu')?.classList.remove('active'); document.querySelectorAll('.taskbar-tab:not(.hidden-tab)').forEach((tb) => openWindow(tb.id.replace('tab-', ''))); }
function toggleDesktopWallpaper() {
    const themes = ['theme-classic-teal', 'theme-clouds', 'theme-slate', 'theme-matrix'];
    const cur = themes.find((x) => document.body.classList.contains(x)) || themes[0];
    document.body.classList.remove(...themes);
    document.body.classList.add(themes[(themes.indexOf(cur) + 1) % themes.length]);
}
function showAboutDialog() { alert(t('about_text')); }
function showShutdownDialog() { if (confirm(t('shutdown_text'))) goToPortal(); }
