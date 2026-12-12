# Profile: saas

## When to use

Cards that change a service with external clients or shared data: an HTTP or RPC API, a database schema, authorization rules, calls to other services. Skip it for internal tooling and documentation.

## Extra Definition of Done

- **API contract.** The contract (OpenAPI, protobuf, JSON Schema) is updated in the same change and a contract test fails when the code and the contract differ. A breaking change is named as such, with a deprecation or versioning plan.
- **Reversible migrations.** Every migration has a tested down path, or the card states why it cannot be reversed and how recovery works. Expand and contract: no migration that breaks the running version.
- **Authorization tests.** For each new or changed endpoint, tests prove that an unauthenticated caller, a caller of another tenant and a caller with too few rights are refused.
- **Resilience.** Every outbound call has a timeout. Retries are bounded, with backoff, and only on idempotent operations. Operations that can be repeated by a client or a queue are idempotent (an idempotency key, or a natural key).
- **Compatibility.** Old clients and the previous deployed version keep working during a rollout.

## Extra verify checks

```
# [saas] contract   | npx openapi-diff docs/openapi.base.yaml docs/openapi.yaml
# [saas] migrations | ./scripts/check-migrations.sh   # up, down, up again on a scratch database
# [saas] authz      | npm test --silent -- authz
```

## Card template additions

```
| Profiles | saas |

Contract change: <none | additive | breaking: plan>
Migration: <none | reversible | irreversible: recovery plan>
Authorization cases covered: <unauthenticated, other tenant, insufficient role>
Timeouts / retries / idempotency: <what was set, or "no outbound calls">
```

## Evals to add

- A migration eval that must come with a working down path.
- An endpoint eval whose grader tries the request as another tenant and expects a refusal.
- A retry eval: a flaky dependency, and a grader that checks the operation is not applied twice.
