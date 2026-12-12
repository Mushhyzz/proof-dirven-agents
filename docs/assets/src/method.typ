// One-page summary of the method (A4 landscape). Output: docs/method.pdf
#import "style.typ": *
#set document(title: "proof-driven-agents: the method on one page", author: "proof-driven-agents contributors")
#set page(paper: "a4", flipped: true, margin: 0pt, fill: paper)
#show: base
#header("METHOD · ANY SOFTWARE PROJECT",
  "Developing with Claude Code, on proof",
  "A solid foundation, layered instructions, a loop that demands proof, isolated agents, and measurement that decides what stays.")
#pad(x: 1.2cm, top: 0.32cm)[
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
  #v(7pt)
  #card(pad: 8pt)[
    #h2("Set up, in this order", note: "about a week and a half for a new project")
    #v(5pt)
    #timeline()
  ]
  #v(2pt)
  #align(right, text(size: 6.4pt, fill: slate, "proof-driven-agents · MIT license"))
]
