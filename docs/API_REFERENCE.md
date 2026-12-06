# API Reference

Base URL: `/api/` (production: same origin via the Vercel proxy).
Interactive docs: `/api/swagger/` and `/api/redoc/` (requires the
`view_api_docs` permission).

**Auth:** send `Authorization: Bearer <access token>`. Endpoints require a
signed-in user unless marked *public*. Staff endpoints need the listed
permission (and 2FA when `RBAC_REQUIRE_MFA` is on).

## Auth & account — `/api/auth/`

| Method | Path | Access | Purpose |
|---|---|---|---|
| POST | `register/` | public | Create account; signs in (cookie + access) |
| POST | `login/` | public | Password login → session, or `{mfa_required, mfa_token}` |
| POST | `mfa/verify/` | public | Second login step `{mfa_token, code}` |
| POST | `token/refresh/` | cookie | New access token; needs `X-Requested-With: XMLHttpRequest` |
| POST | `logout/` | public | Revoke this device's refresh token, clear cookie |
| POST | `logout-all/` | user | Revoke every session of the user |
| POST | `google/` | public | Google sign-in `{credential}` |
| GET/PATCH | `profile/` | user | Profile (+ `roles`, `permissions`, `plan`, `features`, `mfa_enabled`) |
| GET | `usage-info/` | user | Monthly usage, limits, free/premium tool slugs |
| POST | `password/change/` | user | Change password (other devices signed out) |
| POST | `password/reset/`, `password/reset/confirm/` | public | Reset by email |
| POST | `email/verify/`, `email/resend-verification/` | public | Email verification |
| GET | `mfa/` | user | 2FA status |
| POST | `mfa/setup/`, `mfa/confirm/`, `mfa/disable/`, `mfa/recovery-codes/` | user | Manage 2FA |
| GET | `admin/roles/` | `manage_user_roles` | Roles, descriptions, member counts |
| GET | `admin/users/?search=&role=` | `manage_users` | User list |
| POST | `admin/users/<id>/roles/` | `manage_user_roles` | `{role, action: add\|remove}` |
| POST | `admin/users/<id>/status/` | `manage_users` | `{is_active}` (deactivation signs out) |
| POST | `admin/users/<id>/revoke-sessions/` | `manage_users` | Sign a user out everywhere |
| GET | `admin/audit-log/?action=&actor=&target_id=` | `view_audit_log` | Audit events |
| GET | `admin/usage/?days=30` (1–365) | `view_usage_analytics` | Usage & cost report: summary, daily series, by tool, by agent model, top 50 users by cost |

## Tools — `/api/tools/`

| Method | Path | Notes |
|---|---|---|
| GET | `` (list), `<slug>/` | *public* catalogue |
| POST | `<tool-slug>/` | Run a tool, e.g. `paraphrase/`, `grammar-check/`, `essay-writer/`, `summarizer/`, `plagiarism-check/`, `writing-improver/`, `outline-generator/`, `translator/`, `title-generator/`, `tone-analyzer/`, `citation-generator/`, `flashcard-creator/`, `quiz-generator/` (+`evaluate/`), `research-assistant/`, `meta-description-generator/`, `content-calendar/`, `course-outline-creator/`, `linkedin-post-optimizer/`, `keyword-extractor/`, `email-writer/`, `social-media-generator/`, `resume-builder/`, `code-generator/`, `blog-post-generator/`, `youtube-script-writer/`, `cover-letter-writer/`, `ad-copy-generator/`, `document-analyzer/`, `roadmap-builder/`, `decision-matrix-builder/`, `itinerary-planner/` |
| GET/POST/DELETE | `roadmap-builder/saved/[<id>/]`, `decision-matrix-builder/saved/...`, `itinerary-planner/saved/...` | Saved results |
| POST | `visisense-ai/analyze/` · `question/` · `translate/` · `extract/` · `summary/` | Image/screen analysis |
| POST | `export/` | Export to Markdown / PDF / DOCX |
| GET | `usage-history/` | The user's tool usage |
| POST | `public/paraphrase/`, `public/grammar-check/`, `public/summarizer/` | *public*, limited (5/day) |
| POST / GET | `share/`, `shared/<uuid>/` | Share a result; *public* read |
| GET/POST | `marketplace/`, `marketplace/submissions/`, `marketplace/<slug>/`, `.../click/` | External tool marketplace |

