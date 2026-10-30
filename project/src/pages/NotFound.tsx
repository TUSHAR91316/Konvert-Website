import React from 'react';
import { Link } from 'react-router-dom';
import { ArrowLeft } from 'lucide-react';
import { usePageSeo } from '../hooks/usePageSeo';
import { NOT_FOUND_SEO } from '../seo/routes';

export const NotFound: React.FC = () => {
  usePageSeo(NOT_FOUND_SEO);

  return (
    <div className="page-container" style={{ paddingBottom: '4rem', textAlign: 'center' }}>
      <section className="page-hero" style={{ marginBottom: '2rem' }}>
        <h1 className="hero-title" style={{ fontSize: 'clamp(2rem, 5vw, 3.25rem)' }}>
          Page <span className="gradient-text">Not Found</span>
        </h1>
        <p className="section-subtitle" style={{ maxWidth: '560px', margin: '0.75rem auto 0 auto' }}>
          The page you are looking for doesn&apos;t exist or has moved.
        </p>
      </section>
      <Link to="/" className="btn btn-primary">
        <ArrowLeft style={{ width: '16px', height: '16px' }} />
        <span>Back to Home</span>
      </Link>
    </div>
  );
};
