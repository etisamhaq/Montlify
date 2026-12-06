// Sentry setup. Imported first in index.tsx so it runs before the app.
// No-op when REACT_APP_SENTRY_DSN is empty (e.g. local dev without a DSN).
import React from 'react';
import * as Sentry from '@sentry/react';
import {
  createRoutesFromChildren,
  matchRoutes,
  useLocation,
  useNavigationType,
} from 'react-router-dom';

const dsn = process.env.REACT_APP_SENTRY_DSN;
const isProduction = process.env.NODE_ENV === 'production';

if (dsn) {
  Sentry.init({
    dsn,
    environment: process.env.REACT_APP_SENTRY_ENVIRONMENT || (isProduction ? 'production' : 'development'),
    // Vercel exposes the commit SHA at build time; ties errors to a deploy.
    release: process.env.REACT_APP_SENTRY_RELEASE || process.env.REACT_APP_VERCEL_GIT_COMMIT_SHA || undefined,
    integrations: [
      Sentry.reactRouterV7BrowserTracingIntegration({
        useEffect: React.useEffect,
        useLocation,
        useNavigationType,
        createRoutesFromChildren,
        matchRoutes,
      }),
      // Logs are on by default in SDK v11; also forward console.warn/error.
      Sentry.consoleLoggingIntegration({ levels: ['warn', 'error'] }),
    ],
    // All traces locally, 10% in production.
    tracesSampleRate: isProduction ? 0.1 : 1.0,
    // Only same-origin /api calls (proxied to Django by Vercel) get trace
    // headers. Cross-origin calls (direct SSE to Render) are left alone so
    // they don't trigger CORS preflight failures.
    tracePropagationTargets: [/^\/api\//],
  });
}

export { Sentry };
