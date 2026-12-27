/**
 * @fileoverview Renderizador compartido bilingüe (ES / EN) y dual (Completo / Ejecutivo 2P)
 * para cv_software.html y cv_software_en.html.
 * Consume window.CV_DATA (bundle.js) + window.CV_I18N (i18n_core.js).
 */
(function () {
    'use strict';

    const defaultLang = document.body.getAttribute('data-default-lang') || 'es';
    const params = new URLSearchParams(window.location.search);
    let currentLang = window.CV_I18N.getLang(defaultLang);
    let currentMode = params.get('mode') === 'compact' ? 'compact' : 'full';
    let currentCerts = [];

    const UI_TEXT = {
        es: {
            pageTitleFull: 'CV Profesional Completo — Eduard Criollo Yule | Full Stack & AI',
            pageTitleCompact: 'CV Ejecutivo (2 Páginas) — Eduard Criollo Yule | Full Stack & AI',
            btnHome: 'Portal',
            modeFull: 'Completo',
            modeCompact: '2 Páginas',
            btnDownloadPdf: 'Descargar PDF',
            btnPrint: 'Imprimir',
            btnThemeDark: 'Oscuro',
            btnThemeLight: 'Claro',
            btnNavWin97: 'Portafolio Win97',
            btnNavAts: 'ATS',
            secContact: 'Redes & Contacto',
            secMetrics: 'Acreditaciones',
            secSkills: 'Competencias',
            secLanguages: 'Idiomas',
            secProfile: 'Perfil Profesional',
            secEducation: 'Formación Académica',
            secExperience: 'Experiencia & Soporte Técnico',
            secAnalytics: 'Panorama del Portafolio',
            secProjectsFull: 'Portafolio Completo de Proyectos',
            secProjectsCompact: 'Proyectos Destacados',
            secCertsFull: 'Certificaciones Profesionales',
            secCertsCompact: 'Certificaciones Clave',
            badgePublic: 'Público',
            badgePrivate: 'Privado',
            statusActive: 'Activo',
            statusArchived: 'Archivado',
            linkGithub: 'GitHub',
            linkGithubPrivate: 'GitHub (Privado)',
            linkDemo: 'Demo en vivo',
            linkRequest: 'Solicitar acceso',
            moreProjectsCompact: (extra, total) =>
                `Mostrando los proyectos más representativos. +${extra} proyectos adicionales (${total} en total, públicos y privados) con diagramas de arquitectura en el portafolio interactivo:`,
            moreCertsCompact: (total) =>
                `Catálogo completo de ${total} certificaciones verificables disponible en el CV Web y Portafolio.`,
            openPortfolio: 'Abrir Portafolio / CV Completo',
            certInspectBtn: 'Inspeccionar',
            certPdfBtn: 'PDF',
            certVerifyBtn: 'Verificar',
            certAccredited: 'Acreditado',
            certVerified: 'Verificado',
            modalIssuer: 'Institución Emisora',
            modalDate: 'Fecha de Emisión',
            modalCode: 'Código / Credencial ID',
            modalScore: 'Calificación / Puntaje',
            modalSkills: 'Competencias Acreditadas',
            modalPreview: 'Vista Previa del Documento Oficial',
            modalNoPdf: 'El visor integrado no está disponible. Abra el PDF con el botón inferior.',
            modalOpenPdf: 'Abrir PDF Oficial',
            modalVerifyOnline: 'Verificar Online',
        },
        en: {
            pageTitleFull: 'Full Professional CV — Eduard Criollo Yule | Full Stack & AI',
            pageTitleCompact: 'Executive CV (2 Pages) — Eduard Criollo Yule | Full Stack & AI',
            btnHome: 'Portal',
            modeFull: 'Full CV',
            modeCompact: '2 Pages',
            btnDownloadPdf: 'Download PDF',
            btnPrint: 'Print',
            btnThemeDark: 'Dark',
            btnThemeLight: 'Light',
            btnNavWin97: 'Win97 Portfolio',
            btnNavAts: 'ATS',
            secContact: 'Contact & Networks',
            secMetrics: 'Accreditations',
            secSkills: 'Skills Matrix',
            secLanguages: 'Languages',
            secProfile: 'Professional Profile',
            secEducation: 'Education',
            secExperience: 'Experience & Technical Support',
            secAnalytics: 'Portfolio Overview',
            secProjectsFull: 'Complete Projects Portfolio',
            secProjectsCompact: 'Featured Projects',
            secCertsFull: 'Professional Certifications',
            secCertsCompact: 'Key Certifications',
            badgePublic: 'Public',
            badgePrivate: 'Private',
            statusActive: 'Active',
            statusArchived: 'Archived',
            linkGithub: 'GitHub',
            linkGithubPrivate: 'GitHub (Private)',
            linkDemo: 'Live Demo',
            linkRequest: 'Request access',
            moreProjectsCompact: (extra, total) =>
                `Showing top representative projects. +${extra} additional projects (${total} total, public & private) with architecture diagrams in the interactive portfolio:`,
            moreCertsCompact: (total) =>
                `Full archive of ${total} verifiable certifications available in the Web CV & Portfolio.`,
            openPortfolio: 'Open Interactive Portfolio / Full CV',
            certInspectBtn: 'Inspect',
            certPdfBtn: 'PDF',
            certVerifyBtn: 'Verify',
            certAccredited: 'Accredited',
            certVerified: 'Verified',
            modalIssuer: 'Issuing Organization',
            modalDate: 'Issue Date',
            modalCode: 'Credential ID / Code',
            modalScore: 'Score / Grade',
            modalSkills: 'Validated Competencies',
            modalPreview: 'Official Document Preview',
            modalNoPdf: 'Embedded viewer unavailable. Open the PDF directly using the button below.',
            modalOpenPdf: 'Open Official PDF',
            modalVerifyOnline: 'Verify Online',
        },
    };

    const CONTACT_ICONS = {
        linkedin: `<svg viewBox="0 0 24 24" class="contact-svg-icon" aria-hidden="true"><path d="M19 3a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h14m-.5 15.5v-5.3a3.26 3.26 0 0 0-3.26-3.26c-.85 0-1.84.52-2.28 1.3v-1.11h-2.79v8.37h2.79v-4.93c0-.77.62-1.4 1.39-1.4a1.4 1.4 0 0 1 1.4 1.4v4.93h2.75M6.46 10.9h2.77v8.37H6.46v-8.37M7.84 6.2a1.62 1.62 0 1 0 0 3.24 1.62 1.62 0 0 0 0-3.24z"/></svg>`,
        github: `<svg viewBox="0 0 24 24" class="contact-svg-icon" aria-hidden="true"><path d="M12 2A10 10 0 0 0 2 12c0 4.42 2.87 8.17 6.84 9.5.5.08.66-.23.66-.5v-1.69c-2.77.6-3.36-1.34-3.36-1.34-.46-1.16-1.11-1.47-1.11-1.47-.91-.62.07-.6.07-.6 1 .07 1.53 1.03 1.53 1.03.87 1.52 2.34 1.07 2.91.83.1-.65.35-1.09.63-1.34-2.22-.25-4.55-1.11-4.55-4.92 0-1.11.38-2 1.03-2.71-.1-.25-.45-1.29.1-2.64 0 0 .84-.27 2.75 1.02.79-.22 1.65-.33 2.5-.33.85 0 1.71.11 2.5.33 1.91-1.29 2.75-1.02 2.75-1.02.55 1.35.2 2.39.1 2.64.65.71 1.03 1.6 1.03 2.71 0 3.82-2.34 4.66-4.57 4.91.36.31.69.92.69 1.85V21c0 .27.16.59.67.5C19.14 20.16 22 16.42 22 12A10 10 0 0 0 12 2z"/></svg>`,
        platzi: `<svg viewBox="0 0 24 24" class="contact-svg-icon" aria-hidden="true"><path d="M19.4 6.6c-1.8-2.6-4.9-4.2-8.1-4.2C5.9 2.4 1.6 6.7 1.6 12s4.3 9.6 9.7 9.6c4.6 0 8.5-3.1 9.5-7.5.3-1.1-.5-2.2-1.7-2.2h-7.7c-.8 0-1.4.6-1.4 1.4v2.8c0 .8.6 1.4 1.4 1.4h3.5c-.8 1.4-2.2 2.3-3.8 2.3-2.5 0-4.6-2.1-4.6-4.6s2.1-4.6 4.6-4.6c1.2 0 2.4.5 3.2 1.4.6.6 1.5.6 2.1 0l1.9-1.9c.5-.5.5-1.4 0-1.9-.3-.5-.7-.9-1.2-1.3z"/></svg>`,
        email: `<svg viewBox="0 0 24 24" class="contact-svg-icon" aria-hidden="true"><path d="M20 4H4c-1.1 0-1.99.9-1.99 2L2 18c0 1.1.9 2 2 2h16c1.1 0 2-.9 2-2V6c0-1.1-.9-2-2-2zm0 4-8 5-8-5V6l8 5 8-5v2z"/></svg>`,
        phone: `<svg viewBox="0 0 24 24" class="contact-svg-icon" aria-hidden="true"><path d="M6.62 10.79c1.44 2.83 3.76 5.14 6.59 6.59l2.2-2.2c.27-.27.67-.36 1.02-.24 1.12.37 2.33.57 3.57.57.55 0 1 .45 1 1V20c0 .55-.45 1-1 1-9.39 0-17-7.61-17-17 0-.55.45-1 1-1h3.5c.55 0 1 .45 1 1 0 1.25.2 2.45.57 3.57.11.35.03.74-.25 1.02l-2.2 2.2z"/></svg>`,
    };

    const esc = window.CV_I18N.escapeHtml;

    function getDownloadHref() {
        if (currentMode === 'compact') {
            return currentLang === 'en' ? 'cv_software_compacto_2p_en.pdf' : 'cv_software_compacto_2p.pdf';
        }
        return currentLang === 'en' ? 'cv_software_completo_en.pdf' : 'cv_software_completo.pdf';
    }

    function updateUI() {
        const t = UI_TEXT[currentLang] || UI_TEXT.es;
        const isCompact = currentMode === 'compact';
        document.body.classList.toggle('compact-2p', isCompact);
        document.title = isCompact ? t.pageTitleCompact : t.pageTitleFull;

        window.CV_I18N.syncSegmentedButtons(currentLang);
        window.CV_I18N.syncLinks(currentLang);

        document.querySelectorAll('[data-mode-option]').forEach((btn) => {
            const active = btn.getAttribute('data-mode-option') === currentMode;
            btn.classList.toggle('is-active', active);
            btn.setAttribute('aria-pressed', active ? 'true' : 'false');
        });

        const setTxt = (id, val) => {
            const el = document.getElementById(id);
            if (el) el.textContent = val;
        };

        setTxt('btnNavHome', t.btnHome);
        setTxt('btnModeFull', t.modeFull);
        setTxt('btnModeCompact', t.modeCompact);
        setTxt('btnDownloadPdfLabel', t.btnDownloadPdf);
        setTxt('btnPrintLabel', t.btnPrint);
        setTxt('btnNavWin97', t.btnNavWin97);
        setTxt('btnNavAts', t.btnNavAts);
        setTxt('secTitleContact', t.secContact);
        setTxt('secTitleMetrics', t.secMetrics);
        setTxt('secTitleSkills', t.secSkills);
        setTxt('secTitleLanguages', t.secLanguages);
        setTxt('secTitleProfile', t.secProfile);
        setTxt('secTitleEducation', t.secEducation);
        setTxt('secTitleExperience', t.secExperience);
        setTxt('secTitleProjects', isCompact ? t.secProjectsCompact : t.secProjectsFull);
        setTxt('secTitleCertifications', isCompact ? t.secCertsCompact : t.secCertsFull);

        const dl = document.getElementById('btnDownloadPdf');
        if (dl) {
            dl.setAttribute('href', getDownloadHref());
            dl.setAttribute('download', getDownloadHref());
        }

        const isDark = document.body.classList.contains('dark-mode');
        setTxt('themeToggleBtn', isDark ? t.btnThemeLight : t.btnThemeDark);
    }

    function renderProfile(data) {
        const p = data.personal || {};
        const isCompact = currentMode === 'compact';
        document.getElementById('profileName').textContent = p.name || 'Eduard Criollo Yule';
        document.getElementById('profileHeadline').textContent = p.headline || '';
        document.getElementById('profileLocation').textContent = p.location || '';

        const summaryEl = document.getElementById('profileSummary');
        if (summaryEl && p.summary_hook) {
            const paras = p.summary_hook.split(/\r?\n\r?\n/).filter((x) => x.trim());
            summaryEl.innerHTML = paras
                .slice(0, isCompact ? 2 : paras.length)
                .map((x) => `<p class="profile-paragraph">${esc(x.trim())}</p>`)
                .join('');
        }

        const c = p.contact || {};
        const isEn = currentLang === 'en';
        const links = [
            { type: 'linkedin', label: 'LinkedIn', url: c.linkedin, display: (c.linkedin || '').replace(/^https?:\/\/(www\.)?/, '') },
            { type: 'github', label: 'GitHub', url: c.github, display: (c.github || '').replace(/^https?:\/\/(www\.)?/, '') },
            { type: 'platzi', label: 'Platzi', url: c.platzi, display: (c.platzi || '').replace(/^https?:\/\/(www\.)?/, '') },
            { type: 'email', label: isEn ? 'Email' : 'Correo', url: `mailto:${c.email || 'eduardcriolloyule2004@gmail.com'}`, display: c.email || 'eduardcriolloyule2004@gmail.com' },
            { type: 'phone', label: isEn ? 'Phone' : 'Teléfono', url: `mailto:${c.email || 'eduardcriolloyule2004@gmail.com'}?subject=Contact%20Request`, display: c.phone || '+57 314 ••• ••••' },
        ];
        document.getElementById('contactList').innerHTML = links
            .map(
                (l) => `
            <li>
                <a href="${esc(l.url || '#')}" target="_blank" rel="noopener noreferrer" class="contact-link">
                    <div class="contact-header-row">${CONTACT_ICONS[l.type] || ''}<span>${esc(l.label)}</span></div>
                    <span class="url-text-explicit">${esc(l.display)}</span>
                </a>
            </li>`
            )
            .join('');

        document.getElementById('metricsContainer').innerHTML = (data.metrics || [])
            .map(
                (m) => `
            <div class="metric-card">
                <span class="metric-badge">${esc(m.badge || (isEn ? 'Accreditation' : 'Acreditación'))}</span>
                <div class="metric-title">${esc(m.title)}</div>
                <div class="metric-score">${esc(m.score)}</div>
                <div class="metric-detail">${esc(m.breakdown || m.level)}</div>
            </div>`
            )
            .join('');

        const skillsEntries = Object.values(data.skills_matrix || {});
        document.getElementById('skillsContainer').innerHTML = (isCompact ? skillsEntries.slice(0, 5) : skillsEntries)
            .map(
                (g) => `
            <div class="skill-group">
                <div class="skill-group-title">${esc(g.category)}</div>
                <div class="skill-tags">${(g.skills || []).slice(0, isCompact ? 5 : 20).map((s) => `<span class="skill-pill">${esc(s)}</span>`).join('')}</div>
            </div>`
            )
            .join('');

        document.getElementById('languagesContainer').innerHTML = (data.languages || [])
            .map(
                (l) => `
            <div class="language-item">
                <div class="lang-name">${esc(l.language)}</div>
                <div class="lang-level">${esc(l.level)}</div>
            </div>`
            )
            .join('');

        document.getElementById('educationContainer').innerHTML = (data.education || [])
            .map(
                (edu) => `
            <div class="timeline-item">
                <div class="timeline-role">${esc(edu.degree)}</div>
                <div class="timeline-company">${esc(edu.institution)}</div>
                <div class="timeline-period">${esc(edu.period)}</div>
                <ul class="timeline-desc">${(edu.highlights || []).slice(0, isCompact ? 2 : 10).map((h) => `<li>${esc(h)}</li>`).join('')}</ul>
            </div>`
            )
            .join('');

        document.getElementById('experienceContainer').innerHTML = (data.experience || [])
            .map(
                (exp) => `
            <div class="timeline-item">
                <div class="timeline-role">${esc(exp.role)}</div>
                <div class="timeline-company">${esc(exp.organization || exp.company)}</div>
                <div class="timeline-period">${esc(exp.period)}</div>
                <ul class="timeline-desc">${(exp.responsibilities || []).slice(0, isCompact ? 3 : 10).map((r) => `<li>${esc(r)}</li>`).join('')}</ul>
            </div>`
            )
            .join('');
    }

    function renderAnalytics(analytics) {
        const container = document.getElementById('analyticsContainer');
        if (!container) return;
        const isDark = document.body.classList.contains('dark-mode');
        const svg = isDark ? (analytics && analytics.svg_dark) : (analytics && analytics.svg_light);
        if (svg) {
            container.innerHTML = svg;
            container.style.display = 'block';
        } else {
            container.style.display = 'none';
        }
    }

    function renderProjects(allProjects) {
        const container = document.getElementById('projectsContainer');
        const countPill = document.getElementById('projectsCountPill');
        if (!container) return;

        const t = UI_TEXT[currentLang] || UI_TEXT.es;
        const isCompact = currentMode === 'compact';
        const swProjects = (allProjects || []).filter((p) => p.category === 'software');
        const pubTotal = swProjects.filter((p) => !p.is_private).length;
        const privTotal = swProjects.filter((p) => p.is_private).length;

        if (countPill) {
            countPill.textContent = `${swProjects.length} (${pubTotal} ${t.badgePublic} / ${privTotal} ${t.badgePrivate})`;
        }

        const list = isCompact
            ? swProjects.filter((p) => p.featured).slice(0, 5)
            : swProjects;

        const cardsHtml = list
            .map((p) => {
                const links = p.links || {};
                const visClass = p.is_private ? 'private' : 'public';
                const visLabel = p.is_private ? `🔒 ${t.badgePrivate}` : `🌐 ${t.badgePublic}`;
                const statusLabel = p.status === 'active' ? t.statusActive : t.statusArchived;

                const linkItems = [];
                if (links.github) {
                    const label = p.is_private ? t.linkGithubPrivate : t.linkGithub;
                    const shortUrl = links.github.replace(/^https?:\/\/(www\.)?/, '');
                    linkItems.push(`<a href="${esc(links.github)}" target="_blank" rel="noopener noreferrer" class="proj-link">${esc(label)}: ${esc(shortUrl)}</a>`);
                }
                if (links.demo) {
                    linkItems.push(`<a href="${esc(links.demo)}" target="_blank" rel="noopener noreferrer" class="proj-link demo">↗ ${esc(t.linkDemo)}</a>`);
                }
                if (p.is_private && links.contact) {
                    linkItems.push(`<a href="${esc(links.contact)}" class="proj-link req-access">✉ ${esc(t.linkRequest)}</a>`);
                }

                const svgBlock = !isCompact && p.image_svg_badge
                    ? `<div class="project-svg-col">${p.image_svg_badge}</div>`
                    : '';

                return `
                <article class="project-item">
                    ${svgBlock}
                    <div class="project-body-col">
                        <div class="project-title-bar">
                            <span class="project-title">${esc(p.title)}</span>
                            <span class="badge-row">
                                <span class="vis-badge ${visClass}">${visLabel}</span>
                                <span class="status-badge">${esc(statusLabel)} • ${esc(p.date || '2026')}</span>
                            </span>
                        </div>
                        <p class="project-summary">${esc(p.summary_executive || p.tagline || p.description)}</p>
                        <div class="project-tech">
                            ${(p.tech_stack || []).slice(0, isCompact ? 4 : 6).map((tech) => `<span class="tech-tag">${esc(tech)}</span>`).join('')}
                        </div>
                        <div class="project-links-row">${linkItems.join('')}</div>
                    </div>
                </article>`;
            })
            .join('');

        const extra = swProjects.length - list.length;
        const moreBanner = isCompact && extra > 0
            ? `<div class="portfolio-more-banner">
                    <span>${esc(t.moreProjectsCompact(extra, swProjects.length))}</span>
                    <a href="../portfolio/option_tron/index.html?lang=${currentLang}" data-sync-lang>${esc(t.openPortfolio)} →</a>
               </div>`
            : '';

        container.innerHTML = `<div class="projects-grid">${cardsHtml}</div>${moreBanner}`;
    }

    function renderCertifications(allCerts) {
        const container = document.getElementById('certificationsContainer');
        const noteEl = document.getElementById('certsMoreNote');
        if (!container) return;

        const t = UI_TEXT[currentLang] || UI_TEXT.es;
        const isCompact = currentMode === 'compact';
        const swCerts = (allCerts || []).filter((c) => (c.track || []).includes('software') || (c.track || []).includes('both'));
        currentCerts = swCerts;

        const list = isCompact ? swCerts.slice(0, 6) : swCerts;
        container.innerHTML = list
            .map((c) => {
                const certKey = c.id || c.code || c.title;
                const verifyLink = c.credential_url
                    ? `<a href="${esc(c.credential_url)}" target="_blank" rel="noopener noreferrer" class="cert-verify-link" onclick="event.stopPropagation()">${esc(t.certVerifyBtn)}</a>`
                    : '';
                const pdfLink = c.pdf_archive_path
                    ? `<a href="../../${esc(c.pdf_archive_path)}" target="_blank" rel="noopener noreferrer" class="cert-verify-link" style="color:var(--secondary);" onclick="event.stopPropagation()">${esc(t.certPdfBtn)}</a>`
                    : '';

                return `
                <div class="cert-card" onclick="window.openCertModal('${encodeURIComponent(certKey)}')">
                    <div>
                        <div class="cert-issuer">${esc(c.institution)}</div>
                        <div class="cert-name">${esc(c.title)}</div>
                        ${!isCompact ? `<div class="cert-actions-inline"><span class="cert-verify-link">${esc(t.certInspectBtn)}</span>${verifyLink}${pdfLink}</div>` : ''}
                    </div>
                    <div class="cert-footer">
                        <span>${esc(c.issue_date || t.certAccredited)}</span>
                        <span>${esc(c.code ? 'ID: ' + c.code.substring(0, 14) : t.certVerified)}</span>
                    </div>
                </div>`;
            })
            .join('');

        if (noteEl) {
            if (isCompact && swCerts.length > list.length) {
                noteEl.innerHTML = `<div class="portfolio-more-banner"><span>${esc(t.moreCertsCompact(swCerts.length))}</span><a href="cv_software${currentLang === 'en' ? '_en' : ''}.html?mode=full&lang=${currentLang}">${esc(t.modeFull)} →</a></div>`;
                noteEl.style.display = 'block';
            } else {
                noteEl.style.display = 'none';
            }
        }
    }

    function renderAll() {
        updateUI();
        const ds = window.CV_I18N.getDataset(currentLang);
        if (ds.profile_software) renderProfile(ds.profile_software);
        renderAnalytics(ds.analytics || {});
        renderProjects(ds.projects || []);
        renderCertifications(ds.certifications || []);
        document.body.setAttribute('data-rendered', 'true');
        window.status = 'ready';
    }

    window.setLanguage = function (lang) {
        currentLang = window.CV_I18N.setLang(lang);
        renderAll();
    };

    window.setCvMode = function (mode) {
        currentMode = mode === 'compact' ? 'compact' : 'full';
        try {
            const url = new URL(window.location.href);
            url.searchParams.set('mode', currentMode);
            window.history.replaceState({}, '', url.toString());
        } catch (_) {}
        renderAll();
    };

    window.toggleDarkMode = function () {
        document.body.classList.toggle('dark-mode');
        const isDark = document.body.classList.contains('dark-mode');
        try { localStorage.setItem('cv_theme', isDark ? 'dark' : 'light'); } catch (_) {}
        renderAll();
    };

    window.openCertModal = function (encodedKey) {
        const key = decodeURIComponent(encodedKey);
        const cert = currentCerts.find((c) => c.id === key || c.code === key || c.title === key);
        if (!cert) return;

        const t = UI_TEXT[currentLang] || UI_TEXT.es;
        const modal = document.getElementById('certModalBackdrop');
        document.getElementById('modalCertTitle').textContent = cert.title;

        const pdfPath = cert.pdf_archive_path ? `../../${cert.pdf_archive_path}` : '';
        const skillsHtml = (cert.skills || []).length
            ? `<div style="display:flex; flex-wrap:wrap; gap:0.35rem;">${cert.skills.map((s) => `<span class="tech-tag">${esc(s)}</span>`).join('')}</div>`
            : '';

        const previewHtml = pdfPath
            ? `<object data="${esc(pdfPath)}" type="application/pdf" class="cert-preview-frame">
                    <div style="padding:1.5rem; text-align:center;">
                        <p style="margin-bottom:0.8rem;">${esc(t.modalNoPdf)}</p>
                        <a href="${esc(pdfPath)}" target="_blank" class="cert-action-btn primary">${esc(t.modalOpenPdf)}</a>
                    </div>
               </object>`
            : '';

        document.getElementById('certModalContent').innerHTML = `
            <div class="cert-modal-meta-grid">
                <div class="cert-meta-item"><strong>${esc(t.modalIssuer)}</strong><span>${esc(cert.institution)}</span></div>
                <div class="cert-meta-item"><strong>${esc(t.modalDate)}</strong><span>${esc(cert.issue_date || t.certAccredited)}</span></div>
                <div class="cert-meta-item"><strong>${esc(t.modalCode)}</strong><span style="font-family:var(--font-mono); font-size:0.72rem;">${esc(cert.code || 'VERIFIED')}</span></div>
                ${cert.score ? `<div class="cert-meta-item"><strong>${esc(t.modalScore)}</strong><span>${esc(cert.score)}</span></div>` : ''}
            </div>
            <p style="font-size:0.82rem; color:var(--text-muted);">${esc(cert.description || '')}</p>
            ${skillsHtml}
            <div class="cert-modal-actions">
                ${pdfPath ? `<a href="${esc(pdfPath)}" target="_blank" rel="noopener noreferrer" class="cert-action-btn primary">${esc(t.modalOpenPdf)}</a>` : ''}
                ${cert.credential_url ? `<a href="${esc(cert.credential_url)}" target="_blank" rel="noopener noreferrer" class="cert-action-btn secondary">${esc(t.modalVerifyOnline)}</a>` : ''}
            </div>
            ${previewHtml}`;

        modal.classList.add('active');
        document.body.style.overflow = 'hidden';
    };

    window.closeCertModal = function () {
        const modal = document.getElementById('certModalBackdrop');
        if (modal) modal.classList.remove('active');
        document.body.style.overflow = '';
    };

    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') window.closeCertModal();
    });

    if (localStorage.getItem('cv_theme') === 'dark') {
        document.body.classList.add('dark-mode');
    }

    document.addEventListener('DOMContentLoaded', renderAll);
})();
