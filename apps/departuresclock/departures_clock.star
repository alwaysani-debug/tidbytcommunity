"""
Applet: Departures Clock
Summary: Split-flap airport board clock
Description: A classic European airport departures-board clock. Amber
  characters on dark flap tiles in a brown frame, a 12-hour time beside a
  time-of-day icon, and the day and date below. Every tile flips through its
  characters and settles in turn, like a Solari board.
Author: Anita Bhatia
"""

load("render.star", "render")
load("schema.star", "schema")
load("time.star", "time")

# ---------------------------------------------------------------------------
# Palette: classic airport board (brown frame, dark flaps, amber letters)
# ---------------------------------------------------------------------------
BG = "#4E3F2A"  # brown frame
TILE = "#1E1A14"  # dark flap
TILE_FLIP = "#2C261C"  # flap mid-turn
SPLIT = "#0E0C09"  # hinge line
FG = "#F0CC3C"  # amber character
FG_FLIP = "#8C7628"  # character mid-turn

DEFAULT_TZ = "America/Los_Angeles"

DIGITS = "0123456789"
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

# ---------------------------------------------------------------------------
# Timing: 70 ms frames, about 15 s on screen.
# Each flap turns every STEP frames (140 ms), and tiles start in turn.
# ---------------------------------------------------------------------------
FRAME_MS = 70
TOTAL_FRAMES = 215
FLIP_START = 5  # frames before the first tile settles
STAGGER = 3  # frames between neighbouring tiles settling
STEP = 2  # frames per flap turn (higher = slower flip)
TIME_TILES = 4

# ---------------------------------------------------------------------------
# Time-of-day icons: 11x11 pixel grids ("X" = dark pixel), drawn in a
# 13x13 white rounded square like the plane on a real board (no emoji)
# ---------------------------------------------------------------------------
ICON_BG = "#F5F5F0"
ICON_FG = "#1E1A14"

SUN = [
    ".....X.....",
    "..X.....X..",
    "...........",
    "....XXX....",
    "...XXXXX...",
    "X..XXXXX..X",
    "...XXXXX...",
    "....XXX....",
    "...........",
    "..X.....X..",
    ".....X.....",
]
SUNRISE = [
    ".....X.....",
    "....XXX....",
    "...X.X.X...",
    ".....X.....",
    ".X.......X.",
    "...XXXXX...",
    "..XXXXXXX..",
    "..XXXXXXX..",
    "...........",
    "XXXXXXXXXXX",
    "...........",
]
SUNSET = [
    ".....X.....",
    "...X.X.X...",
    "....XXX....",
    ".....X.....",
    ".X.......X.",
    "...XXXXX...",
    "..XXXXXXX..",
    "..XXXXXXX..",
    "...........",
    "XXXXXXXXXXX",
    "...........",
]
MOON = [
    "...XXX.....",
    "..XXX....X.",
    ".XXX.......",
    ".XX........",
    ".XX.....X..",
    ".XX........",
    ".XXX.......",
    "..XXXX.....",
    "...XXXXX...",
    ".....XX....",
    "...........",
]

def icon_pixel(rows, x, y):
    """Colour of one pixel of the 13x13 icon, or None for transparent."""
    if (x in (0, 12) and y in (0, 1, 11, 12)) or (y in (0, 12) and x in (0, 1, 11, 12)):
        return None  # rounded corner
    if x >= 1 and x <= 11 and y >= 1 and y <= 11 and rows[y - 1][x - 1] == "X":
        return ICON_FG
    return ICON_BG

def pixel_icon(rows):
    """Draw an icon grid as rows of boxes, merging runs of the same colour."""
    lines = []
    for y in range(13):
        segs = []
        run_color = icon_pixel(rows, 0, y)
        run_len = 0
        for x in range(13):
            c = icon_pixel(rows, x, y)
            if c == run_color:
                run_len += 1
            else:
                segs.append(render.Box(width = run_len, height = 1, color = run_color) if run_color else render.Box(width = run_len, height = 1))
                run_color = c
                run_len = 1
        segs.append(render.Box(width = run_len, height = 1, color = run_color) if run_color else render.Box(width = run_len, height = 1))
        lines.append(render.Row(children = segs))
    return render.Column(children = lines)

def icon_for(hour):
    if hour >= 5 and hour < 8:
        return SUNRISE
    if hour >= 8 and hour < 17:
        return SUN
    if hour >= 17 and hour < 20:
        return SUNSET
    return MOON

