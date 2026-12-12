<p align="center">
  <img src="docs/assets/banner.fr.svg" alt="proof-driven-agents" width="100%">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/license-MIT-14b8a6?labelColor=0f172a&style=flat-square" alt="license: MIT"> <img src="https://img.shields.io/badge/Claude_Code-ready-7c3aed?labelColor=0f172a&style=flat-square" alt="Claude Code ready"> <img src="https://img.shields.io/badge/method-proof--driven-2563eb?labelColor=0f172a&style=flat-square" alt="method: proof-driven"> <img src="https://img.shields.io/badge/PRs-welcome-ec4899?labelColor=0f172a&style=flat-square" alt="PRs welcome"> <img src="https://img.shields.io/badge/template-use_this_template-f59e0b?labelColor=0f172a&style=flat-square" alt="template">
</p>

<p align="center">
  <a href="#why">Pourquoi</a> · <a href="#loop">Boucle</a> · <a href="#layers">Couches</a> · <a href="#rules">Règles</a> · <a href="#start">Démarrer</a> · <a href="#adoption">Adoption</a> · <a href="#profiles">Profils</a> · <a href="#map">Plan</a> · <a href="#faq">FAQ</a> · <a href="#roadmap">Feuille de route</a>
</p>

<p align="center">
  <a href="README.md">English</a> · <a href="docs/method.md">Méthode</a> · <a href="docs/method.pdf">Résumé en une page (PDF)</a> · <a href="LICENSE">Licence MIT</a>
</p>

Un dépôt modèle pour les projets logiciels développés avec Claude Code, où le travail d'un agent ne compte qu'une fois **prouvé**. « Terminé » veut dire un test qui échouait et qui passe maintenant, une sortie de commande que l'on peut lire, et le verdict d'un relecteur qui n'a jamais vu le raisonnement de l'auteur. La méthode tient en une boucle de dix étapes et six couches de pratiques. L'environnement l'impose par des règles de permission, un hook de garde, des scripts de vérification et des gabarits, pour ne pas dépendre de la bonne volonté de l'agent.

> *Un agent ne gagne pas la confiance parce qu'il est rapide ou convaincant, mais parce que son travail peut être vérifié.*

![Vue d'ensemble : la boucle de dix étapes, les six couches et les six règles d'or](docs/assets/method-overview.png)

