# Frontend (React)

`frontend/` — React 19 + TypeScript (Create React App), Tailwind CSS,
TanStack Query, Zustand, React Router 7, Framer Motion.

## Layout

```
frontend/src/
├── App.tsx              routes (all pages lazy-loaded), auth bootstrap
├── config/brand.ts      brand, pricing display, Polar product IDs
├── services/
│   ├── session.ts       in-memory access token + cookie refresh (single-flight)
│   ├── api.ts           axios client: auth header, 401 → refresh → retry, cold-start retries
│   ├── auth.ts          login/register/2FA/password/Google, 2FA management
│   ├── agents.ts        agents/conversations API + SSE stream parser
│   ├── admin.ts         users & roles, audit log APIs
│   ├── community.ts, chatbot.ts, analytics.ts, queryClient.ts
├── store/authStore.ts   Zustand: user, isAuthenticated, 2FA challenge, logout(-all)
├── hooks/
│   ├── useAgentChat.ts  reducer driving the streaming chat UX
│   ├── usePermissions.ts can(), canAny(), hasRole() — UI hints from /me
│   ├── useAuthCheck.ts, usePageTitle.ts
├── components/
│   ├── tools/           one component per tool + ToolInput / ToolOutput
│   ├── agents/AgentFlow.tsx  live timeline of agent stages
│   ├── security/TwoFactorSettings.tsx  2FA + "sign out everywhere"
│   ├── RequirePermission.tsx  route/section guard
│   ├── PrivateRoute.tsx, Header.tsx (admin menu), ChatBot.tsx, ...
├── pages/               Home, Tools, ToolPage, Agents, AgentPage (/chat), Dashboard,
│                        Profile (settings), Pricing, community/*, solutions/*, admin/*
└── __tests__/           Jest + React Testing Library
```

## Routing

- Public: `/`, `/pricing`, `/features`, `/tool/:slug` (landing), `/try-tools`,
  `/community`, `/community/post/:slug`, `/solutions/*`, `/shared/:shareId`, blog, legal.
- Auth: `/login` (incl. 2FA step), `/register`, `/forgot-password`,
  `/reset-password`, `/verify-email`.
- Signed-in (`PrivateRoute`): `/dashboard`, `/tools`, `/tools/:slug`, `/history`,
  `/agents`, `/chat`, `/profile`, `/referrals`, `/marketplace`, community editing.
- Staff (`RequirePermission`): `/admin/users`, `/admin/audit-log`, `/admin/usage` (usage & costs),
  `/admin/service-requests`.

## Session handling

- After login the **access token lives only in memory** (`session.ts`); the
  refresh token is an httpOnly cookie the JavaScript can't read.
- On page load `App` calls `fetchUser()`; the axios request interceptor sees no
  access token, calls `session.refresh()` (cookie), then sends the request.
- On `401` the response interceptor refreshes once and retries; if refresh fails
  the session is cleared and the user is sent to `/login`.
- Refreshes are de-duplicated; a failed refresh retries once after 400 ms
  because another tab may have just rotated the cookie.
- `localStorage.mt_session` is only a non-secret "a session probably exists" hint.
- Tokens from older builds (`access_token` / `refresh_token` in localStorage)
  are migrated to the cookie once and deleted.

## Permissions in the UI

`/api/auth/profile/` returns `roles`, `permissions`, `plan`, `features`,
`mfa_enabled`. Use `usePermissions().can('moderate_community')` to show
controls and `<RequirePermission anyOf={[...]}>` for pages. These are display
hints only — the API checks every request.

## Agent chat streaming

`services/agents.ts → streamChat()` POSTs with `fetch` (EventSource can't POST),
parses `event:` / `data:` frames, and calls handlers; `useAgentChat` turns them
into messages and stage state. Streams use `REACT_APP_STREAM_API_URL` when set
(direct to the API host) or the normal API URL.

## Environment variables (build time)

| Variable | Purpose |
|---|---|
| `REACT_APP_API_URL` | API base. Production: `/api` (Vercel proxy). Local: `http://localhost:8000/api` |
| `REACT_APP_STREAM_API_URL` | Optional direct API host for SSE streams |
| `REACT_APP_GOOGLE_CLIENT_ID` | Google sign-in |
| `REACT_APP_POLAR_PRO_PRODUCT_ID` / `_PRICE_ID` | Checkout |
| `REACT_APP_SITE_URL`, `REACT_APP_CONTACT_EMAIL`, `REACT_APP_BOOK_CALL_URL` | Brand links |

CRA bakes these in at build time — redeploy after changing them.

## Commands

```bash
npm start                                    # dev server on :3000
CI=true npx react-scripts test --watchAll=false
npx tsc --noEmit -p .                        # type check
npm run build                                # production build
```
