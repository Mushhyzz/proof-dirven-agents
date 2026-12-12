// Shared palette and building blocks for every diagram in docs/assets.
// Each diagram file imports this one; build them all with docs/assets/build.sh.

#let navy = rgb("#0b1424")
#let navy2 = rgb("#16284a")
#let slate = rgb("#5a6780")
#let rule = rgb("#dbe2ec")
#let paper = rgb("#f7f9fc")
#let ink = rgb("#142033")
#let teal = rgb("#0ea5a0")
#let blue = rgb("#2f6bff")
#let violet = rgb("#7c4dff")
#let amber = rgb("#f59e0b")
#let rose = rgb("#ec4899")
#let stone = rgb("#3b4a63")
#let ring-grad = gradient.linear(teal, blue, violet, rose)

#let base(body) = {
  set text(font: "Inter", size: 8pt, lang: "en", fill: ink)
  set par(leading: 0.46em)
  body
}

#let header(kicker, title, sub, title-size: 20pt) = block(width: 100%, clip: true,
  fill: gradient.linear(navy, navy2, angle: 0deg),
  inset: (x: 1.2cm, top: 0.55cm, bottom: 0.5cm))[
  #place(top + right, dx: 0.2cm, dy: -0.9cm, circle(radius: 2.6cm, fill: none, stroke: 18pt + blue.transparentize(88%)))
  #place(top + right, dx: -1.6cm, dy: 0.6cm, circle(radius: 1.1cm, fill: none, stroke: 8pt + teal.transparentize(85%)))
  #text(fill: teal.lighten(35%), size: 7.2pt, weight: "bold", tracking: 1.6pt, kicker)
  #v(0pt)
  #text(fill: white, size: title-size, weight: "bold", title)
  #v(-2pt)
  #text(fill: rgb("#aebbd0"), size: 8.6pt, sub)
]

#let card(body, fill: white, pad: 9pt) = block(width: 100%, inset: pad, radius: 8pt, fill: fill,
  stroke: 0.6pt + rule, body)

#let h2(s, note: none) = [#text(weight: "bold", size: 10.5pt, s)#if note != none [ #h(4pt) #text(size: 7.2pt, fill: slate, note)]]

// ---------------------------------------------------------------- the loop
#let steps = (
  ("Specify", "testable done criteria"),
  ("Plan", "steps, risks, approval"),
  ("Red test", "fails on an assertion"),
  ("Code", "minimal, in scope"),
  ("Verify", "lint, tests, secrets"),
  ("Review", "fresh agent, two passes"),
  ("Fix", "2 failures: fresh start"),
  ("Commit", "small, one topic"),
  ("Integrate", "full suite before main"),
  ("Learn", "repeated trap: a rule"),
)

#let loop-ring() = {
  let R = 2.95cm
  let CX = 6.2cm
  let CY = 4.6cm
  let n = steps.len()
  let ang(i) = -90deg + i * 360deg / n
  box(width: 12.4cm, height: 9.25cm)[
    #place(top + left, dx: CX - R - 0.55cm, dy: CY - R - 0.55cm,
      circle(radius: R + 0.55cm, fill: white, stroke: 0.6pt + rule))
    #place(top + left, dx: CX - R, dy: CY - R, circle(radius: R, stroke: 2.4pt + ring-grad))
    #for i in range(n) {
      let a = ang(i) + 180deg / n
      let x = CX + R * calc.cos(a)
      let y = CY + R * calc.sin(a)
      place(top + left, dx: x - 4pt, dy: y - 4pt,
        rotate(a + 90deg, origin: center, polygon(fill: slate.lighten(20%), (0pt, 0pt), (8pt, 4pt), (0pt, 8pt))))
    }
    #for (i, (name, desc)) in steps.enumerate() {
      let a = ang(i)
      let x = CX + R * calc.cos(a)
      let y = CY + R * calc.sin(a)
      let c = ring-grad.sample(i * 100% / (n - 1))
      place(top + left, dx: x - 0.47cm, dy: y - 0.47cm,
        circle(radius: 0.47cm, fill: gradient.radial(c.lighten(25%), c), stroke: 2.5pt + white,
          align(center + horizon, text(fill: white, weight: "bold", size: 10pt, str(i + 1)))))
      let lx = CX + (R + 1.3cm) * calc.cos(a)
      let ly = CY + (R + 1.05cm) * calc.sin(a)
      let al = if calc.abs(calc.cos(a)) < 0.2 { center } else if calc.cos(a) > 0 { left } else { right }
      let bx = if al == center { lx - 1.5cm } else if al == left { lx - 0.7cm } else { lx - 2.3cm }
      place(top + left, dx: bx, dy: ly - 0.36cm, box(width: 3cm, align(al)[
        #text(weight: "bold", size: 8.6pt, fill: c.darken(25%), name) \
        #text(size: 6.9pt, fill: slate, desc)
      ]))
    }
    #place(top + left, dx: CX - 2cm, dy: CY - 0.85cm, box(width: 4cm, align(center)[
      #text(size: 6.6pt, fill: slate, tracking: 1pt, weight: "bold", "THE LOOP") \
      #text(size: 13pt, weight: "bold", "of one task") \
      #v(-1pt)
      #text(size: 7pt, fill: slate, [a step starts only when the previous one has produced *its proof*])
    ]))
  ]
}

