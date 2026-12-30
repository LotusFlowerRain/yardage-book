![A yardage book for Pebble Beach: the cover, and holes 7 and 8 with the map on top and the plan below](docs/images/hero.webp)

<div align="center">

# Yardage Book

**Make your own golf yardage book for the course you're about to play.<br>Your AI assistant does the work. You print it and staple it.**

[**See four finished books**](#four-books-it-made) &nbsp;&nbsp; [Install](#install) &nbsp;&nbsp; [Use](#use) &nbsp;&nbsp; [Print](#print-and-staple) &nbsp;&nbsp; [中文](#中文) &nbsp;&nbsp; [Español](#español)

[![Checks](https://github.com/LotusFlowerRain/yardage-book/actions/workflows/checks.yml/badge.svg?branch=main)](https://github.com/LotusFlowerRain/yardage-book/actions/workflows/checks.yml)
[![MIT license](https://img.shields.io/badge/license-MIT-1b6b50)](LICENSE)
![No keys, no account](https://img.shields.io/badge/API_keys-none-1b6b50)

</div>

I made one of these for my own round at Pebble Beach and liked it a lot, so I turned it into a free skill. Now you can make one for wherever you're playing.

## Install

Paste this into a terminal (needs [Node.js](https://nodejs.org)):

```
npx skills add LotusFlowerRain/yardage-book -g
```

It works with Claude Code, Codex, Cursor and other agents that support skills. You'll also need [Python](https://www.python.org) 3.10 or newer.

**Claude Code plugin?** Type these two lines in Claude Code instead:

```
/plugin marketplace add LotusFlowerRain/yardage-book
/plugin install yardage-book@yardage-book
```

**No terminal?** Paste this into Claude instead, with code and network access turned on in settings:

```
Make me a golf yardage book with this free skill: https://github.com/LotusFlowerRain/yardage-book
Download https://github.com/LotusFlowerRain/yardage-book/releases/latest/download/yardage-book.zip, unzip it, then read yardage-book/SKILL.md and follow it step by step.
Before you start, ask me which course I'm playing and when, which tees, and how far I hit my clubs. When it's done, give me the PDF.
```

The assistant has to run code and go online, because it downloads the maps and makes the PDF itself. A chat app that can only talk can't build it.

## Use

Tell your agent where and when you play, which tees, and how far you hit your clubs:

> I play Bethpage Black on Saturday at 9:10 from the white tees. Driver 240, 7-iron 155, pitching wedge 120. Make me a yardage book.

> 周日去打 Torrey Pines 南场，帮我做一本中文的码数册。

If you leave something out, it asks. A few minutes later you get three PDFs: one for Letter paper, one for A4 and one for your phone.

## Four books it made

![Four finished yardage books: Pebble Beach, TPC Sawgrass, Stanford and the Old Course at St Andrews, each cover with a hole map behind it](docs/images/courses.webp)

Open any of them: [Pebble Beach](https://github.com/LotusFlowerRain/yardage-book/releases/latest/download/pebble-beach-example.pdf) · [TPC Sawgrass](https://github.com/LotusFlowerRain/yardage-book/releases/latest/download/tpc-sawgrass-example.pdf) · [Stanford](https://github.com/LotusFlowerRain/yardage-book/releases/latest/download/stanford-example.pdf) · [The Old Course](https://github.com/LotusFlowerRain/yardage-book/releases/latest/download/st-andrews-example.pdf)

## What's in it

- A map of every hole with your shots drawn on it, the club for each one, and the yardage to reach or carry the trouble
- A short plan for each tee: where to aim, which side is fine to miss on, and where you really don't want to be
- Green maps with the front and back numbers and which way putts break
- Distances adjusted for uphill and downhill
- The wind forecast for your tee time, shown for each hole
- A scorecard with your strokes marked, a course map, a putting cheat sheet, and a page for notes about the day

![The weather brief, the rules for the course, the course map and the putting page](docs/images/pages.webp)

It's 9.5 x 16.5 cm and fits a normal yardage book cover.

## Print and staple

You get `print-letter.pdf` and `print-a4.pdf`. Page one of each is a size test with these steps on it.

![The first page of the print PDF: four drawings showing how to print, cut, stack and staple](docs/images/print.webp)

1. **Print page one first** at 100% (not "Fit to page"). The line on it should measure exactly 5 cm.
2. **Print the rest on both sides, flipping on the short edge.** Do one sheet first: hold it up and flip it over the top. If the back is upside down, switch to the long edge.
3. **Cut** on the corner marks and down the middle. You get a left pile and a right pile.
4. **Put the left pile on top of the right pile** and staple twice through the strip at the top.
5. **Flip the pages up.** The map is on top and the plan for the same hole is underneath.

About 12 sheets for 18 holes. Plain paper works. Thicker matte paper (around 120 g/m²) holds up better in a back pocket.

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

**安装：** 在终端粘贴这一行（需要 [Node.js](https://nodejs.org)）：

```
npx skills add LotusFlowerRain/yardage-book -g
```

Claude Code 用户也可以用上面的两行插件命令，两种选一种就行。

**不用终端：** 复制下面这段，贴给 Claude（先在设置里打开代码和联网）：

```
用这个免费的 skill 帮我做一本高尔夫码数册：https://github.com/LotusFlowerRain/yardage-book
先下载 https://github.com/LotusFlowerRain/yardage-book/releases/latest/download/yardage-book.zip 并解压，然后读 yardage-book/SKILL.md，一步一步照着做。
开始前先问我：打哪个球场、哪天几点、打哪个 T 台、每支杆打多远。做好后把 PDF 发给我，书用中文。
```

AI 得能运行代码、能上网，因为地图要它自己下载，PDF 也要它自己生成。只能聊天、不能跑代码的 App 做不了。

**怎么用：** 跟你的 agent 说打哪个球场、哪天几点、哪个 T 台、每支杆打多远，比如"周日 9 点去打 Torrey Pines 南场，白 T，一号木 220，七号铁 140，帮我做一本中文的码数册"。少说了什么它会问你。

**打印装订：** 用 `print-letter.pdf` 或 `print-a4.pdf`，第一页就是说明。先按 100% 打印第一页，量一下那条线是不是正好 5 厘米。其余的双面打印，选"短边翻转"，先打一张试试：往上翻过去，背面是倒的就改成长边。沿角上的标记裁开，再从中间裁一刀，分成左右两摞。左边那摞放在右边上面，顶上那条订两个钉。往上翻页，上面是地图，下面是同一个洞的打法。18 洞大约 12 张纸，用厚一点的哑光纸更耐用。

**美国以外的球场：** 也能做，不过地图是画出来的，不是航拍照片。果岭没有坡度数据，留了格子，你可以下场时自己画。美国的球场有航拍，大部分也有果岭坡度。

## Español

Dile a tu asistente de IA en qué campo juegas y te prepara tu propio libro de yardas, listo para imprimir y llevar en el bolsillo. Cada hoyo se ve desde arriba, con el palo que te toca, a dónde apuntar y cuánto necesitas para pasar los obstáculos, todo según tus distancias. También trae las caídas del green, las cuestas, el viento de ese día y una tarjeta para apuntar los golpes.

**Instalación:** pega esta línea en la terminal (necesitas [Node.js](https://nodejs.org)):

```
npx skills add LotusFlowerRain/yardage-book -g
```

En Claude Code también puedes usar las dos líneas del plugin de arriba. Con una de las dos basta.

**Sin terminal:** copia esto y pégalo en Claude (antes activa el código y la red en los ajustes):

```
Hazme un libro de yardas de golf con esta skill gratuita: https://github.com/LotusFlowerRain/yardage-book
Descarga https://github.com/LotusFlowerRain/yardage-book/releases/latest/download/yardage-book.zip, descomprímelo, lee yardage-book/SKILL.md y síguelo paso a paso.
Antes de empezar, pregúntame en qué campo juego y cuándo, desde qué tees y cuánto pego con cada palo. Al terminar, dame el PDF, en español.
```

Tu asistente tiene que poder ejecutar código y conectarse a internet, porque baja los mapas y arma el PDF por su cuenta. Una app que solo chatea no puede hacerlo.

**Cómo se usa:** dile a tu agente en qué campo juegas, cuándo, desde qué tees y cuánto pegas con cada palo. Por ejemplo: "El domingo a las 9 juego en Torrey Pines South, desde los tees blancos. Driver 220, hierro 7 140. Hazme un libro de yardas en español". Si falta algo, te lo pregunta.

**Imprimir y grapar:** usa `print-letter.pdf` o `print-a4.pdf`; la primera página explica todo. Imprime esa página al 100% y comprueba que la línea mida 5 cm. El resto, a doble cara y volteando por el borde corto. Prueba primero con una hoja: si el reverso sale al revés, cambia al borde largo. Corta por las marcas de las esquinas y por la mitad: quedan dos montones. Pon el de la izquierda encima del de la derecha y grapa dos veces arriba. Las páginas se pasan hacia arriba: el mapa queda encima y el plan del mismo hoyo debajo.

**Fuera de Estados Unidos:** también funciona, pero los mapas son dibujos y no fotos aéreas. Tampoco hay datos de las caídas del green, así que te deja una cuadrícula para dibujarlas tú. En Estados Unidos hay fotos aéreas y, en la mayoría de los campos, también las caídas.

## Help make it better

If a distance is wrong or a course won't build, [open an issue](https://github.com/LotusFlowerRain/yardage-book/issues) and tell me which course. And if you print one, I'd love to see a photo.

To run the tests, use `python -m unittest discover tests`. They work offline. The files behind the Pebble Beach book are in [`examples/pebble-beach`](examples/pebble-beach), without the club logo.

## Thanks

Maps © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors (ODbL). Photos and heights from the USGS and USDA. Heights outside the USA from the [Terrain Tiles](https://registry.opendata.aws/terrain-tiles/) on AWS. Forecast from [Open-Meteo](https://open-meteo.com) (CC BY 4.0). Fonts: IBM Plex Sans and Libre Caslon (OFL). Cover photos from [Wikimedia Commons](https://commons.wikimedia.org), credited on the cover.

I'm not affiliated with any of the courses. [MIT License](LICENSE)

Made by [Bill](https://github.com/LotusFlowerRain).
