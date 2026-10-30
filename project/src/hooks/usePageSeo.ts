import { useEffect } from 'react';
import { absoluteUrl, type RouteSeo } from '../seo/routes';

const INDEX_ROBOTS = 'index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1';

export interface PageSeoOptions extends Omit<RouteSeo, 'heading'> {
  heading?: string;
  schema?: Record<string, unknown>;
}

const updateMetaTag = (attributeName: string, attributeValue: string, content: string): void => {
  let element = document.querySelector(`meta[${attributeName}="${attributeValue}"]`);
  if (!element) {
    element = document.createElement('meta');
    element.setAttribute(attributeName, attributeValue);
    document.head.appendChild(element);
  }
  element.setAttribute('content', content);
};

const updateCanonicalLink = (url: string): void => {
  let link = document.querySelector('link[rel="canonical"]') as HTMLLinkElement | null;
  if (!link) {
    link = document.createElement('link');
    link.setAttribute('rel', 'canonical');
    document.head.appendChild(link);
  }
  link.setAttribute('href', url);
};

/**
 * Keeps Page Title, Meta Description, Robots, Canonical URL, OpenGraph,
 * Twitter Cards, and JSON-LD schema in sync with the active route during
 * client-side navigation. The initial values are prerendered at build time.
 */
export const usePageSeo = ({
  title,
  description,
  keywords,
  path,
  noindex,
  schema,
}: PageSeoOptions): void => {
  useEffect(() => {
    const canonicalUrl = absoluteUrl(path);

    document.title = title;
    updateMetaTag('name', 'description', description);
    if (keywords) {
      updateMetaTag('name', 'keywords', keywords);
    }
    updateMetaTag('name', 'robots', noindex ? 'noindex, follow' : INDEX_ROBOTS);
    if (noindex) {
      document.querySelector('link[rel="canonical"]')?.remove();
    } else {
      updateCanonicalLink(canonicalUrl);
    }

    updateMetaTag('property', 'og:title', title);
    updateMetaTag('property', 'og:description', description);
    updateMetaTag('property', 'og:url', canonicalUrl);

    updateMetaTag('name', 'twitter:title', title);
    updateMetaTag('name', 'twitter:description', description);

    let schemaScript: HTMLScriptElement | null = null;
    if (schema) {
      document.getElementById('page-jsonld-schema')?.remove();
      schemaScript = document.createElement('script');
      schemaScript.type = 'application/ld+json';
      schemaScript.id = 'page-jsonld-schema';
      schemaScript.textContent = JSON.stringify(schema);
      document.head.appendChild(schemaScript);
    }

    return () => {
      schemaScript?.remove();
    };
  }, [title, description, keywords, path, noindex, schema]);
};
