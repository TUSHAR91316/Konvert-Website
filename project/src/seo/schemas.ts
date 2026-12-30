// Per-route JSON-LD structured data.
// Plain data only (no React) so it can be imported both by usePageSeo at runtime and by the
// prerender plugin in vite.config.ts, which writes it into each route's static HTML.

import { SITE_URL, absoluteUrl, ROUTE_SEO, type RouteSeo } from './routes.ts';

export type JsonLd = Record<string, unknown>;

const WEBSITE_ID = `${SITE_URL}/#website`;
const SOFTWARE_ID = `${SITE_URL}/#software`;

export const FAQ_SCHEMA: JsonLd = {
  '@type': 'FAQPage',
  'mainEntity': [
    {
      '@type': 'Question',
      'name': 'Is Konvert really free?',
      'acceptedAnswer': {
        '@type': 'Answer',
        'text': 'Yes, Konvert is 100% free and open-source forever with zero ads, no paywalls, and no account or credit card registration required.'
      }
    },
    {
      '@type': 'Question',
      'name': 'What platforms does Konvert currently support?',
      'acceptedAnswer': {
        '@type': 'Answer',
        'text': 'Konvert is available on Android (universal APK), Windows (standalone desktop installer), and Web (in-browser Client Studio for local image processing and PDF compilation).'
      }
    },
    {
      '@type': 'Question',
      'name': 'Does Konvert upload user documents to a cloud database?',
      'acceptedAnswer': {
        '@type': 'Answer',
        'text': 'No, never. Images are processed 100% on-device in local memory. Heavy office documents are converted through your private self-hosted Docker container with zero cloud telemetry.'
      }
    },
    {
      '@type': 'Question',
      'name': 'Why do document conversions require Docker self-hosting?',
      'acceptedAnswer': {
        '@type': 'Answer',
        'text': 'Converting complex office formats like DOCX or PPTX requires a headless rendering engine (LibreOffice). Rather than routing your private files through remote servers, Konvert lets you run the microservice yourself in an isolated Docker container.'
      }
    },
    {
      '@type': 'Question',
      'name': 'What formats can be converted offline?',
      'acceptedAnswer': {
        '@type': 'Answer',
        'text': 'On-device engine supports PNG, JPG, JPEG, WEBP, and HEIC image conversions, plus multi-image A4 PDF album compilation. Office formats (DOCX, PPTX, XLSX) are converted via your self-hosted Docker backend.'
      }
    },
    {
      '@type': 'Question',
      'name': 'How does the VirusTotal integration work?',
      'acceptedAnswer': {
        '@type': 'Answer',
        'text': 'VirusTotal pre-flight scanning computes a SHA-256 cryptographic hash of your file on-device and checks 70+ antivirus engines. Raw document contents are never transmitted to VirusTotal.'
      }
    }
  ]
};

const SELF_HOSTING_SCHEMA: JsonLd = {
  '@type': 'HowTo',
  'name': 'How to Deploy a Private Self-Hosted Document Conversion Backend with Docker',
  'description': 'Configure a zero-cloud document conversion microservice using Docker and Ngrok for the Konvert app.',
  'tool': [
    { '@type': 'HowToTool', 'name': 'Docker' },
    { '@type': 'HowToTool', 'name': 'ngrok' }
  ],
  'step': [
    {
      '@type': 'HowToStep',
      'position': 1,
      'name': 'Claim a Free Static Domain',
      'text': 'Create a free account on ngrok.com, retrieve your auth token, and claim a free static forwarding domain.'
    },
    {
      '@type': 'HowToStep',
      'position': 2,
      'name': 'Start the Docker Backend Container',
      'text': 'Run the pre-configured Docker Compose stack or run docker run -d -p 8080:8080 -e KONVERT_API_KEY=a_long_random_password ghcr.io/tushar91316/konvert-backend:latest.'
    },
    {
      '@type': 'HowToStep',
      'position': 3,
      'name': 'Connect to Konvert Mobile App',
      'text': 'Paste your forwarding tunnel URL and API key into the Konvert Settings screen and verify connection.'
    },
    {
      '@type': 'HowToStep',
      'position': 4,
      'name': 'Configure VirusTotal Threat Scanning',
      'text': 'Obtain a free API key at virustotal.com and input it into Settings for client-side SHA-256 pre-flight checks.'
    }
  ]
};

