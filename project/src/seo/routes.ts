// Single source of truth for per-route SEO metadata.
// Consumed at runtime by usePageSeo and at build time by the prerender plugin in vite.config.ts,
// so every route ships a static HTML file with the correct head tags for crawlers and link previews.

export const SITE_URL = 'https://konvert-website.vercel.app';

export interface RouteSeo {
  path: string;
  title: string;
  /** Short page name used in breadcrumbs. */
  name: string;
  description: string;
  keywords?: string;
  /** Visible heading used in the static <noscript> fallback. */
  heading: string;
  noindex?: boolean;
}

export const ROUTE_SEO = {
  '/': {
    path: '/',
    name: 'Home',
    title: 'Konvert – Private Offline File Converter & Image Compressor',
    description: 'Convert files and compress images 100% locally on your device. Free, open-source, offline-ready converter for Android, Windows and Web. No ads, no paywalls.',
    keywords: 'offline file converter, free image compressor, privacy pdf converter, docx to pdf offline, local file converter, android file converter apk, windows file converter',
    heading: 'Konvert — Privacy-First File Converter & Image Compressor',
  },
  '/studio': {
    path: '/studio',
    name: 'Conversion Studio',
    title: 'Free Online Image Compressor & PDF Maker — Konvert Studio',
    description: 'Compress PNG, JPG and WEBP images and build multi-page PDFs right in your browser. Files never leave your device: no uploads, no sign-up, free.',
    keywords: 'online image compressor, browser image to pdf, free offline photo compression, local pdf maker, secure in-browser converter',
    heading: 'Konvert Studio — In-Browser Image Compressor & PDF Compiler',
  },
  '/roadmap': {
    path: '/roadmap',
    name: 'Roadmap & Releases',
    title: 'Roadmap & Releases — Konvert',
    description: 'Every Konvert release pulled live from GitHub: major milestones (1.x), bugfix patches (1.x.x), full changelogs and direct APK downloads.',
    keywords: 'konvert roadmap, konvert github releases, offline converter apk download, konvert version history, patch notes',
    heading: 'Konvert Roadmap & Releases',
  },
  '/self-hosting': {
    path: '/self-hosting',
    name: 'Self-Hosting Guide',
    title: 'Self-Hosting Docker Backend Guide — Konvert',
    description: 'Step-by-step guide to running the Konvert private Docker document converter (LibreOffice) behind an ngrok tunnel, plus VirusTotal malware pre-checks.',
    keywords: 'self host document converter, docker converter setup, libreoffice headless docker, ngrok tunnel backend, private docx to pdf backend',
    heading: 'Self-Hosting the Konvert Docker Backend',
  },
  '/community': {
    path: '/community',
    name: 'Community',
    title: 'Community & Discussions — Konvert',
    description: 'Join the Konvert open-source community. Participate in feature discussions, troubleshooting, architecture RFCs, and release announcements on GitHub.',
    keywords: 'konvert community, open source converter discussion, privacy converter forum, feature requests',
    heading: 'Konvert Community & Discussions',
  },
  '/faq': {
    path: '/faq',
    name: 'FAQ',
    title: 'Frequently Asked Questions (FAQ) — Konvert',
    description: 'Direct answers about Konvert architecture, on-device image processing, Docker self-hosting, format support, and VirusTotal threat scanning.',
    keywords: 'konvert faq, offline file converter questions, docker document converter help, virustotal file scanner guide, privacy file converter support',
    heading: 'Konvert — Frequently Asked Questions',
  },
  '/feedback': {
    path: '/feedback',
    name: 'Feedback',
    title: 'Feedback & Suggestions Hub — Konvert',
    description: 'Help shape future releases of Konvert. Submit in-app bug reports, suggest file format converters, or open public GitHub issues with diagnostic logs.',
    keywords: 'konvert feedback, suggest feature, report bug file converter, konvert issues, feedback hub',
    heading: 'Konvert Feedback & Suggestions',
  },
  '/privacy-policy': {
    path: '/privacy-policy',
    name: 'Privacy Policy',
    title: 'Privacy Policy & Zero-Cloud Guarantee — Konvert',
    description: 'Learn how Konvert protects your data with a strict 100% on-device processing model, Bring Your Own Backend (BYOB) Docker architecture, and zero telemetry.',
    keywords: 'konvert privacy policy, zero cloud retention converter, private file conversion, no tracking converter',
    heading: 'Konvert Privacy Policy',
  },
} satisfies Record<string, RouteSeo>;

export const NOT_FOUND_SEO: RouteSeo = {
  path: '/404',
  name: 'Page Not Found',
  title: 'Page Not Found — Konvert',
  description: 'The page you are looking for does not exist. Head back to the Konvert home page.',
  heading: 'Page not found',
  noindex: true,
};

export const absoluteUrl = (path: string): string => (path === '/' ? `${SITE_URL}/` : `${SITE_URL}${path}`);