DATE_FORMATS = [
    ("SAT 12.13.26 (MM.DD.YY)", "euro"),
    ("SAT 12 DEC", "short"),
    ("SATURDAY", "weekday"),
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

    Like a real Solari flap, a tile steps forward one character every STEP
    frames and lands exactly on its target at frame `settle`. A blank target
    stays blank, like an empty flap.
    """
    if frame >= settle:
        return target
    cs = charset_for(target)
    if target not in cs:
        return target
    n = len(cs)
    steps = (settle - frame + STEP - 1) // STEP
    return cs[(cs.index(target) - steps + n * 100) % n]

# ---------------------------------------------------------------------------
# Tiles
# ---------------------------------------------------------------------------
def gap(w):
    return render.Box(width = w, height = 1)

def big_tile(ch, flipping):
    """11x20 flap for the time digits, with the hinge line across the middle."""
    return render.Stack(
        children = [
            render.Box(
                width = 11,
                height = 20,
                color = TILE_FLIP if flipping else TILE,
                child = render.Text(ch, font = "10x20", color = FG_FLIP if flipping else FG),
            ),
            render.Padding(
                pad = (0, 10, 0, 0),
                child = render.Box(width = 11, height = 1, color = SPLIT),
            ),
        ],
    )

def small_tile(ch, flipping):
    """5x7 flap for the date row."""
    return render.Box(
        width = 5,
        height = 7,
        color = TILE_FLIP if flipping else TILE,
        child = render.Text(ch, font = "tom-thumb", color = FG_FLIP if flipping else FG),
    )

def dot_cell():
    """A narrow cell holding an amber full stop, for dates like 12.13.26."""
    return render.Column(
        children = [
            render.Box(width = 3, height = 5),
            render.Row(children = [gap(1), render.Box(width = 1, height = 1, color = FG), gap(1)]),
            render.Box(width = 3, height = 1),
        ],
    )

def colon(on):
    dot = FG if on else BG
    return render.Box(
        width = 5,
        height = 20,
        child = render.Column(
            cross_align = "center",
            children = [
                render.Box(width = 2, height = 2, color = dot),
                render.Box(width = 2, height = 5),
                render.Box(width = 2, height = 2, color = dot),
            ],
        ),
    )

# ---------------------------------------------------------------------------
# Rows
# ---------------------------------------------------------------------------
def time_row(hh, mm, frame, animate):
    t = []
    for i, c in enumerate((hh + mm).elems()):
        settle = FLIP_START + i * STAGGER if animate else 0
        t.append(big_tile(flap_char(c, frame, settle), frame < settle))

    settled = (not animate) or frame >= FLIP_START + TIME_TILES * STAGGER
    colon_on = (not settled) or ((frame // 7) % 2 == 0)  # ~0.5 s on, 0.5 s off

    return render.Row(
        children = [t[0], gap(1), t[1], colon(colon_on), t[2], gap(1), t[3]],
    )

def date_row(text, frame, animate):
    """Bottom row of 5x7 flaps. Spaces become gaps, full stops become dots.
    The date starts flipping after the time tiles."""
    kids = []
    order = TIME_TILES
    prev_tile = False
    for c in text.elems():
        if c == " ":
            kids.append(gap(3))
            prev_tile = False
            continue
        if c == ".":
            kids.append(dot_cell())
            prev_tile = False
            continue
        if prev_tile:
            kids.append(gap(1))
        settle = FLIP_START + order * STAGGER if animate else 0
        kids.append(small_tile(flap_char(c, frame, settle), frame < settle))
        order += 1
        prev_tile = True
    return render.Row(children = kids)

def date_text(now, fmt):
    day = now.format("Mon").upper()
    if fmt == "short":
        return day + " " + now.format("02") + " " + now.format("Jan").upper()
    if fmt == "weekday":
        return now.format("Monday").upper()
    return day + " " + now.format("01.02.06")  # MM.DD.YY

# ---------------------------------------------------------------------------
# One frame of the board
# ---------------------------------------------------------------------------
def build_frame(frame, icon, hh, mm, date_str, animate):
    top = render.Row(
        cross_align = "center",
        children = [
            render.Box(width = 13, height = 20, child = icon),
            time_row(hh, mm, frame, animate),
        ],
    )

    return render.Box(
        width = 64,
        height = 32,
        color = BG,
        child = render.Column(
            children = [
                render.Box(width = 64, height = 1),
                render.Box(width = 64, height = 20, child = top),
                render.Box(width = 64, height = 3),
                render.Box(width = 64, height = 7, child = date_row(date_str, frame, animate)),
            ],
        ),
    )

# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
def main(config):
    tz = config.get("$tz", DEFAULT_TZ)
    now = time.now().in_location(tz)

    animate = config.bool("flip", True)
    fmt = config.get("date_format", "euro")

    # 12-hour time. A single-digit hour gets an empty flap in front (" 9:05").
    hour = now.format("3")
    hh = hour if len(hour) == 2 else " " + hour
    mm = now.format("04")

    icon = pixel_icon(icon_for(now.hour))  # drawn once, reused every frame
    date_str = date_text(now, fmt)

    frames = [
        build_frame(f, icon, hh, mm, date_str, animate)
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
                id = "date_format",
                name = "Date style",
                desc = "How the date reads on the bottom row.",
                icon = "calendar",
                default = "euro",
                options = [schema.Option(display = d, value = v) for d, v in DATE_FORMATS],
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