const STUDIO_SCHEMA: JsonLd = {
  '@type': 'WebApplication',
  '@id': `${SITE_URL}/studio#webapp`,
  'name': 'Konvert Local Conversion Studio',
  'url': `${SITE_URL}/studio`,
  'applicationCategory': 'MultimediaApplication',
  'operatingSystem': 'Any Web Browser',
  'browserRequirements': 'Requires JavaScript and HTML5 Canvas support',
  'isAccessibleForFree': true,
  'isPartOf': { '@id': SOFTWARE_ID },
  'offers': {
    '@type': 'Offer',
    'price': '0',
    'priceCurrency': 'USD'
  },
  'featureList': [
    'Browser-memory PNG, JPG, WEBP compression',
    'Multi-page A4 PDF compilation',
    'Quality percentage presets (90%, 75%, 50%)',
    'Zero cloud uploads'
  ]
};

type RoutePath = keyof typeof ROUTE_SEO;

export const PAGE_SCHEMAS: Partial<Record<RoutePath, JsonLd>> = {
  '/studio': STUDIO_SCHEMA,
  '/self-hosting': SELF_HOSTING_SCHEMA,
  '/faq': FAQ_SCHEMA,
};

const PAGE_TYPES: Partial<Record<RoutePath, string>> = {
  '/faq': 'FAQPage',
  '/community': 'CollectionPage',
};

/**
 * Builds the per-page JSON-LD graph: a WebPage node linked to the site-wide WebSite,
 * a BreadcrumbList for every page below the home page, and the page's own schema
 * (FAQPage, HowTo, WebApplication). Returns null for noindex pages.
 */
export const buildPageJsonLd = (route: RouteSeo, schema?: JsonLd): JsonLd | null => {
  if (route.noindex) return null;

  const url = absoluteUrl(route.path);
  const isHome = route.path === '/';
  const pageSchema = schema ?? PAGE_SCHEMAS[route.path as RoutePath];
  const graph: JsonLd[] = [];

  // A FAQPage schema already is the WebPage node; don't emit two pages for one URL.
  const pageIsSchema = pageSchema?.['@type'] === 'FAQPage';

  if (!pageIsSchema) {
    graph.push({
      '@type': PAGE_TYPES[route.path as RoutePath] ?? 'WebPage',
      '@id': `${url}#webpage`,
      'url': url,
      'name': route.title,
      'description': route.description,
      'inLanguage': 'en-US',
      'isPartOf': { '@id': WEBSITE_ID },
      ...(isHome ? { 'about': { '@id': SOFTWARE_ID } } : { 'breadcrumb': { '@id': `${url}#breadcrumb` } }),
    });
  }

  if (!isHome) {
    graph.push({
      '@type': 'BreadcrumbList',
      '@id': `${url}#breadcrumb`,
      'itemListElement': [
        { '@type': 'ListItem', 'position': 1, 'name': 'Home', 'item': `${SITE_URL}/` },
        { '@type': 'ListItem', 'position': 2, 'name': route.name, 'item': url },
      ],
    });
  }

  if (pageSchema) {
    const { '@context': _context, ...rest } = pageSchema;
    graph.push(
      pageIsSchema
        ? {
            ...rest,
            '@id': `${url}#webpage`,
            'url': url,
            'name': route.title,
            'description': route.description,
            'inLanguage': 'en-US',
            'isPartOf': { '@id': WEBSITE_ID },
            'breadcrumb': { '@id': `${url}#breadcrumb` },
          }
        : rest
    );
  }

  return { '@context': 'https://schema.org', '@graph': graph };
};
