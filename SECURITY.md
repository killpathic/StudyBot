# Security Policy

## Scope

StudyBot is an educational MLOps project. It is not production software and
should not be deployed to handle real student data without further hardening.

In-scope concerns:

- Secret leakage (API keys, tokens) committed to the repository.
- Prompt-injection or jailbreak that defeats the scope guard.
- PDF parsing vulnerabilities in ingestion.
- Dependency vulnerabilities surfaced by `bandit`, Dependabot, or GitHub
  Advanced Security.
- Container hardening issues (root user, exposed ports, secret mounts).

Out of scope:

- Denial of service from local resource exhaustion.
- Issues that require physical access to the maintainer's laptop.
- Findings against third-party services (DeepSeek, OpenAI, ChromaDB) — please
  report those upstream.

## Reporting a vulnerability

Please do not open a public issue for security problems.

- Email a maintainer: see the GitHub profiles of `@killpathic` or `@yassinefartassi`.
- Or open a **private** GitHub Security Advisory on this repository
  (`Security` tab → `Report a vulnerability`).

Expect an acknowledgement within 7 days. Fixes are coordinated through a
private branch and disclosed once a patched release is tagged.

## Supported versions

Only `main` is supported. There are no released versions yet.
