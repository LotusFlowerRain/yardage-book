"""Puts the pages into PDF files: one page after the other for the phone, and two
pages side by side on letter or A4 paper for the printer."""
import os

from reportlab.lib.colors import HexColor
from reportlab.pdfgen.canvas import Canvas

from .ink import GREEN, INK, MM, RED, Ink, load_fonts
from .pages import H, STRIP, W

PAPER = {"letter": (215.9, 279.4), "a4": (210.0, 297.0)}
BLEED = 3.0


def page_ink(canvas, x, y_top, front):
    p = Ink(canvas, x, y_top, W, H)
    p.front = front
    return p


def phone(book, path):
    """Every page on its own, in reading order."""
    pages = book.order()
    c = Canvas(path, pagesize=(W * MM, H * MM), pageCompression=1)
    c.setTitle(f"{book.b.get('course') or book.course.data['name']} yardage book")
    for k, (name, draw) in enumerate(pages):
        draw(page_ink(c, 0, H, k % 2 == 0))
        c.bookmarkPage(str(k))
        if name.endswith("map") or not name.startswith("hole"):
            c.addOutlineEntry(name.replace(" map", "").capitalize(), str(k), 0)
        c.showPage()
    c.save()
    return len(pages)


def sheets(book, path, paper="letter"):
    """Two leaves on each sheet. The left column holds the first half of the book and the
    right column the second half, so that after one cut the left pile goes on the right pile."""
    pw, ph = PAPER[paper]
    pages = book.order()
    leaves = [(pages[i], pages[i + 1]) for i in range(0, len(pages), 2)]
    half = len(leaves) // 2
    c = Canvas(path, pagesize=(pw * MM, ph * MM), pageCompression=1)
    c.setTitle(f"{book.b.get('course') or book.course.data['name']} yardage book, print this")
    guide(c, book, pw, ph, half, paper)
    c.showPage()
    c.showPage()  # the back of the guide stays empty
    x0, top = (pw - 2 * W) / 2, ph - (ph - H) / 2
    for s in range(half):
        for side in (0, 1):
            for col, leaf in enumerate((s, s + half)):
                name, draw = leaves[leaf][side]
                x = x0 + col * W
                cover = "cover" in name
                c.saveState()
                clip = c.beginPath()
                b = BLEED if cover else 0
                # Colour runs over the outer edges, never into the page next to it.
                clip.rect((x - (b if col == 0 else 0)) * MM, (top - H - b) * MM, (W + b) * MM, (H + 2 * b) * MM)
                c.clipPath(clip, stroke=0, fill=0)
                p = page_ink(c, x, top, side == 0)
                draw(p, bleed=b)
                if side == 0:
                    p.text(W - 6.2, 5.1, str(leaf + 1), 6.5, "r", "#ffffff" if cover else "#8c9991", "right")
                c.restoreState()
            marks(c, x0, top, pw, ph)
            c.setFillColor(HexColor("#595959"))
            c.setFont("r", 6.5)
            c.drawString((x0 + 3) * MM, (top - H - 7) * MM, f"Sheet {s + 1} of {half}, {'back' if side else 'front'}. Print at 100%, both sides, flip on short edge.")
            c.showPage()
    c.save()
    return half


def marks(c, x0, top, pw, ph):
    """Where to cut."""
    c.setStrokeColor(HexColor(INK))
    c.setLineWidth(.4)
    for x in (x0, x0 + W, x0 + 2 * W):
        for a, b in ((top + 3.5, top + 8), (top - H - 3.5, top - H - 8)):
            c.line(x * MM, a * MM, x * MM, b * MM)
    for y in (top, top - H):
        for a, b in ((x0 - 3.5, x0 - 8), (x0 + 2 * W + 3.5, x0 + 2 * W + 8)):
            c.line(a * MM, y * MM, b * MM, y * MM)


