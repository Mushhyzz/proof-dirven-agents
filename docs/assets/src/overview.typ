// Hero image for the README. Output: docs/assets/method-overview.png
#import "style.typ": *
#set page(width: 29.7cm, height: auto, margin: 0pt, fill: paper)
#show: base
#header("PROOF-DRIVEN AGENTS · ANY SOFTWARE PROJECT",
  "Agents that prove their work",
  "A solid foundation, layered instructions, a loop that demands proof, isolated agents, and measurement that decides what stays.")
#pad(x: 1.2cm, top: 0.32cm, bottom: 0.5cm)[
  #grid(columns: (12.4cm, 1fr), column-gutter: 0.4cm,
    card(pad: 4pt, loop-ring()),
    [
      #h2("Six layers, each one rests on the one below")
      #v(5pt)
      #align(center, layer-stack())
    ],
  )
  #v(6pt)
  #rules-grid()
]
