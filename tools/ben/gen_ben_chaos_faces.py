#!/usr/bin/env python3
"""
Generates Chaos Mode's faces (src/ben/ben_chaos_faces.inc.c): what every person in Termina wears over their own face
in Chaos Mode (src/ben/ben_chaos.c draws one on each, at the head it finds on their skeleton).

A long pale face like old porcelain, greying towards its edges, with nothing behind the eyes: two deep black
sockets, too big and a little too low. Two of them, and each person gets one:
- the grin: a pin of white light far down in each socket, and a black slit of a smile drawn up into the cheeks,
  much too wide;
- the gape: the sockets empty, black run down from them like tears, and the mouth hanging open, long and black.

The face (sChaosFacePlateDL), then one of its two looks (sChaosFaceGrinDL or sChaosFaceGapeDL), drawn unlit and
unfogged, so they're there in the dark (and Chaos Mode's rot doesn't reach them). Model space: +Y up,
+Z forward (where the face looks), +X to its left; the origin is the neck, where the face's chin starts. 1/100 of a
world unit at scale 0.01; ben_chaos.c scales it to the head it covers (CHAOS_FACE_WIDTH is its width here).

Usage: tools/ben/gen_ben_chaos_faces.py [output file]
"""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from modelkit import Mesh, RingSurface, gfx, setup_dl  # noqa: E402
from gen_ben_visitors import (  # noqa: E402
    band, bumpy, coloured_parts, disc_on, drip, facing_out, noise, resampled, stroke,
)

OUT = Path(__file__).resolve().parents[2] / "src/ben/ben_chaos_faces.inc.c"

# Opaque, unlit, no fog: colour = vertex colour x primitive colour (so it can be dimmed), front faces only
FACE_OPA = ("G_RM_PASS, G_RM_AA_ZB_OPA_SURF2",
            "SHADE, 0, PRIMITIVE, 0, 0, 0, 0, 1, 0, 0, 0, COMBINED, 0, 0, 0, COMBINED",
            "G_ZBUFFER | G_SHADE | G_CULL_BACK | G_SHADING_SMOOTH")

BLACK = (4, 2, 4)
SOCKET_X = 108
SOCKET_Y = 360


def face_surface():
    """A long oval face, narrow at the chin, from the neck (y 0) to the brow."""
    return RingSurface(resampled([
        (40, 40, 70, 60, 2.0),
        (110, 150, 170, 55, 2.0),
        (220, 215, 215, 45, 2.0),
        (360, 245, 240, 35, 2.0),
        (500, 255, 245, 25, 2.0),
        (640, 240, 230, 15, 2.0),
        (760, 200, 200, 5, 2.0),
        (850, 120, 140, 0, 2.0),
        (890, 30, 60, 0, 2.0),
    ], 90), 12, bump=bumpy(5, 23.0, 2.0))


def front_quads(surface):
    quads = []
    for k in range(len(surface.rings) - 1):
        r0 = surface.ring_points(surface.rings[k])
        r1 = surface.ring_points(surface.rings[k + 1])
        for i in range(len(r0)):
            j = (i + 1) % len(r0)
            q = [r0[i], r0[j], r1[j], r1[i]]
            cz = surface.params(q[0][1])[3]
            if sum(p[2] for p in q) / 4 > cz - 10:  # only the front half: the rest is their own head
                quads.append(facing_out(q, surface))
    return quads


def skin(surface):
    def colour(p):
        x, y, z = p
        _, rx, rz, cz, _ = surface.params(y)
        side = min(1.0, abs(x) / max(rx, 1.0))
        n = noise(x * 3, y * 3, z * 3, 5.0)
        v = 236 - 120 * side ** 2.2 + 8 * n
        if abs(abs(x) - SOCKET_X) < 120 and abs(y - SOCKET_Y) < 150:  # bruised grey round the sockets
            d = math.hypot((abs(x) - SOCKET_X) / 120.0, (y - SOCKET_Y) / 150.0)
            v -= 70 * max(0.0, 1.0 - d) ** 1.5
        v = max(0, v)
        return (int(v), int(max(0, v - 4)), int(max(0, v - 10)))
    return colour


def sockets(surface, deep):
    parts = []
    rims = []
    holes = []
    for s in (-1, 1):
        rims += disc_on(surface, s * SOCKET_X, SOCKET_Y, 92, 118, 2, n=14, rings=1, wobble=0.18, seed=s + 1.0)
        holes += disc_on(surface, s * SOCKET_X, SOCKET_Y - 6, 76, 102, 4, n=14, rings=2, wobble=0.12, seed=s + 2.0)
    parts.append(((40, 30, 36), rims))
    parts.append((BLACK, holes))
    if not deep:  # a pin of light far down in each
        pins = []
        for s in (-1, 1):
            pins += disc_on(surface, s * (SOCKET_X - 6), SOCKET_Y - 22, 11, 11, 6, n=8, rings=1)
        parts.append(((236, 236, 228), pins))
    return parts


def grin(surface):
    w = 232

    def top(x):
        return 150 + 105 * (min(abs(x), w) / w) ** 2.4

    def bottom(x):
        return top(x) - (8 + 30 * max(0.0, 1 - (min(abs(x), w) / w) ** 2))

    return [((60, 30, 34), band(surface, -w - 8, w + 8, lambda x: top(x) + 9, lambda x: bottom(x) - 9, 3, steps=18)),
            (BLACK, band(surface, -w, w, top, bottom, 5, steps=18))]


def gape(surface):
    tears = []
    for s in (-1, 1):
        tears += stroke(surface, drip(s * SOCKET_X + s * 22, SOCKET_Y - 90, 150 + 50 * (s > 0), 16, s + 4.0), 22, 6,
                        taper=True, seg=50)
    return [((50, 26, 30), disc_on(surface, 0, 175, 80, 122, 3, n=16, rings=1, wobble=0.15, seed=7.0)),
            (BLACK, disc_on(surface, 0, 175, 64, 108, 5, n=16, rings=2, wobble=0.15, seed=8.0)),
            ((8, 4, 6), tears)]


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT
    surface = face_surface()
    plate = (skin(surface), front_quads(surface))
    mesh = Mesh("sChaosFaceVtx")
    dls = [gfx("sChaosFacePlateDL", coloured_parts(mesh, [plate])),
           gfx("sChaosFaceGrinDL", coloured_parts(mesh, sockets(surface, False) + grin(surface))),
           gfx("sChaosFaceGapeDL", coloured_parts(mesh, sockets(surface, True) + gape(surface)))]
    setup = setup_dl("sChaosFaceSetupDL", FACE_OPA,
                     "The faces: opaque, unlit, no fog; colour = vertex colour x primitive colour")
    text = f"""// Generated by tools/ben/gen_ben_chaos_faces.py; edit that script instead of this file.
// Chaos Mode's faces. +Y up, +Z forward, +X to its left; the origin is the neck. 1/100 of a world unit.
// clang-format off

#define CHAOS_FACE_WIDTH 510.0f // how wide one is, in its own units

{mesh.vtx_array()}
{setup}
{chr(10).join(dls)}
// clang-format on
"""
    out.write_text(text)
    print(f"wrote {out} ({len(mesh.vtx)} vertices)")


if __name__ == "__main__":
    main()
