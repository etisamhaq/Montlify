import { useEffect } from 'react';

const BASE_TITLE = 'Montlify';
const DEFAULT_DESCRIPTION = 'Montlify — the all-in-one AI platform. 38+ AI tools, AI agents, and automation for writing, research, learning, and business. From $12/month.';

/**
 * Sets the document <title> and optional meta description when a page mounts.
 * Usage: usePageTitle('Dashboard', 'View your writing activity and analytics.')
 *        usePageTitle('Dashboard') → "Dashboard — Montlify"
 *        usePageTitle() → "Montlify"
 */
export function usePageTitle(title?: string, description?: string) {
  useEffect(() => {
    document.title = title ? `${title} — ${BASE_TITLE}` : BASE_TITLE;

    // Set or update meta description
    const metaDesc = description || DEFAULT_DESCRIPTION;
    let metaTag = document.querySelector('meta[name="description"]');
    if (!metaTag) {
      metaTag = document.createElement('meta');
      metaTag.setAttribute('name', 'description');
      document.head.appendChild(metaTag);
    }
    metaTag.setAttribute('content', metaDesc);

    return () => {
      document.title = BASE_TITLE;
      if (metaTag) {
        metaTag.setAttribute('content', DEFAULT_DESCRIPTION);
      }
    };
  }, [title, description]);
}
