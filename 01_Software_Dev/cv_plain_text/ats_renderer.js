/**
 * @fileoverview Renderizador compartido ATS en texto plano bilingüe (ES / EN).
 * Alimenta viewer.html y viewer_en.html desde window.CV_DATA + window.CV_I18N.
 */
(function () {
    'use strict';

    const defaultLang = document.body.getAttribute('data-default-lang') || 'es';
    let currentLang = window.CV_I18N.getLang(defaultLang);
    let showLines = true;

    const UI = {
        es: {
            title: 'Visor ATS Texto Plano — Eduard Criollo Yule',
            subtitle: '(UTF-8 • Optimizado para ATS)',
            copy: 'Copiar Texto',
            download: 'PDF ATS',
            print: 'Imprimir',
            lines: 'Líneas',
            theme: 'Tema',
            cvWeb: 'CV Web',
            portal: 'Portal',
            copied: '✓ ¡Texto copiado al portapapeles!',
        },
        en: {
            title: 'ATS Plain Text Viewer — Eduard Criollo Yule',
            subtitle: '(UTF-8 • ATS-Optimized)',
            copy: 'Copy Text',
            download: 'ATS PDF',
            print: 'Print',
            lines: 'Lines',
            theme: 'Theme',
            cvWeb: 'Web CV',
            portal: 'Portal',
            copied: '✓ Text copied to clipboard!',
        },
    };

    function generateAts(ds, lang) {
        const isEn = lang === 'en';
        const data = ds.profile_software || {};
        const p = data.personal || {};
        const c = p.contact || {};
        const swProjects = (ds.projects || []).filter((pr) => pr.category === 'software');
        const pubCnt = swProjects.filter((pr) => !pr.is_private).length;
        const privCnt = swProjects.filter((pr) => pr.is_private).length;
        const activeCnt = swProjects.filter((pr) => pr.status === 'active').length;
        const swCerts = (ds.certifications || []).filter((cr) => (cr.track || []).includes('software') || (cr.track || []).includes('both'));

        const sep = '='.repeat(78);
        const sub = '-'.repeat(78);

        const projectsBlock = swProjects
            .map((pr) => {
                const vis = pr.is_private ? (isEn ? 'PRIVATE REPO' : 'REPO PRIVADO') : (isEn ? 'PUBLIC REPO' : 'REPO PÚBLICO');
                const status = pr.status === 'active' ? (isEn ? 'Active' : 'Activo') : (isEn ? 'Archived' : 'Archivado');
                const repoUrl = pr.links && pr.links.github ? pr.links.github : '';
                const demoUrl = pr.links && pr.links.demo ? pr.links.demo : '';
                const lines = [
                    `* ${pr.title} [${vis} | ${status} | ${pr.date || '2026'}]`,
                    `  ${isEn ? 'Track' : 'Área'}: ${pr.sub_category || 'Software Engineering'}`,
                    `  Stack: ${(pr.tech_stack || []).join(' • ')}`,
                    `  ${isEn ? 'Summary' : 'Resumen'}: ${pr.summary_executive || pr.tagline || ''}`,
                ];
                if (repoUrl) {
                    lines.push(`  GitHub: ${repoUrl}${pr.is_private ? (isEn ? ' (Private - demo available upon request)' : ' (Privado - demo bajo solicitud)') : ''}`);
                }
                if (demoUrl) lines.push(`  Demo: ${demoUrl}`);
                return lines.join('\n');
            })
            .join('\n\n');

        const certsBlock = swCerts
            .map((cr) =>
                `* ${cr.title}\n  ${isEn ? 'Issuer' : 'Emisor'}: ${cr.institution} | ${isEn ? 'Date' : 'Fecha'}: ${cr.issue_date || ''}${cr.code ? ' | ID: ' + cr.code : ''}${cr.credential_url ? '\n  URL: ' + cr.credential_url : ''}`
            )
            .join('\n\n');

        const eduBlock = (data.education || [])
            .map((e) => `* ${e.degree} (${e.period})\n  ${e.institution}\n  ${(e.highlights || []).join(' • ')}`)
            .join('\n\n');

        const expBlock = (data.experience || [])
            .map((ex) => `* ${ex.role} — ${ex.organization || ex.company} (${ex.period})\n${(ex.responsibilities || []).map((r) => `  - ${r}`).join('\n')}`)
            .join('\n\n');

        const skillsBlock = Object.values(data.skills_matrix || {})
            .map((g) => `* ${g.category}:\n  ${(g.skills || []).join(' • ')}`)
            .join('\n\n');

        const langsBlock = (data.languages || [])
            .map((l) => `* ${l.language}: ${l.level}${l.certification ? ' (' + l.certification + ')' : ''}`)
            .join('\n');

        if (isEn) {
            return `${sep}
 ${(p.name || 'EDUARD CRIOLLO YULE').toUpperCase()}
 ${p.headline || 'Full Stack Developer & Applied AI Specialist'}
${sep}
 Phone     : ${c.phone || '+57 314 ••• ••••'}
 Email     : ${c.email || 'eduardcriolloyule2004@gmail.com'}
 Location  : ${p.location || 'Cali, Valle del Cauca, Colombia'}
 LinkedIn  : ${c.linkedin || 'https://www.linkedin.com/in/eduard-criollo-yule/'}
 GitHub    : ${c.github || 'https://github.com/EduardCY'}
 Portfolio : https://eduardcy.github.io/cv/
 Languages : Spanish (Native) | English (C1 Advanced - Oxford Placement Test 93/120)
 Projects  : ${swProjects.length} total (${pubCnt} Public | ${privCnt} Private | ${activeCnt} Active)
${sub}

[ EXECUTIVE SUMMARY ]
${sub}
${p.summary_hook || ''}

[ TECHNICAL PROJECTS (${swProjects.length}) ]
${sub}
${projectsBlock}

[ PROFESSIONAL CERTIFICATIONS (${swCerts.length}) ]
${sub}
${certsBlock}

[ FORMAL EDUCATION ]
${sub}
${eduBlock}

[ EXPERIENCE & TECHNICAL SUPPORT ]
${sub}
${expBlock}

[ SKILLS MATRIX ]
${sub}
${skillsBlock}

[ LANGUAGES ]
${sub}
${langsBlock}

${sep}
 End of Document — Auto-Synced SSOT Resume (English Edition)
${sep}`;
        }

        return `${sep}
 ${(p.name || 'EDUARD CRIOLLO YULE').toUpperCase()}
 ${p.headline || 'Desarrollador Full Stack & Especialista en IA'}
${sep}
 Teléfono   : ${c.phone || '+57 314 ••• ••••'}
 Correo     : ${c.email || 'eduardcriolloyule2004@gmail.com'}
 Ubicación  : ${p.location || 'Cali, Valle del Cauca, Colombia'}
 LinkedIn   : ${c.linkedin || 'https://www.linkedin.com/in/eduard-criollo-yule/'}
 GitHub     : ${c.github || 'https://github.com/EduardCY'}
 Portafolio : https://eduardcy.github.io/cv/
 Idiomas    : Español (Nativo) | Inglés (C1 Avanzado - Oxford Placement Test 93/120)
 Proyectos  : ${swProjects.length} en total (${pubCnt} Públicos | ${privCnt} Privados | ${activeCnt} Activos)
${sub}

[ PERFIL PROFESIONAL ]
${sub}
${p.summary_hook || ''}

[ PROYECTOS TÉCNICOS (${swProjects.length}) ]
${sub}
${projectsBlock}

[ CERTIFICACIONES PROFESIONALES (${swCerts.length}) ]
${sub}
${certsBlock}

[ FORMACIÓN ACADÉMICA ]
${sub}
${eduBlock}

[ EXPERIENCIA & SOPORTE TÉCNICO ]
${sub}
${expBlock}

[ COMPETENCIAS TÉCNICAS ]
${sub}
${skillsBlock}

[ IDIOMAS ]
${sub}
${langsBlock}

${sep}
 Fin del documento — CV ATS Sincronizado Automáticamente (SSOT)
${sep}`;
    }

    function render() {
        const ui = UI[currentLang] || UI.es;
        document.title = ui.title;
        window.CV_I18N.syncSegmentedButtons(currentLang);
        window.CV_I18N.syncLinks(currentLang);

        const setTxt = (id, v) => {
            const el = document.getElementById(id);
            if (el) el.textContent = v;
        };
        setTxt('atsSubtitle', ui.subtitle);
        setTxt('lblCopy', ui.copy);
        setTxt('lblDownload', ui.download);
        setTxt('lblPrint', ui.print);
        setTxt('lblLines', ui.lines);
        setTxt('lblTheme', ui.theme);
        setTxt('lblCvWeb', ui.cvWeb);
        setTxt('lblPortal', ui.portal);
        setTxt('toast', ui.copied);

        const dl = document.getElementById('btnDownloadPdf');
        if (dl) {
            const file = currentLang === 'en' ? 'cv_plain_en.pdf' : 'cv_plain.pdf';
            dl.setAttribute('href', file);
            dl.setAttribute('download', file);
        }

        const ds = window.CV_I18N.getDataset(currentLang);
        const text = generateAts(ds, currentLang);
        const pre = document.getElementById('plainTextContent');
        if (pre) pre.textContent = text;
        const lines = text.split('\n');
        const nums = document.getElementById('lineNumbers');
        if (nums) nums.innerHTML = lines.map((_, i) => i + 1).join('<br>');

        document.body.setAttribute('data-rendered', 'true');
        window.status = 'ready';
    }

    window.setLanguage = function (lang) {
        currentLang = window.CV_I18N.setLang(lang);
        render();
    };

    window.copyToClipboard = function () {
        const pre = document.getElementById('plainTextContent');
        if (!pre) return;
        navigator.clipboard.writeText(pre.textContent).then(() => {
            const toast = document.getElementById('toast');
            if (toast) {
                toast.classList.add('show');
                setTimeout(() => toast.classList.remove('show'), 2200);
            }
        });
    };

    window.toggleLineNumbers = function () {
        showLines = !showLines;
        const el = document.getElementById('lineNumbers');
        if (el) el.classList.toggle('hidden', !showLines);
    };

    window.toggleTheme = function () {
        document.body.classList.toggle('theme-light');
    };

    document.addEventListener('DOMContentLoaded', render);
})();
