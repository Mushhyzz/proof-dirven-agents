// Adoption path for a new project. Output: docs/assets/adoption.svg and adoption.png
#import "style.typ": *
#set page(width: 24cm, height: auto, margin: 0.5cm, fill: paper)
#show: base
#card(pad: 8pt)[
  #h2("Set up, in this order", note: "about a week and a half for a new project")
  #v(5pt)
  #timeline()
]
