"""
Applet: Departures Clock
Summary: Split-flap airport board clock
Description: A European airport departures-board clock in a Swiss/Index style.
  Black flap tiles, white characters and an orange accent. Each time the app
  comes on screen, the tiles flip through their characters and settle on the
  current time and date, one after another, the way a Solari board does.
Author: Anita Bhatia
"""

load("encoding/base64.star", "base64")
load("render.star", "render")
load("schema.star", "schema")
load("time.star", "time")

# ---------------------------------------------------------------------------
# Palette (Swiss / Index): black, near-white, one orange accent
# ---------------------------------------------------------------------------
BG = "#000000"
TILE = "#171717"
TILE_FLIP = "#232323"
SPLIT = "#000000"
FG = "#F2F2F2"
FG_FLIP = "#9A9A9A"
ACCENT = "#FF5A1F"

DEFAULT_TZ = "America/Los_Angeles"

DIGITS = "0123456789"
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

# Timing: 100 ms per frame, about 15 s of screen time in all.
FRAME_MS = 100
TOTAL_FRAMES = 150
FLIP_START = 4  # frames before the first tile settles
STAGGER = 2  # frames between neighbouring tiles settling

# 9x7 orange plane icon (pixel art, no emoji)
PLANE = base64.decode("iVBORw0KGgoAAAANSUhEUgAAAAkAAAAHCAYAAADam2dgAAAAOElEQVR4XmNgQAP/o+T/o4sxoQuAALpCJmw60RUy4lKEDFhAHMZlDxlhgsiakMVRAEgRQdOxKQAAKQgZS9wMGScAAAAASUVORK5CYII=")

LABELS = [
    ("Departures (English)", "DEPARTURES"),
    ("Abflug (German)", "ABFLUG"),
    ("Departs (French)", "DEPARTS"),
    ("Partenze (Italian)", "PARTENZE"),
    ("Vertrek (Dutch)", "VERTREK"),
    ("Salidas (Spanish)", "SALIDAS"),
]

# ---------------------------------------------------------------------------
# Split-flap logic
# ---------------------------------------------------------------------------
def charset_for(c):
    if c in DIGITS:
        return DIGITS
    return LETTERS

def flap_char(target, frame, settle):
    """Character a tile shows on a given frame.

    Like a real Solari flap, a tile steps forward one character per frame
    and lands exactly on its target at frame `settle`.
    """
    if frame >= settle:
        return target
    cs = charset_for(target)
    if target not in cs:
        return target
    n = len(cs)
    idx = cs.index(target)
    return cs[(idx - (settle - frame) + n * 100) % n]

# ---------------------------------------------------------------------------
# Tiles
# ---------------------------------------------------------------------------
def big_tile(ch, flipping):
    """8x14 flap for the time digits, with the hinge line across the middle."""
    return render.Stack(
        children = [
            render.Box(
                width = 8,
                height = 14,
                color = TILE_FLIP if flipping else TILE,
                child = render.Text(ch, font = "6x13", color = FG_FLIP if flipping else FG),
            ),
            render.Padding(
                pad = (0, 7, 0, 0),
                child = render.Box(width = 8, height = 1, color = SPLIT),
            ),
        ],
    )

def small_tile(ch, flipping, color):
    """5x7 flap for the date letters."""
    return render.Box(
        width = 5,
        height = 7,
        color = TILE_FLIP if flipping else TILE,
        child = render.Text(ch, font = "tom-thumb", color = FG_FLIP if flipping else color),
    )

def gap(w):
    return render.Box(width = w, height = 1)

def colon(on):
    dot = ACCENT if on else TILE
    return render.Box(
        width = 5,
        height = 14,
        child = render.Column(
            cross_align = "center",
            children = [
                render.Box(width = 2, height = 2, color = dot),
                render.Box(width = 2, height = 3),
                render.Box(width = 2, height = 2, color = dot),
            ],
        ),
    )

# ---------------------------------------------------------------------------
# One frame of the board
# ---------------------------------------------------------------------------
def build_frame(frame, label, hh, mm, day, dd, mon, animate):
    def tile_state(target, order):
        settle = FLIP_START + order * STAGGER if animate else 0
        return flap_char(target, frame, settle), frame < settle

    # Time: tiles 0-3
    t = []
    for i, c in enumerate((hh + mm).elems()):
        ch, flipping = tile_state(c, i)
        t.append(big_tile(ch, flipping))

    # Colon blinks once the board has settled (on 0.5 s, off 0.5 s)
    settled = frame >= FLIP_START + 11 * STAGGER or not animate
    colon_on = (not settled) or ((frame // 5) % 2 == 0)

    time_row = render.Row(
        children = [t[0], gap(1), t[1], colon(colon_on), t[2], gap(1), t[3]],
    )

    # Date: tiles 4-11 (day, date in orange, month)
    def date_group(text, start, color):
        kids = []
        for i, c in enumerate(text.elems()):
            ch, flipping = tile_state(c, start + i)
            if i > 0:
                kids.append(gap(1))
            kids.append(small_tile(ch, flipping, color))
        return kids

    date_row = render.Row(
        children = date_group(day, 4, FG) + [gap(3)] +
                   date_group(dd, 7, ACCENT) + [gap(3)] +
                   date_group(mon, 9, FG),
    )

    header = render.Padding(
        pad = (1, 0, 0, 0),
        child = render.Row(
            cross_align = "center",
            children = [
                render.Image(src = PLANE),
                gap(3),
                render.Text(label, font = "tom-thumb", color = FG),
            ],
        ),
    )

    return render.Box(
        width = 64,
        height = 32,
        color = BG,
        child = render.Column(
            children = [
                header,
                render.Box(width = 64, height = 1),
                render.Box(width = 64, height = 14, child = time_row),
                render.Box(width = 64, height = 2),
                render.Box(width = 64, height = 7, child = date_row),
            ],
        ),
    )

# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
def main(config):
    tz = config.get("$tz", DEFAULT_TZ)
    now = time.now().in_location(tz)

    hour24 = config.bool("hour24", True)
    animate = config.bool("flip", True)
    label = config.get("label", "DEPARTURES")

    hh = now.format("15" if hour24 else "03")
    mm = now.format("04")
    day = now.format("Mon").upper()
    dd = now.format("02")
    mon = now.format("Jan").upper()

    frames = [
        build_frame(f, label, hh, mm, day, dd, mon, animate)
        for f in range(TOTAL_FRAMES)
    ]

    return render.Root(
        delay = FRAME_MS,
        show_full_animation = True,
        child = render.Animation(children = frames),
    )

def get_schema():
    return schema.Schema(
        version = "1",
        fields = [
            schema.Dropdown(
                id = "label",
                name = "Board label",
                desc = "Header text, in the language of your favourite airport.",
                icon = "planeDeparture",
                default = "DEPARTURES",
                options = [schema.Option(display = d, value = v) for d, v in LABELS],
            ),
            schema.Toggle(
                id = "hour24",
                name = "24-hour time",
                desc = "Use 24-hour time, as European boards do.",
                icon = "clock",
                default = True,
            ),
            schema.Toggle(
                id = "flip",
                name = "Split-flap animation",
                desc = "Flip the tiles into place each time the app appears.",
                icon = "rotate",
                default = True,
            ),
        ],
    )
