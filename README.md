![A yardage book for Pebble Beach: the cover, and holes 7 and 8 with the map on top and the plan below](docs/images/hero.webp)

<div align="center">

# Yardage Book

**Your own golf yardage book, for any course in the world.<br>Tell your AI assistant where you play. Print it, staple it, put it in your back pocket.**

[**See a finished book (PDF)**](https://github.com/LotusFlowerRain/yardage-book/releases/latest/download/pebble-beach-example.pdf) &nbsp;&nbsp; [Install](#install) &nbsp;&nbsp; [中文](#中文) &nbsp;&nbsp; [Español](#español)

[![Checks](https://github.com/LotusFlowerRain/yardage-book/actions/workflows/checks.yml/badge.svg?branch=main)](https://github.com/LotusFlowerRain/yardage-book/actions/workflows/checks.yml)
[![MIT license](https://img.shields.io/badge/license-MIT-1b6b50)](LICENSE)
![No keys, no account](https://img.shields.io/badge/API_keys-none-1b6b50)

</div>

I made the first one for my own round at Pebble Beach. It worked out so well that I turned it into a free skill, so that you can make one for your course.

## Install

Paste this into a terminal (needs [Node.js](https://nodejs.org)):

```
npx skills add LotusFlowerRain/yardage-book -g
```

It works with Claude Code, Codex, Cursor and other agents that support skills. They also need [Python](https://www.python.org) 3.10 or newer on your computer.

**No terminal?** [Download the zip](https://github.com/LotusFlowerRain/yardage-book/releases/latest/download/yardage-book.zip), do not unzip it, and upload it on the Skills page of the Claude app. Allow network access for code in the settings, because the maps come from the web.

## Use

> I play Bethpage Black on Saturday at 9:10 from the white tees. Driver 240, 7-iron 155, pitching wedge 120. Make me a yardage book.

> Make a yardage book for my dad's round at St Andrews. He hits it short and straight.

> 周日去打 Torrey Pines 南场，帮我做一本中文的码数册。

It takes your assistant a while, because it downloads the maps, looks up the scorecard and reads what people who know the course say. Then you get three PDFs: Letter, A4, and one for your phone.

## What is in it

- **Every hole from above,** with your shots, your clubs, and what it takes to reach or carry the trouble
- **What to do** on each tee: aim, the good miss, and the one place not to go
- **Green maps** that show which way putts roll, and how far it is to the front and back edge
- **Plays-like distances** with the hill in them
- **The wind for your tee time,** turned to the direction of every hole
- Scorecard with your strokes, a map of the walk, a putting cheat sheet, and a page to remember the day

![The weather brief, the rules for the course, the course map and the putting page](docs/images/pages.webp)

The book is 9.5 x 16.5 cm, so it fits a normal yardage book cover. The first page of the PDF shows how to print and staple it.

## Which courses work?

| | USA | Everywhere else |
|---|---|---|
| Holes, bunkers, greens, distances | yes | yes |
| Maps | aerial photo | drawn |
| Hills | exact | rough |
| Slopes on the greens | most courses | no, there is a grid to draw on |
| Wind | yes | yes |

A course has to be on [OpenStreetMap](https://www.openstreetmap.org), and most are. If a hole is missing, the skill can add it from a few points on the map.

![Three holes of the Old Course in St Andrews, drawn from the map](docs/images/drawn.webp)

## Good to know

- **Free, without keys or accounts.** The maps are public data. The work runs on your own assistant and counts toward your own plan.
- **Private.** Your name, tee time and clubs stay on your side. The map and weather servers only see which course it is.
- **Check it before you trust it.** Distances are usually good to 3 yards, but an AI wrote the words. Greens change, and so do tees. The caddie is always right.
- **Rules.** The pages and green maps fit the size limits of Rule 4.3a. Some competitions only allow books they approve, so ask first.

## 中文

跟 AI 说一声你要去哪个球场，它就能给你做一本自己的码数册，打印出来揣兜里。每个洞都有俯视图，该用哪支杆、往哪打、过障碍要多少码，都按你自己的距离来算。果岭坡度、高低差和当天的风向也在里面，最后还有一张记分卡。

**安装：** 把上面那行命令贴到终端里运行。不想用终端，就[下载这个 zip](https://github.com/LotusFlowerRain/yardage-book/releases/latest/download/yardage-book.zip)，别解压，直接传到 Claude 的 Skills 页面。记得在设置里允许代码联网，不然下载不了地图。

**怎么用：** 平时怎么说话就怎么说，比如"周日 9 点去打 Torrey Pines 南场，白 T，一号木 220，七号铁 140，帮我做一本中文的码数册"。

**美国以外的球场：** 也能做，不过地图是画出来的，不是航拍照片。果岭没有坡度数据，留了格子，你可以下场时自己画。美国的球场有航拍，大部分也有果岭坡度。

## Español

Dile a tu asistente de IA en qué campo juegas y te prepara tu propio libro de yardas, listo para imprimir y llevar en el bolsillo. Cada hoyo se ve desde arriba, con el palo que te toca, a dónde apuntar y cuánto necesitas para pasar los obstáculos, todo según tus distancias. También trae las caídas del green, las cuestas, el viento de ese día y una tarjeta para apuntar los golpes.

**Instalación:** pega en la terminal el comando de arriba. Si no usas la terminal, [descarga el zip](https://github.com/LotusFlowerRain/yardage-book/releases/latest/download/yardage-book.zip) y súbelo sin descomprimir a la página de Skills de Claude. En los ajustes, permite que el código se conecte a internet, porque de ahí saca los mapas.

**Cómo se usa:** pídelo como se lo pedirías a un amigo. Por ejemplo: "El domingo a las 9 juego en Torrey Pines South, desde los tees blancos. Driver 220, hierro 7 140. Hazme un libro de yardas en español".

**Fuera de Estados Unidos:** también funciona, pero los mapas son dibujos y no fotos aéreas. Tampoco hay datos de las caídas del green, así que te deja una cuadrícula para dibujarlas tú. En Estados Unidos hay fotos aéreas y, en la mayoría de los campos, también las caídas.

## Help make it better

Found a wrong distance, or a course that fails? [Open an issue](https://github.com/LotusFlowerRain/yardage-book/issues) with the name of the course. Photos of printed books are welcome too.

For developers: the tests run with `python -m unittest discover tests` and need no web access. [`examples/pebble-beach`](examples/pebble-beach) has the file behind the book on top of this page.

## Thanks

Maps © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors (ODbL). Photos and heights from the USGS and USDA. Heights outside the USA from the [Terrain Tiles](https://registry.opendata.aws/terrain-tiles/) on AWS. Forecast from [Open-Meteo](https://open-meteo.com) (CC BY 4.0). Fonts: IBM Plex Sans and Cormorant Garamond (OFL).

This project is not connected with any golf course. [MIT License](LICENSE)

Made by [Bill](https://github.com/LotusFlowerRain).