// -------------------------------------------------------------- the layers
#let layers = (
  (rose, "Human", "decides, approves, owns the irreversible", "dated decisions · batched questions · phase gates"),
  (amber, "Measurement", "tells what works", "replayable evals · first-pass success · cost per task"),
  (violet, "Orchestration", "many agents, no collisions", "queue and priorities · task lock · STOP · crash recovery"),
  (teal, "Loop", "the quality of each task", "specify → red test → code → verify → review → integrate"),
  (blue, "Instructions", "the agent's context", "global → project → folder → role · skills · enforcing hooks"),
  (stone, "Foundation", "without it nothing holds", "everything versioned · off-machine backup · secrets in a vault · pinned deps"),
)

#let layer-stack(SW: 14.2cm, BH: 1.4cm) = {
  let step = (SW - 7.2cm) / 6
  box(width: SW, height: 6 * BH + 5 * 0.1cm)[
    #for (i, (c, name, role, items)) in layers.enumerate() {
      let wt = 7.2cm + i * step
      let wb = wt + step
      let y = i * (BH + 0.1cm)
      let xt = (SW - wt) / 2
      let xb = (SW - wb) / 2
      place(top + left, dy: y, polygon(fill: gradient.linear(c, c.darken(18%), angle: 0deg),
        (xt, 0pt), (xt + wt, 0pt), (xb + wb, BH), (xb, BH)))
      place(top + left, dx: xt + 0.35cm, dy: y + 0.22cm, box(width: wt - 0.5cm)[
        #text(fill: white, weight: "bold", size: 9.6pt, name) #h(4pt) #text(fill: white.transparentize(25%), size: 7pt, role) \
        #v(1pt)
        #text(fill: white, size: 7pt, items)
      ])
    }
  ]
}

// --------------------------------------------------------- the golden rules
#let rules = (
  (blue, "One rule, one place", "as local as possible"),
  (teal, "Prove with output", "never the agent's own claim"),
  (teal, "Test before code", "one that tests the requirement"),
  (violet, "One agent, one scope", "disjoint files, own worktree"),
  (amber, "Keep what measures better", "new rules must pass evals"),
  (rose, "Irreversible stays human", "deploys, deletions, spending"),
)

#let rules-grid(height: 1.5cm) = grid(columns: (1fr,) * 6, column-gutter: 6pt,
  ..rules.enumerate().map(((i, (c, t, d))) => block(width: 100%, height: height, inset: 6pt, radius: 7pt,
    fill: white, stroke: 0.6pt + rule)[
    #place(top + right, dx: 2pt, dy: -6pt, text(size: 24pt, weight: "bold", fill: c.transparentize(80%), str(i + 1)))
    #box(width: 16pt, height: 3pt, radius: 1.5pt, fill: c) \
    #v(1pt)
    #text(weight: "bold", size: 8pt, t) \
    #text(size: 6.9pt, fill: slate, d)
  ])
)

// ------------------------------------------------------------ the adoption
#let plan = (
  (stone, "Day 1", "Git from line one", "secrets out of the repo, off-machine backup"),
  (stone, "Day 1", "Pinned environment", "container or lockfiles, local CI"),
  (blue, "Day 2", "Instructions", "CLAUDE.md, permissions, minimal MCP"),
  (blue, "Day 2", "Guard hooks", "dangerous commands refused"),
  (teal, "Day 3", "The loop", "on a real card, reviewed by a fresh agent"),
  (violet, "Week 2", "Parallel work", "skills, subagents, worktrees, STOP"),
  (amber, "Week 2", "Measurement", "5 to 10 evals: success, cost, time"),
)

#let timeline() = box(width: 100%, height: 1.75cm)[
  #place(top + left, dy: 0.36cm, line(length: 100%, stroke: 2pt + gradient.linear(stone, blue, teal, violet, amber)))
  #grid(columns: (1fr,) * 7, column-gutter: 4pt,
    ..plan.map(((c, w, t, d)) => align(center)[
      #text(size: 6.6pt, weight: "bold", fill: c, w)
      #v(-6pt)
      #box(circle(radius: 4.5pt, fill: c, stroke: 2.5pt + white))
      #v(-7pt)
      #text(weight: "bold", size: 7.8pt, t) \
      #text(size: 6.6pt, fill: slate, d)
    ])
  )
]
