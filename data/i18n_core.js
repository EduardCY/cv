/**
 * @fileoverview Núcleo compartido de internacionalización (ES/EN) y acceso a SSOT.
 * Compatible con protocolo local file:/// y HTTPS (GitHub Pages).
 * Unifica la persistencia en una única clave de localStorage (`eduard_cv_lang`)
 * y propaga `?lang=es|en` entre Portal, CV Web, Portafolio Win97 y Visor ATS.
 */
(function (global) {
    'use strict';

    const STORAGE_KEY = 'eduard_cv_lang';
    const LEGACY_KEYS = ['eduard_portal_lang', 'cv_lang', 'ats_sw_lang'];

    /**
     * Normaliza cualquier código de idioma a 'es' o 'en'.
     * @param {string|null|undefined} raw
     * @returns {'es'|'en'|null}
     */
    function normalizeLang(raw) {
        if (!raw) return null;
        const s = String(raw).trim().toLowerCase();
        if (s.startsWith('en')) return 'en';
        if (s.startsWith('es')) return 'es';
        return null;
    }

    /**
     * Lee el idioma inicial siguiendo la prioridad:
     * 1. Parámetro de URL (?lang=es|en)
     * 2. localStorage unificado (`eduard_cv_lang`) o claves legadas
     * 3. Idioma por defecto explícito de la página (si se pasa)
     * 4. Idioma del navegador (navigator.language)
     * @param {'es'|'en'|null} [defaultHint]
     * @returns {'es'|'en'}
     */
    function getLang(defaultHint) {
        try {
            const params = new URLSearchParams(global.location.search);
            const urlLang = normalizeLang(params.get('lang'));
            if (urlLang) {
                global.localStorage.setItem(STORAGE_KEY, urlLang);
                return urlLang;
            }
        } catch (_) {}

        try {
            const stored = normalizeLang(global.localStorage.getItem(STORAGE_KEY));
            if (stored) return stored;
            for (const key of LEGACY_KEYS) {
                const legacy = normalizeLang(global.localStorage.getItem(key));
                if (legacy) {
                    global.localStorage.setItem(STORAGE_KEY, legacy);
                    return legacy;
                }
            }
        } catch (_) {}

        const hint = normalizeLang(defaultHint);
        if (hint) return hint;

        const nav = normalizeLang(global.navigator && (global.navigator.language || global.navigator.userLanguage));
        return nav || 'es';
    }

    /**
     * Persiste el idioma, actualiza <html lang>, URL y enlaces internos.
     * @param {'es'|'en'} lang
     * @returns {'es'|'en'}
     */
    function setLang(lang) {
        const clean = normalizeLang(lang) || 'es';
        try {
            global.localStorage.setItem(STORAGE_KEY, clean);
        } catch (_) {}
        if (global.document && global.document.documentElement) {
            global.document.documentElement.lang = clean;
        }
        try {
            const url = new URL(global.location.href);
            url.searchParams.set('lang', clean);
            global.history.replaceState({}, '', url.toString());
        } catch (_) {}
        syncLinks(clean);
        return clean;
    }

    /**
     * Alterna entre español e inglés.
     * @param {'es'|'en'} current
     * @returns {'es'|'en'}
     */
    function toggleLang(current) {
        return setLang(current === 'en' ? 'es' : 'en');
    }

    /**
     * Devuelve la porción del bundle SSOT para el idioma solicitado.
     * @param {'es'|'en'} lang
     * @returns {Object}
     */
    function getDataset(lang) {
        const data = global.CV_DATA || {};
        if (lang === 'en' && data.en) return data.en;
        if (data.es) return data.es;
        return data;
    }

    /**
     * Propaga `?lang=<activo>` a los enlaces de navegación interna entre las 4 vistas.
     * @param {'es'|'en'} lang
     */
    function syncLinks(lang) {
        if (!global.document) return;
        const anchors = global.document.querySelectorAll('a[data-sync-lang]');
        anchors.forEach((a) => {
            const baseHref = a.getAttribute('data-base-href') || a.getAttribute('href');
            if (!baseHref || baseHref.startsWith('#') || baseHref.startsWith('http') || baseHref.startsWith('mailto:')) {
                return;
            }
            if (!a.getAttribute('data-base-href')) {
                a.setAttribute('data-base-href', baseHref);
            }
            const [pathAndQuery, hash] = baseHref.split('#');
            const [pathOnly, queryStr] = pathAndQuery.split('?');
            const params = new URLSearchParams(queryStr || '');
            params.set('lang', lang);
            a.setAttribute('href', `${pathOnly}?${params.toString()}${hash ? '#' + hash : ''}`);
        });
    }

    /**
     * Actualiza estado visual de todos los selectores segmentados `.lang-seg-btn`.
     * @param {'es'|'en'} lang
     */
    function syncSegmentedButtons(lang) {
        if (!global.document) return;
        global.document.querySelectorAll('[data-lang-option]').forEach((btn) => {
            const opt = btn.getAttribute('data-lang-option');
            const active = opt === lang;
            btn.classList.toggle('is-active', active);
            btn.setAttribute('aria-pressed', active ? 'true' : 'false');
        });
    }

    /**
     * Escapa texto plano para inyección segura en HTML.
     * @param {string} value
     * @returns {string}
     */
    function escapeHtml(value) {
        return String(value == null ? '' : value)
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#39;');
    }

    global.CV_I18N = {
        STORAGE_KEY,
        getLang,
        setLang,
        toggleLang,
        getDataset,
        syncLinks,
        syncSegmentedButtons,
        escapeHtml,
    };
})(window);