> [!TIP]
> **Utiliser ce modèle.** Sur GitHub, cliquez sur **Use this template** → *Create a new repository*. Vous obtenez une copie de cette arborescence avec un historique neuf. Suivez ensuite [Démarrer en 10 minutes](#start).

## <a id="why"></a><img src="docs/assets/icons/section-why.svg" width="22" height="22" align="top" alt=""> Pourquoi

Les agents de code sont rapides et convaincants, et c'est justement le problème. Un agent peut annoncer que les tests passent sans les avoir lancés, écrire un test qui passe avant que la fonctionnalité existe, ou modifier en silence des fichiers qu'on ne lui avait pas confiés. Lui demander d'être prudent ne règle rien. Ce modèle installe le réflexe inverse : chaque étape laisse une preuve, un autre agent vérifie cette preuve, et ce qui est dangereux est bloqué par un mécanisme plutôt que par une phrase dans un prompt.

## <a id="loop"></a><img src="docs/assets/icons/section-loop.svg" width="22" height="22" align="top" alt=""> La boucle

![La boucle de dix étapes](docs/assets/loop.svg)

Chaque carte (une unité de travail) passe par dix étapes. Une étape ne démarre que lorsque la précédente a produit sa preuve.

| | # | Étape | Preuve exigée avant de continuer |
|:-:|:-:|-------|----------------------------------|
| <img src="docs/assets/icons/step-01-specify.svg" width="20" height="20" align="top" alt=""> | 1 | **Spécifier** | Des critères d'acceptation qu'un test ou une commande peut vérifier |
| <img src="docs/assets/icons/step-02-plan.svg" width="20" height="20" align="top" alt=""> | 2 | **Planifier** | Étapes, fichiers touchés et risques, validés par un humain ou l'architecte |
| <img src="docs/assets/icons/step-03-red-test.svg" width="20" height="20" align="top" alt=""> | 3 | **Test rouge** | Une sortie de test qui échoue *sur une assertion*, pas sur une erreur d'import ou de configuration |
| <img src="docs/assets/icons/step-04-code.svg" width="20" height="20" align="top" alt=""> | 4 | **Coder** | La plus petite modification qui fait passer le test, dans le périmètre de la carte |
| <img src="docs/assets/icons/step-05-verify.svg" width="20" height="20" align="top" alt=""> | 5 | **Vérifier** | `scripts/verify.sh` affiche `VERIFY: PASS` (périmètre, secrets, types, lint, tests) |
| <img src="docs/assets/icons/step-06-review.svg" width="20" height="20" align="top" alt=""> | 6 | **Relire** | Le verdict d'un relecteur au contexte neuf : passe 1 conformité, passe 2 qualité |
| <img src="docs/assets/icons/step-07-fix.svg" width="20" height="20" align="top" alt=""> | 7 | **Corriger** | Les remarques sont traitées. Après deux échecs, on repart dans un contexte neuf, la cause écrite |
| <img src="docs/assets/icons/step-08-commit.svg" width="20" height="20" align="top" alt=""> | 8 | **Committer** | Des commits petits, sur un seul sujet. Le test et l'implémentation peuvent être séparés |
| <img src="docs/assets/icons/step-09-integrate.svg" width="20" height="20" align="top" alt=""> | 9 | **Intégrer** | La suite complète passe sur la branche d'intégration avant d'arriver sur `main` |
| <img src="docs/assets/icons/step-10-learn.svg" width="20" height="20" align="top" alt=""> | 10 | **Apprendre** | Un piège rencontré deux fois devient une règle locale, gardée seulement si les évals s'améliorent |

Détails, gestion des échecs et exemples : [docs/loop.md](docs/loop.md) (en anglais).

## <a id="layers"></a><img src="docs/assets/icons/section-layers.svg" width="22" height="22" align="top" alt=""> Les six couches

![Les six couches](docs/assets/layers.svg)

> [!IMPORTANT]
> Chaque couche repose sur celle du dessous. Quand la couche inférieure manque, celle du dessus échoue, souvent sans que personne ne le remarque.

<table>
<tr><td width="40" align="center"><img src="docs/assets/icons/layer-1-foundation.svg" width="26" height="26" align="top" alt=""></td><td><b>1. Socle</b></td><td>tout est versionné, sauvegarde hors de la machine, secrets hors du dépôt, dépendances figées, environnement reproductible.</td></tr>
<tr><td width="40" align="center"><img src="docs/assets/icons/layer-2-instructions.svg" width="26" height="26" align="top" alt=""></td><td><b>2. Consignes</b></td><td>un contexte en couches (global → projet → dossier → rôle), un <code>CLAUDE.md</code> court, des skills chargées à la demande, et des hooks qui imposent ce qui compte vraiment.</td></tr>
<tr><td width="40" align="center"><img src="docs/assets/icons/layer-3-loop.svg" width="26" height="26" align="top" alt=""></td><td><b>3. Boucle</b></td><td>les dix étapes ci-dessus, sur chaque carte.</td></tr>
<tr><td width="40" align="center"><img src="docs/assets/icons/layer-4-orchestration.svg" width="26" height="26" align="top" alt=""></td><td><b>4. Orchestration</b></td><td>plusieurs agents sans collision. Une file priorisée, un verrou par carte, des périmètres disjoints, un fichier STOP et la reprise après une panne.</td></tr>
<tr><td width="40" align="center"><img src="docs/assets/icons/layer-5-measurement.svg" width="26" height="26" align="top" alt=""></td><td><b>5. Mesure</b></td><td>des évals rejouables qui montrent si une modification de la méthode a vraiment aidé.</td></tr>
<tr><td width="40" align="center"><img src="docs/assets/icons/layer-6-human.svg" width="26" height="26" align="top" alt=""></td><td><b>6. Humain</b></td><td>décide, valide, et garde la main sur l'irréversible (déploiements, suppressions, dépenses).</td></tr>
</table>

Plus de détails : [docs/layers.md](docs/layers.md).

## <a id="rules"></a><img src="docs/assets/icons/section-rules.svg" width="22" height="22" align="top" alt=""> Six règles d'or

<table>
<tr><td width="33%" valign="top" align="center"><img src="docs/assets/icons/rule-1-one-place.svg" width="36" height="36" align="top" alt=""><br><b>Une consigne, un endroit</b><br>Chaque consigne va au niveau le plus local qui fonctionne, et <code>CLAUDE.md</code> reste court.</td><td width="33%" valign="top" align="center"><img src="docs/assets/icons/rule-2-prove-output.svg" width="36" height="36" align="top" alt=""><br><b>Prouver par la sortie</b><br>On croit la sortie des commandes, jamais l'agent quand il affirme que ça marche.</td><td width="33%" valign="top" align="center"><img src="docs/assets/icons/rule-3-test-first.svg" width="36" height="36" align="top" alt=""><br><b>Le test avant le code</b><br>Le test doit d'abord échouer, et échouer parce que le comportement manque.</td></tr>
<tr><td width="33%" valign="top" align="center"><img src="docs/assets/icons/rule-4-one-scope.svg" width="36" height="36" align="top" alt=""><br><b>Un agent, un périmètre</b><br>Des fichiers disjoints, son propre worktree, une carte réservée.</td><td width="33%" valign="top" align="center"><img src="docs/assets/icons/rule-5-keep-measured.svg" width="36" height="36" align="top" alt=""><br><b>Garder ce qui mesure mieux</b><br>Une règle nouvelle ne reste que si les évals s'améliorent.</td><td width="33%" valign="top" align="center"><img src="docs/assets/icons/rule-6-human-irreversible.svg" width="36" height="36" align="top" alt=""><br><b>L'irréversible reste humain</b><br>Déploiements, suppressions, dépenses et réécritures d'historique passent par une personne.</td></tr>
</table>

## <a id="start"></a><img src="docs/assets/icons/section-start.svg" width="22" height="22" align="top" alt=""> Démarrer en 10 minutes

Prérequis : `git`, `bash`, `python3` (utilisé par le hook de garde) et Claude Code.

1. **Utilisez ce modèle**, puis clonez votre nouveau dépôt.
2. **Modifiez `CLAUDE.md`.** Remplacez chaque `<placeholder>` par le nom, la pile technique et les commandes de votre projet. Gardez le fichier sous 60 lignes environ.
3. **Adaptez les scripts.** Mettez votre vraie commande de test dans `scripts/preflight.conf` (`BASE_TEST_CMD`) et vos commandes de types, de lint et de tests dans `scripts/verify.conf`.
4. **Lancez le préflight.**
   ```bash
   ./scripts/preflight.sh      # READY, ou BLOCKED avec la raison
   bash tests/test_guard.sh    # prouve que le hook de garde bloque ce qu'il doit
   ```
5. **Écrivez votre première carte.** Copiez `templates/card.md` dans un dossier `cards/` (ou dans votre outil de tickets), remplissez les critères d'acceptation et le périmètre, puis demandez à Claude Code de la traiter avec les skills `spec`, `red-test` et `verify`. Terminez avec l'agent `reviewer`.

> [!NOTE]
> Pour confiner un agent à une partie de l'arborescence, listez les chemins autorisés dans `.claude/scope.txt` (voir [examples/scope.txt](examples/scope.txt)). Le hook de garde refuse alors toute écriture en dehors, et `scripts/verify.sh` rejette un diff qui déborde.

> [!WARNING]
> Le hook de garde est une **première barrière, pas un bac à sable**. Ajoutez des règles `permissions.deny` et une vraie isolation : conteneur ou devcontainer (exemple dans [.devcontainer/devcontainer.json](.devcontainer/devcontainer.json)), utilisateur séparé, un worktree par carte. Voir [SECURITY.md](SECURITY.md).

## <a id="adoption"></a><img src="docs/assets/icons/section-adoption.svg" width="22" height="22" align="top" alt=""> Parcours d'adoption

![Parcours d'adoption](docs/assets/adoption.svg)

| Quand | Quoi | Preuve que c'est en place |
|-------|------|---------------------------|
| Jour 1 | Git dès la première ligne ; secrets hors du dépôt ; sauvegarde hors machine | `git log` existe ; `.gitignore` couvre `.env*` ; une restauration a été essayée une fois |
| Jour 1 | Environnement figé | Fichiers de verrouillage versionnés ; un clone neuf compile |
| Jour 2 | Consignes : `CLAUDE.md`, permissions, MCP minimal | `CLAUDE.md` sous 60 lignes ; `.claude/settings.json` relu |
| Jour 2 | Hooks de garde | `bash tests/test_guard.sh` au vert |
| Jour 3 | La boucle sur une vraie carte, relue par un agent neuf | Une carte avec sortie rouge, `VERIFY: PASS` et un verdict de relecture |
| Semaine 2 | Travail en parallèle : skills, sous-agents, worktrees, STOP | Deux cartes menées en même temps sans toucher les mêmes fichiers |
| Semaine 2 | Mesure : 5 à 10 évals | Un tableau de référence dans `evals/` |

Voir [docs/adoption.md](docs/adoption.md).

## <a id="profiles"></a><img src="docs/assets/icons/section-profiles.svg" width="22" height="22" align="top" alt=""> Profils

Le noyau (boucle et couches) reste stable et obligatoire. Plutôt que d'ajouter des couches, des **profils optionnels** ajoutent des exigences aux cartes qui en ont besoin. Une carte s'y inscrit avec un champ `Profiles:` ; `scripts/verify.sh` lance alors les contrôles supplémentaires du profil (lignes `[profil]` dans `scripts/verify.conf`).

| Profil | Exigences supplémentaires |
|---|---|
| [saas](profiles/saas.md) | contrats d'API, migrations réversibles, tests d'autorisation, délais d'attente, reprises et idempotence |
| [security](profiles/security.md) | modèle de menaces par fonctionnalité, niveau OWASP ASVS choisi, SBOM, détection de secrets, dépendances épinglées |
| [frontend](profiles/frontend.md) | tokens et composants du design system, points de rupture responsive, tests de régression visuelle, accessibilité WCAG, revue UX |
| [ai-agents](profiles/ai-agents.md) | évals, traces, coût par tâche, vérificateurs de qualité de sortie, suivi des prompts et des versions |
| [infrastructure](profiles/infrastructure.md) | IaC reproductible, retour arrière testé, journaux, métriques et alertes, exercice de restauration de sauvegarde |

N'imposez pas tous les contrôles à chaque petite tâche : un profil s'applique aux cartes qui touchent ce qu'il protège. Voir [profiles/README.md](profiles/README.md) (en anglais).

## <a id="map"></a><img src="docs/assets/icons/section-map.svg" width="22" height="22" align="top" alt=""> Plan du dépôt

```
.
├── CLAUDE.md                    consignes du projet (remplacer les placeholders)
├── .claude/
│   ├── settings.json            permissions allow/deny + branchement du hook de garde
│   ├── hooks/guard.sh           garde PreToolUse : git destructif, rm, curl|sh, secrets, périmètre
│   ├── skills/                  spec, red-test, verify, review-two-pass
│   └── agents/                  reviewer (contexte neuf), architect (cartes, décisions)
├── scripts/
│   ├── preflight.sh / .conf     l'environnement permet-il de commencer une carte ?
│   ├── verify.sh / .conf        preuve scriptée : périmètre, secrets, contrôles, diff stat
│   ├── orchestrate.py           exécuteur de la file de cartes (+ orchestrate.conf à la racine)
│   └── evals.py                 exécuteur d'évals et tableau de comparaison (+ evals.conf à la racine)
├── tests/                       test_guard.sh (hook de garde), test_orchestrate.py, test_evals.py, test_verify.py
├── profiles/                    ajouts optionnels par carte : saas, security, frontend, ai-agents, infrastructure
├── .devcontainer/               exemple de conteneur minimal (isolation, pas le hook de garde)
├── templates/                   carte, décision (ADR), journal DECISIONS, éval
├── evals/                       tâches de référence rejouables (README + exemple ; results/ de l'exécuteur)
├── examples/                    CLAUDE.md par dossier, scope.txt, cartes d'exemple
├── docs/                        méthode, boucle, couches, orchestration, mesure, adoption, FAQ
│   ├── method.pdf               résumé en une page
│   └── assets/                  schémas (sources Typst dans assets/src, build.sh)
└── .github/                     CI (sans action tierce), modèles d'issues
```

## <a id="faq"></a><img src="docs/assets/icons/section-faq.svg" width="22" height="22" align="top" alt=""> FAQ

<details>
<summary><b>Est-ce que ça coûte plus de tokens ?</b></summary>

Par carte, oui. Le test rouge, la vérification et la relecture séparée ont un coût. Le pari, c'est que moins de cartes seront rouvertes et que l'humain passera moins de temps à réparer. Ne le croyez pas sur parole : mesurez-le avec les évals décrites dans [docs/measuring.md](docs/measuring.md), en comparant la réussite au premier passage, le taux de réouverture et le coût par tâche.

</details>

<details>
<summary><b>Quels modèles ?</b></summary>

La méthode ne dépend d'aucun modèle en particulier. Un partage courant consiste à prendre un modèle plus puissant pour planifier et relire et un modèle plus rapide pour écrire le code, mais vérifiez votre propre partage avec vos évals.

</details>

<details>
<summary><b>Quand ne pas l'utiliser ?</b></summary>

Pour les prototypes jetables, les scripts ponctuels ou les explorations dont le seul but est d'apprendre. Là, la preuve coûte plus cher que les défauts qu'elle éviterait. Gardez quand même la couche Socle.

</details>

Plus de questions : [docs/faq.md](docs/faq.md).

## <a id="roadmap"></a><img src="docs/assets/icons/section-roadmap.svg" width="22" height="22" align="top" alt=""> Feuille de route

- **0.1** : méthode, documentation, schémas, hook de garde avec tests, scripts preflight et verify, skills, agents, gabarits, CI.
- **0.2** : l'orchestrateur, `scripts/orchestrate.py`, qui fait tourner la file de cartes avec verrous, worktrees, STOP, pause sur limite d'usage, reprise après panne et preuve exigée, comme décrit dans [docs/orchestration.md](docs/orchestration.md).
- **0.3** : l'exécuteur d'évals, `scripts/evals.py`, qui rejoue `evals/` dans des worktrees temporaires, lance les vérificateurs `k` fois et produit le tableau de comparaison avec un verdict garder, rejeter ou non concluant, comme décrit dans [docs/measuring.md](docs/measuring.md).
- **0.4 (cette version)** : profils (`profiles/`) et durcissement : STOP vérifié entre les étapes, verrous à battement de cœur, reprise complète après panne (fichiers non suivis compris), hook de garde documenté comme première barrière et non comme bac à sable, écart type dans la comparaison d'évals.

## <a id="contributing"></a><img src="docs/assets/icons/section-security.svg" width="22" height="22" align="top" alt=""> Contribuer et sécurité

Voir [CONTRIBUTING.md](CONTRIBUTING.md) et [SECURITY.md](SECURITY.md). Les modifications de la méthode suivent la méthode : une carte, des preuves, et des évals pour tout ce qui prétend améliorer quelque chose.

## <a id="license"></a><img src="docs/assets/icons/section-license.svg" width="22" height="22" align="top" alt=""> Licence

[MIT](LICENSE) © proof-driven-agents contributors.
