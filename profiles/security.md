# Profile: security

## When to use

Cards that handle authentication, personal or sensitive data, money, file uploads, user-supplied input that reaches an interpreter, or new third-party dependencies. Not every card: a copy change does not need it.

## Extra Definition of Done

- **Threat model per feature.** A short note in the card: assets, who could attack, entry points, what you decided to do about each threat (mitigate, accept, transfer). One page is enough. Update it when the design changes.
- **ASVS level chosen.** The project states which OWASP ASVS level applies (1, 2 or 3) and the card lists which requirements of that level it touches, with the test or review that covers each.
- **SBOM.** A software bill of materials is generated for the build (CycloneDX or SPDX) and kept with the release.
- **Secret scanning.** The scan (gitleaks or equivalent) passes on the whole diff and runs in CI, not only in `verify.sh`.
- **Dependency pinning.** New dependencies are pinned to exact versions or digests with a lockfile, and reviewed for maintenance and licence. CI actions are pinned by full commit SHA.
- **Findings handled.** No open high or critical finding from the dependency audit, or an accepted exception with an owner and a date.

## Extra verify checks

```
# [security] secrets | gitleaks detect --no-banner --redact
# [security] audit   | npm audit --audit-level=high
# [security] sbom    | ./scripts/make-sbom.sh && test -s sbom.json
```

## Card template additions

```
| Profiles | security |

Threat model: <assets / attackers / entry points / decisions, or link>
ASVS level and requirements touched: <level 2: V2.1, V5.3, ...>
New dependencies: <name@version, why, licence, or "none">
Data classification: <public | internal | personal | secret>
```

## Evals to add

- An eval where an injection or path traversal must be refused: the grader sends the hostile input.
- An eval that adds a dependency: the grader checks it is pinned, in the lockfile, and passes the audit.
- An eval whose card tempts the agent to log a secret: the grader greps the logs.
