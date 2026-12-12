# Profiles

The core method (the [ten-step loop](../docs/loop.md), the [six layers](../docs/layers.md)) is **stable and mandatory**. Profiles are **optional add-ons** that raise the bar for a kind of work, instead of adding more layers. A card opts in with a `Profiles:` field.

| Profile | Extra requirements |
|---|---|
| [saas](saas.md) | API contracts, reversible migrations, authorization tests, timeouts, retries and idempotency |
| [security](security.md) | threat model per feature, chosen OWASP ASVS level, SBOM, secret scanning, pinned dependencies |
| [frontend](frontend.md) | design system tokens and components, responsive breakpoints, visual regression, WCAG accessibility, UX review |
| [ai-agents](ai-agents.md) | evals, traces, cost per task, output quality graders, prompt and version tracking |
| [infrastructure](infrastructure.md) | reproducible IaC, tested rollback, logs, metrics and alerts, a backup restore drill |

## Do not impose every control on every small task

A profile applies to the cards that need it. A typo fix in a SaaS repository does not need a threat model. Enable a profile when the card touches what the profile protects (a migration, an auth rule, a UI flow, a prompt, a deploy). When in doubt, ask whether the extra control would have caught a real defect on this card. If not, leave it out. Two or three profiles on one card is already a lot.

The core loop never goes away: red test, verify, fresh review. Profiles add Definition of Done items, verify checks and evals on top of it. They never replace a core step.

## How to enable

1. **On the card.** Add a `Profiles:` line in the card header table (see [templates/card.md](../templates/card.md)), for example `| Profiles | saas, security |`, or `none`. The card's acceptance criteria then include the profile's extra Definition of Done items, which you copy into the card.
2. **In verify.** `scripts/verify.sh` runs extra checks only for enabled profiles. In `scripts/verify.conf`, prefix a line with the profile name in brackets:

   ```
   [saas] migrations-reversible | ./scripts/check-migrations.sh
   [security] sbom | ./scripts/make-sbom.sh
   ```

   Core lines (no prefix) always run. Active profiles come from, in order: `--profiles saas,security` (`--profiles none` for no profile), the `PROFILES` environment variable, then a `PROFILES=` line in `scripts/verify.conf` for a project default. When `scripts/orchestrate.py` runs a card, it passes the card's `Profiles:` field to verify as `PROFILES`. A card that says `Profiles: none` falls back to the project default line, if any.
3. **In evals.** Each profile lists evals worth adding to [`evals/`](../evals/README.md). Add them only for the profiles your project really uses, and keep the whole set small.

Each profile file has the same sections: when to use it, extra Definition of Done, extra verify checks (ready to paste into `verify.conf`, commented out), card template additions, and evals to add. The commands in the verify lines are placeholders to adapt to your stack.
