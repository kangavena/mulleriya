#!/usr/bin/env python3
"""
Generate supersampled (4x AA) crisp transparent PNG UI icons & 9-province tactical emblems
for Mulleriya's Free Fire / PUBG style HUD, Lobby, and Loadout.
"""

import math
import os
from PIL import Image, ImageDraw

OUT_DIR = "/www/wwwroot/mulleriya/godot_client/assets/ui"


def ss_canvas(size: int, draw_fn):
    s = size * 4
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    draw_fn(d, s)
    return im.resize((size, size), Image.Resampling.LANCZOS)


def ss_rect_canvas(w: int, h: int, draw_fn):
    sw, sh = w * 4, h * 4
    im = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    draw_fn(d, sw, sh)
    return im.resize((w, h), Image.Resampling.LANCZOS)


def hex_rgb(hx: str, a=255):
    hx = hx.lstrip("#")
    return (int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16), a)


def make_emblems():
    provs = [
        ("basnahira", "#1E90FF", "lotus"),
        ("dakuna", "#DC2626", "bastion"),
        ("uthura", "#F97316", "palmyra"),
        ("madhyama", "#9333EA", "tusker"),
        ("wayamba", "#14B8A6", "hawk"),
        ("uthuru_mada", "#D97706", "stupa"),
        ("nagenahira", "#06B6D4", "anchor"),
        ("uva", "#16A34A", "arch"),
        ("sabaragamuwa", "#2563EB", "gem"),
    ]
    for pid, col_hex, motif in provs:
        col = hex_rgb(col_hex)
        gold = (245, 200, 66, 255)
        dark = (14, 22, 34, 245)

        def draw_emblem(d: ImageDraw.ImageDraw, s: int, c=col, m=motif):
            cx, cy = s // 2, s // 2
            pad = int(s * 0.08)
            # Hexagonal / shield frame
            pts = [
                (cx, pad),
                (s - pad, int(s * 0.25)),
                (s - pad - int(s * 0.06), int(s * 0.68)),
                (cx, s - pad),
                (pad + int(s * 0.06), int(s * 0.68)),
                (pad, int(s * 0.25)),
            ]
            d.polygon(pts, fill=dark, outline=c, width=int(s * 0.045))
            # Inner highlight border
            d.polygon([(int(cx + (x - cx) * 0.84), int(cy + (y - cy) * 0.84)) for x, y in pts], outline=gold, width=int(s * 0.018))

            fg = (248, 250, 252, 255)
            if m == "lotus":
                d.polygon([(cx, int(s*0.20)), (int(s*0.58), int(s*0.42)), (int(s*0.53), int(s*0.78)), (int(s*0.47), int(s*0.78)), (int(s*0.42), int(s*0.42))], fill=gold)
                d.ellipse([int(s*0.36), int(s*0.26), int(s*0.64), int(s*0.48)], fill=c, outline=fg, width=int(s*0.02))
            elif m == "bastion":
                d.rectangle([int(s*0.28), int(s*0.44), int(s*0.72), int(s*0.76)], fill=c, outline=fg, width=int(s*0.02))
                for bx in (0.28, 0.44, 0.60):
                    d.rectangle([int(s*bx), int(s*0.34), int(s*(bx+0.12)), int(s*0.44)], fill=gold)
            elif m == "palmyra":
                d.rectangle([int(s*0.46), int(s*0.34), int(s*0.54), int(s*0.78)], fill=gold)
                for a in range(-60, 61, 30):
                    rad = math.radians(a - 90)
                    d.line([(cx, int(s*0.36)), (int(cx + math.cos(rad)*s*0.24), int(s*0.36 + math.sin(rad)*s*0.22))], fill=fg, width=int(s*0.04))
            elif m == "tusker":
                d.ellipse([int(s*0.30), int(s*0.28), int(s*0.70), int(s*0.64)], fill=c, outline=gold, width=int(s*0.025))
                d.arc([int(s*0.22), int(s*0.46), int(s*0.48), int(s*0.76)], 90, 250, fill=fg, width=int(s*0.045))
                d.arc([int(s*0.52), int(s*0.46), int(s*0.78), int(s*0.76)], -70, 90, fill=fg, width=int(s*0.045))
            elif m == "hawk":
                d.polygon([(cx, int(s*0.24)), (int(s*0.78), int(s*0.46)), (cx, int(s*0.74)), (int(s*0.22), int(s*0.46))], fill=c, outline=fg, width=int(s*0.025))
                d.polygon([(cx, int(s*0.34)), (int(s*0.62), int(s*0.46)), (cx, int(s*0.62)), (int(s*0.38), int(s*0.46))], fill=gold)
            elif m == "stupa":
                d.chord([int(s*0.26), int(s*0.38), int(s*0.74), int(s*0.86)], 180, 360, fill=fg, outline=gold, width=int(s*0.025))
                d.polygon([(cx, int(s*0.20)), (int(s*0.55), int(s*0.40)), (int(s*0.45), int(s*0.40))], fill=gold)
            elif m == "anchor":
                d.line([(cx, int(s*0.26)), (cx, int(s*0.74))], fill=fg, width=int(s*0.045))
                d.line([(int(s*0.34), int(s*0.38)), (int(s*0.66), int(s*0.38))], fill=gold, width=int(s*0.04))
                d.arc([int(s*0.28), int(s*0.46), int(s*0.72), int(s*0.76)], 10, 170, fill=fg, width=int(s*0.045))
            elif m == "arch":
                d.rectangle([int(s*0.24), int(s*0.36), int(s*0.76), int(s*0.44)], fill=gold)
                for ax in (0.30, 0.50, 0.70):
                    d.chord([int(s*(ax-0.08)), int(s*0.44), int(s*(ax+0.08)), int(s*0.72)], 180, 360, fill=c, outline=fg, width=int(s*0.025))
            elif m == "gem":
                d.polygon([(cx, int(s*0.24)), (int(s*0.72), int(s*0.46)), (cx, int(s*0.76)), (int(s*0.28), int(s*0.46))], fill=c, outline=fg, width=int(s*0.03))
                d.polygon([(cx, int(s*0.32)), (int(s*0.60), int(s*0.46)), (cx, int(s*0.64)), (int(s*0.40), int(s*0.46))], fill=gold)

        ss_canvas(128, draw_emblem).save(os.path.join(OUT_DIR, f"emblem_{pid}.png"))


