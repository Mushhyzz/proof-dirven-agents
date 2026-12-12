# Profile: frontend

## When to use

Cards that change what a person sees or touches: pages, components, forms, navigation, copy that affects flow. Skip it for back-end only changes.

## Extra Definition of Done

- **Design system.** The change uses the existing tokens (color, spacing, type, radius) and components. A new component or token is added to the design system, with its states, not styled locally.
- **Responsive.** It works at the project's breakpoints (for example 360, 768 and 1280 px wide), without horizontal scroll or clipped content.
- **Visual regression.** A screenshot test covers each changed component or page at those breakpoints. A changed baseline image is reviewed by a person and named in the card.
- **Accessibility.** WCAG 2.2 level AA for the changed screens: keyboard use and visible focus, semantic landmarks and labels, text alternatives, contrast, no information by color alone. An automated check passes, and a keyboard-only pass is done by hand.
- **UX review.** A person (or a reviewer with the screens in front of them) checks the flow, empty, loading and error states, and copy. Automated checks do not replace this step.

## Extra verify checks

```
# [frontend] tokens     | ./scripts/check-tokens.sh          # no hard-coded colors or spacing
# [frontend] a11y       | npx playwright test --grep @a11y
# [frontend] visual     | npx playwright test --grep @visual
```

## Card template additions

```
| Profiles | frontend |

Screens / components changed: <list>
Breakpoints checked: <360, 768, 1280>
States covered: <empty, loading, error, long text, offline>
Accessibility: <automated check + keyboard pass done>
Baseline images changed: <none | list, reviewed by>
```

## Evals to add

- An eval that adds a form: the grader runs an accessibility check and expects zero violations.
- An eval that changes a shared component: the grader runs the visual suite and expects only the intended diffs.
- An eval that must use a token: the grader fails on a hard-coded color.
