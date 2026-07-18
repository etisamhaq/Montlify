# Security Policy

We take the security of Montlify and its users seriously. Thank you for helping keep the project and its community safe.

## Supported Versions

Montlify is a continuously deployed web application. Only the code currently running on `main` (and thus in production) is supported. Please base any report on the latest `main`.

| Version        | Supported          |
| -------------- | ------------------ |
| `main` (latest)| :white_check_mark: |
| Older commits  | :x:                |

## Reporting a Vulnerability

**Please do not report security vulnerabilities through public GitHub issues, discussions, or pull requests.**

Instead, report them privately by either:

- Emailing **montlify.tech@gmail.com**, or
- Using GitHub's [private vulnerability reporting](https://docs.github.com/en/code-security/security-advisories/guidance-on-reporting-and-writing-information-about-vulnerabilities/privately-reporting-a-security-vulnerability) ("Report a vulnerability" under the repository's **Security** tab), once the repo is public.

Please include as much of the following as you can:

- Type of issue (e.g. auth bypass, injection, XSS, SSRF, secret exposure)
- Affected component / endpoint / file and the relevant version or commit
- Step-by-step instructions to reproduce
- Proof-of-concept, if available
- Impact — what an attacker could achieve

## What to Expect

- **Acknowledgement** within **3 business days**.
- An assessment and a plan/timeline for a fix, typically within **10 business days**.
- Progress updates as we work toward a resolution, and notification when it ships.
- Credit for the disclosure if you'd like it (let us know how you'd like to be named).

## Disclosure Policy

We follow **coordinated disclosure**. Please give us a reasonable opportunity to release a fix before any public disclosure. We will work with you to determine an appropriate timeline and will not pursue or support legal action against researchers who:

- Act in good faith and avoid privacy violations, data destruction, and service degradation
- Do not access or modify data beyond what is necessary to demonstrate the issue
- Give us reasonable time to remediate before disclosing publicly

## Scope

In scope:

- The Montlify web application (backend API and React frontend)
- Authentication, authorization, and payment flows
- Handling of user content and secrets

Out of scope:

- Third-party services we depend on (Groq, Supabase, Render, Vercel, Polar) — report those to the respective vendor
- Denial-of-service / volumetric attacks
- Findings that require physical access or a compromised user device
- Best-practice suggestions without a demonstrable security impact

## Handling of Secrets

Never include real credentials, API keys, or personal data in issues, PRs, or reports. If you discover an exposed secret, report it privately as above and do **not** use it.