def make_weapon_icons():
    fg = (242, 246, 252, 255)
    acc = (245, 195, 58, 255)

    def draw_t56(d: ImageDraw.ImageDraw, w: int, h: int):
        # Stock, receiver, curved mag, barrel
        d.polygon([(int(w*0.08), int(h*0.42)), (int(w*0.28), int(h*0.36)), (int(w*0.28), int(h*0.54)), (int(w*0.08), int(h*0.66))], fill=acc)
        d.rectangle([int(w*0.28), int(h*0.34), int(w*0.62), int(h*0.52)], fill=fg)
        d.rectangle([int(w*0.62), int(h*0.38), int(w*0.92), int(h*0.44)], fill=fg)
        d.polygon([(int(w*0.46), int(h*0.52)), (int(w*0.54), int(h*0.52)), (int(w*0.60), int(h*0.84)), (int(w*0.50), int(h*0.86))], fill=acc)
        d.rectangle([int(w*0.32), int(h*0.52), int(w*0.38), int(h*0.74)], fill=fg)

    def draw_mp5(d: ImageDraw.ImageDraw, w: int, h: int):
        d.rectangle([int(w*0.18), int(h*0.34), int(w*0.64), int(h*0.54)], fill=fg)
        d.rectangle([int(w*0.64), int(h*0.38), int(w*0.82), int(h*0.46)], fill=acc)
        d.rectangle([int(w*0.48), int(h*0.54), int(w*0.55), int(h*0.86)], fill=acc)
        d.rectangle([int(w*0.26), int(h*0.54), int(w*0.34), int(h*0.76)], fill=fg)

    def draw_awm(d: ImageDraw.ImageDraw, w: int, h: int):
        d.rectangle([int(w*0.08), int(h*0.42), int(w*0.58), int(h*0.56)], fill=acc)
        d.rectangle([int(w*0.58), int(h*0.44), int(w*0.95), int(h*0.49)], fill=fg)
        # 4x Scope
        d.rectangle([int(w*0.30), int(h*0.24), int(w*0.56), int(h*0.34)], fill=fg)
        d.rectangle([int(w*0.38), int(h*0.34), int(w*0.48), int(h*0.42)], fill=fg)
        d.rectangle([int(w*0.24), int(h*0.56), int(w*0.32), int(h*0.76)], fill=fg)

    def draw_pistol(d: ImageDraw.ImageDraw, w: int, h: int):
        d.rectangle([int(w*0.26), int(h*0.28), int(w*0.76), int(h*0.44)], fill=fg)
        d.polygon([(int(w*0.28), int(h*0.44)), (int(w*0.42), int(h*0.44)), (int(w*0.36), int(h*0.82)), (int(w*0.22), int(h*0.82))], fill=acc)

    def draw_med(d: ImageDraw.ImageDraw, w: int, h: int):
        d.rounded_rectangle([int(w*0.22), int(h*0.20), int(w*0.78), int(h*0.80)], radius=int(h*0.1), fill=(34, 197, 94, 255), outline=fg, width=int(h*0.04))
        d.rectangle([int(w*0.44), int(h*0.32), int(w*0.56), int(h*0.68)], fill=fg)
        d.rectangle([int(w*0.34), int(h*0.44), int(w*0.66), int(h*0.56)], fill=fg)

    def draw_frag(d: ImageDraw.ImageDraw, w: int, h: int):
        d.ellipse([int(w*0.30), int(h*0.30), int(w*0.70), int(h*0.82)], fill=(239, 68, 68, 255), outline=fg, width=int(h*0.04))
        d.rectangle([int(w*0.42), int(h*0.18), int(w*0.58), int(h*0.32)], fill=acc)
        d.ellipse([int(w*0.56), int(h*0.14), int(w*0.70), int(h*0.28)], outline=fg, width=int(h*0.035))

    ss_rect_canvas(144, 64, draw_t56).save(os.path.join(OUT_DIR, "icon_t56.png"))
    ss_rect_canvas(144, 64, draw_mp5).save(os.path.join(OUT_DIR, "icon_mp5.png"))
    ss_rect_canvas(144, 64, draw_awm).save(os.path.join(OUT_DIR, "icon_awm.png"))
    ss_rect_canvas(144, 64, draw_pistol).save(os.path.join(OUT_DIR, "icon_pistol.png"))
    ss_rect_canvas(64, 64, draw_med).save(os.path.join(OUT_DIR, "icon_medkit.png"))
    ss_rect_canvas(64, 64, draw_frag).save(os.path.join(OUT_DIR, "icon_grenade.png"))


