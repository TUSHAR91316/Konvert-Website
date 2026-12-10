import fs from 'node:fs';
import path from 'node:path';
import { defineConfig, type Plugin } from 'vite';
import react from '@vitejs/plugin-react';
import { ROUTE_SEO, NOT_FOUND_SEO, absoluteUrl, type RouteSeo } from './src/seo/routes.ts';
import { buildPageJsonLd } from './src/seo/schemas.ts';

const escapeHtml = (value: string): string =>
  value.replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

const setMeta = (html: string, attr: 'name' | 'property', key: string, value: string): string =>
  html.replace(new RegExp(`(<meta ${attr}="${key}" content=")[^"]*(")`), `$1${escapeHtml(value)}$2`);

const routes = Object.values(ROUTE_SEO) as RouteSeo[];

const renderNoscript = (route: RouteSeo): string => {
  const links = routes
    .map(r => `<li><a href="${r.path}">${escapeHtml(r.heading)}</a></li>`)
    .join('');
  return `<noscript><h1>${escapeHtml(route.heading)}</h1><p>${escapeHtml(route.description)}</p><nav><ul>${links}</ul></nav></noscript>`;
};

const renderRoute = (template: string, route: RouteSeo): string => {
  const url = absoluteUrl(route.path);
  let html = template.replace(/<title>[^<]*<\/title>/, `<title>${escapeHtml(route.title)}</title>`);
  html = setMeta(html, 'name', 'description', route.description);
  html = setMeta(html, 'name', 'keywords', route.keywords ?? '');
  html = setMeta(html, 'property', 'og:title', route.title);
  html = setMeta(html, 'property', 'og:description', route.description);
  html = setMeta(html, 'property', 'og:url', url);
  html = setMeta(html, 'name', 'twitter:title', route.title);
  html = setMeta(html, 'name', 'twitter:description', route.description);
  if (route.noindex) {
    html = setMeta(html, 'name', 'robots', 'noindex, follow');
    html = html.replace(/\s*<link rel="canonical"[^>]*>/, '');
  } else {
    html = html.replace(/(<link rel="canonical" href=")[^"]*(")/, `$1${url}$2`);
  }
  const jsonLd = buildPageJsonLd(route);
  if (jsonLd) {
    // Escape '<' so page text can never close the script element early.
    const json = JSON.stringify(jsonLd).replace(/</g, '\\u003c');
    html = html.replace('</head>', `  <script type="application/ld+json" id="page-jsonld-schema">${json}</script>\n  </head>`);
  }
  return html.replace('<div id="root"></div>', `${renderNoscript(route)}\n    <div id="root"></div>`);
};

/**
 * Emits one static HTML file per route (studio.html, faq.html, ...) with the correct
 * title, description, canonical and social tags, plus a 404.html and a sitemap.xml.
 * Vercel's cleanUrls serves /studio from studio.html, so crawlers and link-preview bots
 * that don't execute JavaScript still see per-page metadata.
 */
const prerenderSeo = (): Plugin => {
  let outDir = 'dist';
  return {
    name: 'konvert-prerender-seo',
    apply: 'build',
    configResolved(config) {
      outDir = path.resolve(config.root, config.build.outDir);
    },
    closeBundle() {
      const template = fs.readFileSync(path.join(outDir, 'index.html'), 'utf8');
      for (const route of routes) {
        const file = route.path === '/' ? 'index.html' : `${route.path.slice(1)}.html`;
        fs.writeFileSync(path.join(outDir, file), renderRoute(template, route));
      }
      fs.writeFileSync(path.join(outDir, '404.html'), renderRoute(template, NOT_FOUND_SEO));

      const lastmod = new Date().toISOString().slice(0, 10);
      const urls = routes
        .map(r => `  <url>\n    <loc>${absoluteUrl(r.path)}</loc>\n    <lastmod>${lastmod}</lastmod>\n  </url>`)
        .join('\n');
      fs.writeFileSync(
        path.join(outDir, 'sitemap.xml'),
        `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urls}\n</urlset>\n`
      );
    },
  };
};

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), prerenderSeo()],
  build: {
    rollupOptions: {
      output: {
        // jspdf is intentionally not listed: it is dynamically imported and must stay
        // out of the entry's preload graph so it only downloads when a PDF is compiled.
        manualChunks(id: string) {
          if (id.includes('lucide-react')) return 'vendor-lucide';
          if (id.includes('node_modules/react') || id.includes('node_modules/react-dom') || id.includes('react-router')) {
            return 'vendor-react';
          }
        },
      },
    },
  },
});
