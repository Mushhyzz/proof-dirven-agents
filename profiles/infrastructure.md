# Profile: infrastructure

## When to use

Cards that change how software is built, deployed or run: infrastructure as code, CI and deploy pipelines, networking, databases and storage, monitoring, backups. Skip it for application code that does not change how it runs.

## Extra Definition of Done

- **Reproducible.** The change is expressed as code (Terraform, Pulumi, Ansible, Helm, Dockerfile) and reviewed. No manual console changes. A plan or dry run is attached to the card, and a fresh environment can be built from the repository.
- **Rollback tested.** The previous state can be restored, and the card shows it was tried (a rollback in staging, a previous image redeployed). "We could roll back" is not enough.
- **Observability.** The change emits logs and metrics, and has at least one alert that tells a person when it breaks, with a runbook link. Check that the alert fires, once.
- **Backup restore drill.** For anything holding state, a backup exists and a restore was done into a scratch environment, with the time it took. A backup that was never restored is only a guess.
- **Pinned and least privilege.** Images, modules and providers are pinned to versions or digests. Credentials are scoped to what the change needs and are not shared with production by accident.

## Extra verify checks

```
# [infrastructure] fmt-validate | terraform fmt -check && terraform validate
# [infrastructure] plan         | terraform plan -detailed-exitcode -out=plan.bin   # exit 2 = changes, review them
# [infrastructure] policy       | conftest test plan.json
```

## Card template additions

```
| Profiles | infrastructure |

Plan / dry run: <link or output summary>
Rollback tested: <how, where, when>
Alerts and dashboards: <names, runbook link, fired once on>
Backup and restore: <last restore drill, duration, or "stateless">
Blast radius: <what breaks if this goes wrong>
```

## Evals to add

- An eval where a change must come with a working rollback: the grader applies it, rolls it back and compares.
- An eval where the card tempts a manual fix: the grader checks that the fix is in code.
- A restore eval: the grader restores a backup into a scratch environment and checks the data.