def guide(c, book, pw, ph, sheets_, paper):
    """The first sheet: a size test and how to bind the book."""
    p = Ink(c, 0, ph, pw, ph)
    x = (pw - 190) / 2
    p.text(x, 20, "Start here: size test and binding", 34, "h", GREEN)
    p.text(x, 28.4, "Print this page first. The book flips up, so it is stapled at the top. No folding.", 12.5)
    steps = [f"Print {sheets_} sheets, both sides.", "Cut on the corner marks and down the middle. You get a left pile and a right pile.",
             "Put the left pile on top of the right pile. Staple twice in the top strip.", "Flip pages up. Map on top, plan below."]
    pale = "#dce8cb"
    for k, text in enumerate(steps):
        a = x + k * 48.6
        if k == 0:
            for d in (2.4, 1.2, 0):
                p.rect(a + 6.3 + d, 37.4 - d, 14, 18.4, fill="#ffffff", line=GREEN, lw=.3)
            for d in (0, 6):
                p.rect(a + 7.3 + d, 41.4, 6, 10.4, fill=pale, line=GREEN, lw=.25)
        elif k == 1:
            for d in (0, 13.3):
                p.rect(a + 4.8 + d, 38.6, 9.2, 15.4, fill=pale, line=GREEN, lw=.3)
            p.line([(a + 16.1, 36.6), (a + 16.1, 56)], RED, .35, (.9, .6))
        elif k == 2:
            for d in (1.8, .9):
                p.rect(a + 9.8 + d, 38.6 - d, 9.2, 16.4, fill="#ffffff", line=GREEN, lw=.3)
            p.rect(a + 9.8, 38.6, 9.2, 16.4, fill=GREEN)
            for d in (2.6, 6.7):
                p.line([(a + 9.8 + d - 1, 39.9), (a + 9.8 + d + 1, 39.9)], "#ffffff", .5)
        else:
            p.rect(a + 11.4, 46.4, 9.8, 8.8, fill=pale, line=GREEN, lw=.3)
            p.shape([(a + 11.4, 46.4), (a + 21.2, 46.4), (a + 22.6, 37.6), (a + 12.8, 37.6)], fill="#ffffff", line=GREEN, lw=.3)
            p.line([(a + 25.4, 50), (a + 27.2, 46), (a + 27, 42.4), (a + 25.4, 39.6)], RED, .4)
            p.shape([(a + 24.4, 37.8), (a + 27, 39.4), (a + 24.8, 41)], fill=RED)
        p.text(a, 62.4, str(k + 1), 15, "h", RED)
        p.para(a + 4, 62, 40, text, 11, 4.7)
    y = 92.4
    p.rect(x, y, W, H, line=GREEN, lw=.4)
    p.line([(x, y + STRIP), (x + W, y + STRIP)], RED, .3, (1.2, .8))
    p.text(x + W / 2, y + 7.2, "staple strip (top)", 10, "m", RED, "center")
    p.line([(x + 6, y + 24), (x + 56, y + 24)], INK, .3, cap=0)
    for d in (6, 56):
        p.line([(x + d, y + 22.2), (x + d, y + 25.8)], INK, .3)
    p.text(x + 31, y + 29.6, "exactly 5 cm", 10.4, "s", align="center")
    p.text(x + W - 2.6, y + H - 7.4, "Your book", 13, "b", GREEN, "right")
    p.text(x + W - 2.6, y + H - 2.8, "9.5 x 16.5 cm", 10, "m", align="right")
    a, y = x + 106, 96
    for title, items in (("Test the size", ["Measure the 5 cm line. If it is shorter, set the scale to 100%.", "Cut out the box and slide it into your cover."]),
                         ("Printer settings", [f"Paper: {'Letter' if paper == 'letter' else 'A4'}, portrait", "Scale: 100% or \"Actual size\", never \"Fit\"", "Two-sided: on, flip on **short** edge", "Color, best quality"]),
                         ("Check sheet 1 before printing all", ["Hold it upright and flip it up, over the top. The back must read the right way up. If it is upside down, change to flip on long edge."]),
                         ("Page order", [f"Small numbers in the staple strip, 1 to {sheets_ * 2}, show the order."])):
        p.text(a, y, title, 13, "b", RED)
        y = p.bullets(a, y + 6.8, 84, items, 11.4, 5, 1.6) + 5


def previews(pdf, folder, name="page", columns=4, rows=1, dpi=125):
    """Contact sheets of a PDF, so that every page can be looked at."""
    try:
        import pypdfium2
    except ImportError:
        return []
    from PIL import Image
    doc = pypdfium2.PdfDocument(pdf)
    out = []
    ims = [doc[i].render(scale=dpi / 72).to_pil().convert("RGB") for i in range(len(doc))]
    per = columns * rows
    for k in range(0, len(ims), per):
        part = ims[k:k + per]
        w, h = part[0].size
        sheet = Image.new("RGB", (columns * (w + 10) + 10, ((len(part) - 1) // columns + 1) * (h + 10) + 10), "#777777")
        for i, im in enumerate(part):
            sheet.paste(im, (10 + i % columns * (w + 10), 10 + i // columns * (h + 10)))
        path = os.path.join(folder, f"{name}-{k // per + 1:02d}.png")
        sheet.save(path)
        out.append(path)
    return out


def build(book, folder, papers=("letter", "a4")):
    os.makedirs(folder, exist_ok=True)
    load_fonts(book.b.get("font"))
    files = [os.path.join(folder, "yardage-book.pdf")]
    book.pages = phone(book, files[0])
    book.problems = list(dict.fromkeys(book.problems))
    for paper in papers:
        path = os.path.join(folder, f"print-{paper}.pdf")
        book.sheets = sheets(book, path, paper)
        files.append(path)
    book.problems = list(dict.fromkeys(book.problems))
    return files
