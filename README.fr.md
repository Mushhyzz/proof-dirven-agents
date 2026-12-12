# proof-driven-agents

[English](README.md) · [Méthode](docs/method.md) · [Résumé en une page (PDF)](docs/method.pdf) · Licence MIT

Un dépôt modèle pour les projets logiciels développés avec Claude Code, où le travail d'un agent ne compte qu'une fois **prouvé**. « Terminé » veut dire un test qui échouait et qui passe maintenant, une sortie de commande que l'on peut lire, et le verdict d'un relecteur qui n'a jamais vu le raisonnement de l'auteur. La méthode tient en une boucle de dix étapes et six couches de pratiques. L'environnement l'impose par des règles de permission, un hook de garde, des scripts de vérification et des gabarits, pour ne pas dépendre de la bonne volonté de l'agent.

![Vue d'ensemble : la boucle de dix étapes, les six couches et les six règles d'or](docs/assets/method-overview.png)

> **Utiliser ce modèle.** Sur GitHub, cliquez sur **Use this template** → *Create a new repository*. Vous obtenez une copie de cette arborescence avec un historique neuf. Suivez ensuite [Démarrer en 10 minutes](#démarrer-en-10-minutes).

## Pourquoi

Les agents de code sont rapides et convaincants, et c'est justement le problème. Un agent peut annoncer que les tests passent sans les avoir lancés, écrire un test qui passe avant que la fonctionnalité existe, ou modifier en silence des fichiers qu'on ne lui avait pas confiés. Lui demander d'être prudent ne règle rien. Ce modèle installe le réflexe inverse : chaque étape laisse une preuve, un autre agent vérifie cette preuve, et ce qui est dangereux est bloqué par un mécanisme plutôt que par une phrase dans un prompt.

## La boucle

![La boucle de dix étapes](docs/assets/loop.svg)

Chaque carte (une unité de travail) passe par dix étapes. Une étape ne démarre que lorsque la précédente a produit sa preuve.

| # | Étape | Preuve exigée avant de continuer |
|---|-------|----------------------------------|
| 1 | **Spécifier** | Des critères d'acceptation qu'un test ou une commande peut vérifier |
| 2 | **Planifier** | Étapes, fichiers touchés et risques, validés par un humain ou l'architecte |
| 3 | **Test rouge** | Une sortie de test qui échoue *sur une assertion*, pas sur une erreur d'import ou de configuration |
| 4 | **Coder** | La plus petite modification qui fait passer le test, dans le périmètre de la carte |
| 5 | **Vérifier** | `scripts/verify.sh` affiche `VERIFY: PASS` (périmètre, secrets, types, lint, tests) |
| 6 | **Relire** | Le verdict d'un relecteur au contexte neuf : passe 1 conformité, passe 2 qualité |
| 7 | **Corriger** | Les remarques sont traitées. Après deux échecs, on repart dans un contexte neuf, la cause écrite |
| 8 | **Committer** | Des commits petits, sur un seul sujet. Le test et l'implémentation peuvent être séparés |
| 9 | **Intégrer** | La suite complète passe sur la branche d'intégration avant d'arriver sur `main` |
| 10 | **Apprendre** | Un piège rencontré deux fois devient une règle locale, gardée seulement si les évals s'améliorent |

Détails, gestion des échecs et exemples : [docs/loop.md](docs/loop.md) (en anglais).

## Les six couches

![Les six couches](docs/assets/layers.svg)

Chaque couche repose sur celle du dessous. Quand la couche inférieure manque, celle du dessus échoue, souvent sans que personne ne le remarque.

1. **Socle** : tout est versionné, sauvegarde hors de la machine, secrets hors du dépôt, dépendances figées, environnement reproductible.
2. **Consignes** : un contexte en couches (global → projet → dossier → rôle), un `CLAUDE.md` court, des skills chargées à la demande, et des hooks qui imposent ce qui compte vraiment.
3. **Boucle** : les dix étapes ci-dessus, sur chaque carte.
4. **Orchestration** : plusieurs agents sans collision. Une file priorisée, un verrou par carte, des périmètres disjoints, un fichier STOP et la reprise après une panne.
5. **Mesure** : des évals rejouables qui montrent si une modification de la méthode a vraiment aidé.
6. **Humain** : décide, valide, et garde la main sur l'irréversible (déploiements, suppressions, dépenses).

Plus de détails : [docs/layers.md](docs/layers.md).

## Six règles d'or

1. **Une consigne, un endroit.** Chaque consigne va au niveau le plus local qui fonctionne, et `CLAUDE.md` reste court.
2. **Prouver par la sortie.** On croit la sortie des commandes, jamais l'agent quand il affirme que ça marche.
3. **Le test avant le code.** Le test doit d'abord échouer, et échouer parce que le comportement manque.
4. **Un agent, un périmètre.** Des fichiers disjoints, son propre worktree, une carte réservée.
5. **Garder ce qui mesure mieux.** Une règle nouvelle ne reste que si les évals s'améliorent.
6. **L'irréversible reste humain.** Déploiements, suppressions, dépenses et réécritures d'historique passent par une personne.

## Démarrer en 10 minutes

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

Pour confiner un agent à une partie de l'arborescence, listez les chemins autorisés dans `.claude/scope.txt` (voir [examples/scope.txt](examples/scope.txt)). Le hook de garde refuse alors toute écriture en dehors, et `scripts/verify.sh` rejette un diff qui déborde.

## Parcours d'adoption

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

## Plan du dépôt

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
│   └── verify.sh / .conf        preuve scriptée : périmètre, secrets, contrôles, diff stat
├── tests/test_guard.sh          prouve que le hook bloque et autorise ce qu'il faut
├── templates/                   carte, décision (ADR), journal DECISIONS, éval
├── evals/                       tâches de référence rejouables (README + exemple)
├── examples/                    CLAUDE.md par dossier, scope.txt
├── docs/                        méthode, boucle, couches, orchestration, mesure, adoption, FAQ
│   ├── method.pdf               résumé en une page
│   └── assets/                  schémas (sources Typst dans assets/src, build.sh)
└── .github/                     CI (sans action tierce), modèles d'issues
```

## FAQ

**Est-ce que ça coûte plus de tokens ?** Par carte, oui. Le test rouge, la vérification et la relecture séparée ont un coût. Le pari, c'est que moins de cartes seront rouvertes et que l'humain passera moins de temps à réparer. Ne le croyez pas sur parole : mesurez-le avec les évals décrites dans [docs/measuring.md](docs/measuring.md), en comparant la réussite au premier passage, le taux de réouverture et le coût par tâche.

**Quels modèles ?** La méthode ne dépend d'aucun modèle en particulier. Un partage courant consiste à prendre un modèle plus puissant pour planifier et relire et un modèle plus rapide pour écrire le code, mais vérifiez votre propre partage avec vos évals.

**Quand ne pas l'utiliser ?** Pour les prototypes jetables, les scripts ponctuels ou les explorations dont le seul but est d'apprendre. Là, la preuve coûte plus cher que les défauts qu'elle éviterait. Gardez quand même la couche Socle.

Plus de questions : [docs/faq.md](docs/faq.md).

## Feuille de route

- **0.1 (cette version)** : méthode, documentation, schémas, hook de garde avec tests, scripts preflight et verify, skills, agents, gabarits, CI.
- **Orchestrateur (bientôt)** : un script qui fait tourner la file de cartes avec verrous, worktrees, STOP, pause sur limite d'usage et reprise après panne, selon la conception décrite dans [docs/orchestration.md](docs/orchestration.md).
- Plus tard : un exécuteur d'évals qui rejoue `evals/` et produit le tableau de comparaison.

## Contribuer et sécurité

Voir [CONTRIBUTING.md](CONTRIBUTING.md) et [SECURITY.md](SECURITY.md). Les modifications de la méthode suivent la méthode : une carte, des preuves, et des évals pour tout ce qui prétend améliorer quelque chose.

## Licence

[MIT](LICENSE) © proof-driven-agents contributors.