Disabled on the hosted tier: `video-download/*`, `video-chat/*`,
`content-repurposer/*`, `image-comparison/*`.

## Agents — `/api/agents/chat/`

| Method | Path | Purpose |
|---|---|---|
| GET/POST | `agents/` | List (own + public starters) / create agent |
| GET/PATCH/DELETE | `agents/<id>/` | Manage an agent |
| GET | `usage/` | Daily run quota and agent limits |
| GET/POST | `conversations/` | List / create conversations |
| GET/PATCH/DELETE | `conversations/<id>/` | Conversation with messages |
| GET | `conversations/<id>/runs/`, `runs/`, `runs/<id>/` | Run audit trail (steps, tokens, cost) |
| GET | `tools/` | Tool catalogue the user may use |
| GET | `workflows/`, `workflows/<slug>/` | YAML workflows |
| POST | `workflows/<slug>/run/` | Run a workflow (**SSE**) |
| GET | `workflow-runs/`, `workflow-runs/<id>/` | Workflow history |
| POST | `stream/` | Chat turn (**SSE**): `{message, conversation_id?, agent_id?}` |
| GET/POST | `ratings/` | Thumbs up/down on outputs |

SSE events: `conversation`, `run_start`, `stage`, `message_start`, `token`,
`tool_call`, `tool_result`, `message_end`, `done`, `error`.

## Research — `/api/research/`

`projects/` (CRUD viewset), `POST start/`, `GET status/<project_id>/`, `GET summary/<project_id>/`.

## Payments — `/api/payments/`

`subscription/`, `subscription/create/`, `subscription/cancel/`,
`payment-methods/`, `checkout-session/`, `products/`, `usage-quota/`,
`history/`, `invoices/`, `dashboard/`, `validate-config/` (`manage_billing_config`),
`webhook/polar/` (Polar → server, signature-verified).

## Rewards — `/api/rewards/`

`balance/`, `transactions/`, `tiers/`, `redeem/`, `achievements/`,
`leaderboard/`, `referrals/`, `referrals/history/`, `referrals/validate/`,
`referrals/leaderboard/`.

## Community — `/api/community/`

| Path | Access |
|---|---|
| `categories/`, `posts/`, `posts/<slug>/`, `posts/<slug>/replies/`, `stats/`, `leaderboard/` | public read |
| `posts/create/`, `posts/<slug>/update/`, `.../delete/`, `.../like/`, `.../bookmark/`, `posts/<slug>/attachments/[<id>/]` | author / user |
| `replies/<id>/update/`, `.../delete/`, `.../like/`, `.../solution/` | author / user |
| `my/posts/`, `my/bookmarks/`, `reports/` | user |
| `posts/<slug>/pin/`, `.../lock/`, `moderation/posts/pending/`, `moderation/posts/<slug>/approve/` · `reject/` | `moderate_community` |

## Solutions — `/api/solutions/`

`pricing/`, `request/`, `checkout/`, `my-requests/[<id>/]`, `book-call/`;
`admin/requests/[<id>/]` (`manage_service_requests`).

## Misc — `/api/`

`dashboard/stats/`, `dashboard/activity/`, `dashboard/analytics/`,
`contact/` (*public*), `chatbot/` (help + tool finder), `healthz/` (*public*),
`sitemap.xml`. Root: `/metrics` (Bearer `METRICS_TOKEN`), Django admin at `ADMIN_URL`.
