import { useEffect } from 'react';

const BASE_TITLE = 'Montlify';

/**
 * Sets the document <title> when a page mounts.
 * Usage: usePageTitle('Dashboard') → "Dashboard — Montlify"
 *        usePageTitle() → "Montlify"
 */
export function usePageTitle(title?: string) {
  useEffect(() => {
    document.title = title ? `${title} — ${BASE_TITLE}` : BASE_TITLE;
    return () => {
      document.title = BASE_TITLE;
    };
  }, [title]);
}
