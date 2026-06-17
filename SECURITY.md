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

- Preferred: open a **private** GitHub Security Advisory on this
  repository — `Security` tab → `Report a vulnerability`. This goes
  directly to the maintainer and stays private.
- Fallback: contact `@killpathic` via the email on the GitHub profile.

Expect an acknowledgement within 7 days. Fixes are coordinated on a
private branch and disclosed once a patched release is tagged.

## Supported versions

| Version  | Supported |
|----------|-----------|
| `main`   | yes       |
| `v0.1.x` | yes       |
| `< v0.1` | no        |

Patch releases land on `main` and are tagged `v0.1.x`. Older minors are
not maintained.
