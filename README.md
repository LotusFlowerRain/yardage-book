![A yardage book for Pebble Beach: the cover, and holes 7 and 8 with the map on top and the plan below](docs/images/hero.webp)

<div align="center">

# Yardage Book

**Make your own golf yardage book for the course you're about to play.<br>Your AI assistant does the work. You print it and staple it.**

[**See a finished book (PDF)**](https://github.com/LotusFlowerRain/yardage-book/releases/latest/download/pebble-beach-example.pdf) &nbsp;&nbsp; [Copy and paste](#the-easy-way) &nbsp;&nbsp; [Install](#install) &nbsp;&nbsp; [中文](#中文) &nbsp;&nbsp; [Español](#español)

[![Checks](https://github.com/LotusFlowerRain/yardage-book/actions/workflows/checks.yml/badge.svg?branch=main)](https://github.com/LotusFlowerRain/yardage-book/actions/workflows/checks.yml)
[![MIT license](https://img.shields.io/badge/license-MIT-1b6b50)](LICENSE)
![No keys, no account](https://img.shields.io/badge/API_keys-none-1b6b50)

</div>

I made one of these for my own round at Pebble Beach and liked it a lot, so I turned it into a free skill. Now you can make one for wherever you're playing.

## The easy way

Copy this and paste it into your AI assistant:

```
Make me a golf yardage book with this free skill: https://github.com/LotusFlowerRain/yardage-book
Download https://github.com/LotusFlowerRain/yardage-book/releases/latest/download/yardage-book.zip, unzip it, then read yardage-book/SKILL.md and follow it step by step.
Before you start, ask me which course I'm playing and when, which tees, and how far I hit my clubs. When it's done, give me the PDF.
```

It asks you a few questions, and a few minutes later you get the book.

Your assistant has to be able to run code and go online, because it downloads the maps and makes the PDF itself. Claude does (turn on code and network access in settings), and so do Claude Code, Codex, Cursor and Gemini CLI. A chat app that can only talk can't build it.

## Install

If you'll make more than one, install it once. Paste this into a terminal (needs [Node.js](https://nodejs.org)):

```
npx skills add LotusFlowerRain/yardage-book -g
```

It works in Claude Code, Codex, Cursor and anything else that supports skills. You'll also need [Python](https://www.python.org) 3.10 or newer.

**No terminal?** [Download the zip](https://github.com/LotusFlowerRain/yardage-book/releases/latest/download/yardage-book.zip) and upload it on the Skills page of the Claude app, still zipped. Then go to settings and let code use the network, or it can't download the maps.

## Use

Just ask for it. Any of these will do:

> I play Bethpage Black on Saturday at 9:10 from the white tees. Driver 240, 7-iron 155, pitching wedge 120. Make me a yardage book.

> Make a yardage book for my dad's round at St Andrews. He hits it short and straight.

> 周日去打 Torrey Pines 南场，帮我做一本中文的码数册。

Give it a while. It has to download the maps, find the scorecard and read up on the course. You end up with three PDFs: one for Letter paper, one for A4 and one for your phone.

## What's in it

- A map of every hole with your shots drawn on it, the club for each one, and the yardage to reach or carry the trouble
- A short plan for each tee: where to aim, which side is fine to miss on, and where you really don't want to be
- Green maps with the front and back numbers and which way putts break
- Distances adjusted for uphill and downhill
- The wind forecast for your tee time, shown for each hole
- A scorecard with your strokes marked, a course map, a putting cheat sheet, and a page for notes about the day

![The weather brief, the rules for the course, the course map and the putting page](docs/images/pages.webp)

It's 9.5 x 16.5 cm and fits a normal yardage book cover. Page one of the PDF tells you how to print and staple it.

## Which courses work?

| | USA | Everywhere else |
|---|---|---|
| Holes, bunkers, greens, distances | yes | yes |
| Maps | aerial photo | drawn |
| Elevation | accurate | rough |
| Slopes on the greens | most courses | no, but there's a grid to draw your own |
| Wind | yes | yes |

The course has to be on [OpenStreetMap](https://www.openstreetmap.org). Most are. If one hole is missing, the skill can add it from a few points on the map.

![Three holes of the Old Course in St Andrews, drawn from the map](docs/images/drawn.webp)

## Good to know

- **It's free.** The maps are public data, and you don't need a key or an account for them. The AI part runs on your own plan and uses your own tokens.
- **Your details stay with your assistant.** The map and weather sites can see which course you looked up, but not your name, tee time or clubs.
- **Double check the numbers.** They're usually within 3 yards, but AI wrote the advice, and tees and greens get moved around. If your caddie disagrees with the book, go with the caddie.
- **Playing in a competition?** The pages and green maps fit the size limits in Rule 4.3a, but some events only allow books they've approved. Ask first.

## 中文

跟 AI 说一声你要去哪个球场，它就能给你做一本自己的码数册，打印出来揣兜里。每个洞都有俯视图，该用哪支杆、往哪打、过障碍要多少码，都按你自己的距离来算。果岭坡度、高低差和当天的风向也在里面，最后还有一张记分卡。

**最简单的用法：** 复制下面这段，贴给你的 AI：

```
用这个免费的 skill 帮我做一本高尔夫码数册：https://github.com/LotusFlowerRain/yardage-book
先下载 https://github.com/LotusFlowerRain/yardage-book/releases/latest/download/yardage-book.zip 并解压，然后读 yardage-book/SKILL.md，一步一步照着做。
开始前先问我：打哪个球场、哪天几点、打哪个 T 台、每支杆打多远。做好后把 PDF 发给我，书用中文。
```

AI 得能运行代码、能上网，因为地图要它自己下载，PDF 也要它自己生成。Claude 可以（在设置里打开代码和联网），Claude Code、Codex、Cursor、Gemini CLI 也行。只能聊天、不能跑代码的 App 做不了。

**安装：** 把上面那行命令贴到终端里运行。不想用终端，就[下载这个 zip](https://github.com/LotusFlowerRain/yardage-book/releases/latest/download/yardage-book.zip)，别解压，直接传到 Claude 的 Skills 页面。记得在设置里允许代码联网，不然下载不了地图。

**怎么用：** 平时怎么说话就怎么说，比如"周日 9 点去打 Torrey Pines 南场，白 T，一号木 220，七号铁 140，帮我做一本中文的码数册"。

**美国以外的球场：** 也能做，不过地图是画出来的，不是航拍照片。果岭没有坡度数据，留了格子，你可以下场时自己画。美国的球场有航拍，大部分也有果岭坡度。

## Español

Dile a tu asistente de IA en qué campo juegas y te prepara tu propio libro de yardas, listo para imprimir y llevar en el bolsillo. Cada hoyo se ve desde arriba, con el palo que te toca, a dónde apuntar y cuánto necesitas para pasar los obstáculos, todo según tus distancias. También trae las caídas del green, las cuestas, el viento de ese día y una tarjeta para apuntar los golpes.

**Lo más fácil:** copia esto y pégalo en tu asistente de IA:

```
Hazme un libro de yardas de golf con esta skill gratuita: https://github.com/LotusFlowerRain/yardage-book
Descarga https://github.com/LotusFlowerRain/yardage-book/releases/latest/download/yardage-book.zip, descomprímelo, lee yardage-book/SKILL.md y síguelo paso a paso.
Antes de empezar, pregúntame en qué campo juego y cuándo, desde qué tees y cuánto pego con cada palo. Al terminar, dame el PDF, en español.
```

Tu asistente tiene que poder ejecutar código y conectarse a internet, porque baja los mapas y arma el PDF por su cuenta. Claude puede (activa el código y la red en los ajustes), y también Claude Code, Codex, Cursor y Gemini CLI. Una app que solo chatea no puede hacerlo.

**Instalación:** pega en la terminal el comando de arriba. Si no usas la terminal, [descarga el zip](https://github.com/LotusFlowerRain/yardage-book/releases/latest/download/yardage-book.zip) y súbelo sin descomprimir a la página de Skills de Claude. En los ajustes, permite que el código se conecte a internet, porque de ahí saca los mapas.

**Cómo se usa:** pídelo como se lo pedirías a un amigo. Por ejemplo: "El domingo a las 9 juego en Torrey Pines South, desde los tees blancos. Driver 220, hierro 7 140. Hazme un libro de yardas en español".

**Fuera de Estados Unidos:** también funciona, pero los mapas son dibujos y no fotos aéreas. Tampoco hay datos de las caídas del green, así que te deja una cuadrícula para dibujarlas tú. En Estados Unidos hay fotos aéreas y, en la mayoría de los campos, también las caídas.

## Help make it better

If a distance is wrong or a course won't build, [open an issue](https://github.com/LotusFlowerRain/yardage-book/issues) and tell me which course. And if you print one, I'd love to see a photo.

To run the tests, use `python -m unittest discover tests`. They work offline. The file behind the Pebble Beach book above is in [`examples/pebble-beach`](examples/pebble-beach).

## Thanks

Maps © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors (ODbL). Photos and heights from the USGS and USDA. Heights outside the USA from the [Terrain Tiles](https://registry.opendata.aws/terrain-tiles/) on AWS. Forecast from [Open-Meteo](https://open-meteo.com) (CC BY 4.0). Fonts: IBM Plex Sans, Playfair Display and Cinzel (OFL). Cover photos from [Wikimedia Commons](https://commons.wikimedia.org), credited on the cover.

I'm not affiliated with any of the courses. [MIT License](LICENSE)

Made by [Bill](https://github.com/LotusFlowerRain).
