// The six layers, each one depends on the one below. Output: docs/assets/layers.svg and layers.png
#import "style.typ": *
#set page(width: 15.4cm, height: auto, margin: 0.5cm, fill: paper)
#show: base
#h2("Six layers, each one rests on the one below")
#v(6pt)
#align(center, layer-stack())