def make_hud_icons():
    fg = (250, 252, 255, 255)
    gold = (250, 204, 21, 255)

    def draw_fire(d: ImageDraw.ImageDraw, s: int):
        d.ellipse([int(s*0.10), int(s*0.10), int(s*0.90), int(s*0.90)], fill=(220, 38, 38, 225), outline=gold, width=int(s*0.05))
        # Bullet icon inside
        d.polygon([(int(s*0.50), int(s*0.22)), (int(s*0.62), int(s*0.42)), (int(s*0.62), int(s*0.74)), (int(s*0.38), int(s*0.74)), (int(s*0.38), int(s*0.42))], fill=fg)

    def draw_scope(d: ImageDraw.ImageDraw, s: int):
        d.ellipse([int(s*0.18), int(s*0.18), int(s*0.82), int(s*0.82)], outline=fg, width=int(s*0.06))
        d.line([(s//2, int(s*0.08)), (s//2, int(s*0.38))], fill=gold, width=int(s*0.05))
        d.line([(s//2, int(s*0.62)), (s//2, int(s*0.92))], fill=gold, width=int(s*0.05))
        d.line([(int(s*0.08), s//2), (int(s*0.38), s//2)], fill=gold, width=int(s*0.05))
        d.line([(int(s*0.62), s//2), (int(s*0.92), s//2)], fill=gold, width=int(s*0.05))

    def draw_jump(d: ImageDraw.ImageDraw, s: int):
        d.polygon([(s//2, int(s*0.18)), (int(s*0.78), int(s*0.52)), (int(s*0.60), int(s*0.52)), (int(s*0.60), int(s*0.80)), (int(s*0.40), int(s*0.80)), (int(s*0.40), int(s*0.52)), (int(s*0.22), int(s*0.52))], fill=fg)

    def draw_crouch(d: ImageDraw.ImageDraw, s: int):
        d.ellipse([int(s*0.40), int(s*0.20), int(s*0.60), int(s*0.40)], fill=fg)
        d.line([(s//2, int(s*0.40)), (int(s*0.34), int(s*0.62)), (int(s*0.56), int(s*0.80))], fill=fg, width=int(s*0.09))
        d.line([(int(s*0.48), int(s*0.46)), (int(s*0.72), int(s*0.52))], fill=gold, width=int(s*0.07))

    def draw_reload(d: ImageDraw.ImageDraw, s: int):
        d.arc([int(s*0.18), int(s*0.18), int(s*0.82), int(s*0.82)], 30, 315, fill=fg, width=int(s*0.08))
        d.polygon([(int(s*0.76), int(s*0.18)), (int(s*0.88), int(s*0.42)), (int(s*0.62), int(s*0.38))], fill=gold)

    def draw_sprint(d: ImageDraw.ImageDraw, s: int):
        d.ellipse([int(s*0.52), int(s*0.14), int(s*0.70), int(s*0.32)], fill=gold)
        d.line([(int(s*0.55), int(s*0.34)), (int(s*0.42), int(s*0.58)), (int(s*0.26), int(s*0.84))], fill=fg, width=int(s*0.08))
        d.line([(int(s*0.44), int(s*0.56)), (int(s*0.72), int(s*0.82))], fill=fg, width=int(s*0.08))
        d.line([(int(s*0.26), int(s*0.42)), (int(s*0.76), int(s*0.42))], fill=fg, width=int(s*0.07))

    def draw_parachute(d: ImageDraw.ImageDraw, s: int):
        d.chord([int(s*0.14), int(s*0.14), int(s*0.86), int(s*0.66)], 180, 360, fill=gold, outline=fg, width=int(s*0.04))
        d.line([(int(s*0.18), int(s*0.42)), (s//2, int(s*0.78))], fill=fg, width=int(s*0.04))
        d.line([(int(s*0.82), int(s*0.42)), (s//2, int(s*0.78))], fill=fg, width=int(s*0.04))
        d.ellipse([int(s*0.44), int(s*0.74), int(s*0.56), int(s*0.86)], fill=fg)

    def draw_vehicle(d: ImageDraw.ImageDraw, s: int):
        d.ellipse([int(s*0.14), int(s*0.14), int(s*0.86), int(s*0.86)], outline=gold, width=int(s*0.08))
        d.line([(int(s*0.16), s//2), (int(s*0.84), s//2)], fill=fg, width=int(s*0.07))
        d.line([(s//2, s//2), (s//2, int(s*0.84))], fill=fg, width=int(s*0.07))

    for name, fn in [
        ("icon_fire", draw_fire),
        ("icon_scope", draw_scope),
        ("icon_jump", draw_jump),
        ("icon_crouch", draw_crouch),
        ("icon_reload", draw_reload),
        ("icon_sprint", draw_sprint),
        ("icon_parachute", draw_parachute),
        ("icon_vehicle", draw_vehicle),
    ]:
        ss_canvas(96, fn).save(os.path.join(OUT_DIR, f"{name}.png"))


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    make_emblems()
    make_weapon_icons()
    make_hud_icons()
    print("Generated UI icons & 9 province emblems in", OUT_DIR)


if __name__ == "__main__":
    main()
