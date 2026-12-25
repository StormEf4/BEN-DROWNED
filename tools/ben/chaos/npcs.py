"""What Chaos Mode does to each of the game's NPCs: a different thing to every one.

@npc(object, size, at, eye, mouth) names an object and says where its face is, over what model.py finds by itself:
size is a head unit in the object's own, `at` the middle of the eyes from where it looked for them, eye how far each is
from there, and mouth how far below. The rest is Model's. Only positions are here; every mesh is the player's own.
"""
import math

from mesh import lerp
from model import BLACK, BLOOD, BONE, FLESH, HAIR, TEETH, WHITE  # noqa: F401

NPCS = {}
OBJECTS = {}  # name: anims (the idle pose of each skeleton), and what its actors draw that isn't in its skeleton:
#   attach  {display list: (skeleton, limb)}, over that limb; a third: only with that swap
#   swaps   [{(skeleton, limb): display list}], in place of those limbs; bare: it's never seen without one of them
#   overlays  the actors' files that any of those are in
RED, EMBER, PALE = (255, 40, 24), (255, 150, 40), (240, 240, 230)


def npc(obj, size=None, at=None, eye=0.15, mouth=-0.3, **kw):
    def add(fn):
        kw.update(size=size, at=at, eyes=[(-eye, 0), (eye, 0)], mouth=(0, mouth))
        NPCS.setdefault("object_" + obj, []).append((fn, dict(kw)))
        return fn
    return add


def objects(obj, **kw):
    OBJECTS["object_" + obj] = kw


# ---- Clock Town ------------------------------------------------------------------------------------------------------
@npc("an1", 1361, (0, 0.295), 0.13, -0.305)
def anju(m):  # the scream that never ends: her jaw is on her chest
    m.waste(0.6, -0.3, 0.6)
    m.jaw(1.9, -0.17)
    m.squeeze(0.8, -1.2, -0.3)
    m.sockets(0.095, 0.11, depth=0.22)
    p = m.pit((0, -0.52), 0.1, 0.27, depth=0.24)
    m.fangs(p, 12, 0.05, 0.02, arc=(20, 160))
    m.fangs(p, 8, 0.04, 0.02, arc=(210, 330))
    m.long_arms(1.35)
    m.fingers(4, 0.5)
    m.tongue(p, 0.5, 0.045, curl=0.08)
    for e in m.eyes:
        m.veins(e, 4, 0.18)
        m.drips(e, 3, 0.36, (8, 2, 4), 0.015, 0.06)
    m.bib(0.9, 1.1, 0.17, n=3)
    m.spines(6, 0.22)


@npc("ah", 1830, None, 0.125, -0.24)
def anjus_mother(m):  # eyes sewn shut above a smile cut to the ears
    m.stare("blank")
    m.belly(0.2, -0.1)
    for e in m.eyes:
        m.stitch((e[0] - 0.09, e[1] + 0.02 * (e[0] > 0)), (e[0] + 0.09, e[1] - 0.02 * (e[0] > 0)), 5, 0.045)
    m.squeeze(1.15, -0.4, -0.12)
    p = m.pit("mouth", 0.24, 0.085, bend=0.12, depth=0.16)
    m.grin(p, 11)
    m.neck(0.45, bow=0.08, r=0.1)
    for e in m.eyes:
        m.drips(e, 3, 0.2, (20, 8, 8), 0.01, 0.06)
    m.stitch((-0.24, m.mouth[1] + 0.02), (-0.42, m.mouth[1] + 0.2), 4, 0.04)
    m.stitch((0.24, m.mouth[1] + 0.02), (0.42, m.mouth[1] + 0.2), 4, 0.04)
    m.fingers(4, 0.45)
    m.stitch((-0.2, 0.28), (-0.16, -0.62), 9, 0.1, 0.02, fr=m.all)  # she was opened, and there was room
    m.drips((-0.17, -0.3), 3, 0.5, wide=0.022, spread=0.08, fr=m.all)
    for s in (-1, 1):  # her needles, through her bun
        m.horn([[-s * 0.42, 0.46, -0.86], [s * 0.46, 0.76, -0.7]], [0.014, 0.012], (176, 176, 186), n=3, limbs=[m.head] * 2, sore=0)


@npc("bal", 750, None, 0.194, -0.344, torso=2, arms=[(9, 10, 12), (16, 17, 19)])
def tingle(m):  # all grin
    m.squeeze(1.25, -0.5, -0.2)
    m.stare("blank")
    for e, look in zip(m.eyes, ((-35, 20), (30, -25))):
        m.eyeball(e, 0.15, look, (30, 60, 30), out=0.9)
    p = m.pit("mouth", 0.36, 0.15, bend=0.16, depth=0.25)
    m.fangs(p, 22, 0.12, 0.022)
    m.fingers(4, 0.9, 0.03)
    m.tongue(p, 0.6, 0.06, curl=-0.25)
    for e in m.eyes:
        m.veins(e, 5, 0.24)
    m.palm_eyes(0.1, (30, 60, 30))
    up = m.on(6)  # it isn't gas in there
    m.eyeball((0, 0.1), 0.95, (0, -25), (200, 150, 30), pupil=0.3, out=0.35, fr=up, seg=10)
    m.veins((0, 0.1), 9, 2.1, (96, 6, 20), 0.05, fr=up)


@npc("sdn", 1235, (0, -0.085), 0.16, -0.287)
def guard(m):  # nothing under the helmet but a mouth, the wrong way up
    m.waste(0.68, -0.3, 0.55)
    m.slide((0, -0.15), 0.2, (0, 0, -0.12))
    p = m.pit((0, -0.24), 0.075, 0.2, depth=0.22)
    m.fangs(p, 14, 0.07, 0.02)
    m.neck(0.55, 0.05, r=0.1, bow=-0.06, collar=0.2)
    m.long_arms(1.3)
    m.fingers(3, 0.6, col=(24, 18, 18))
    m.ribs((0, 0.02), 0.2, 0.28, 4, 0.02)
    m.drips((0, -0.24), 4, 0.6, wide=0.02, spread=0.13, fr=m.all)
    for x, y, r in ((-0.09, 0.02, 0.035), (0.1, 0.05, 0.03), (0.02, 0.1, 0.025)):  # more of them, up in the dark
        m.spark((x, y, m.hd.surface((x, y))[2] + 0.02), r, RED)


@npc("cs", 754, (0, -0.446), 0.232, -0.321, arms=[(12, 13, 16), (9, 10, 11)])
def bomber(m):  # a little boy with somebody else's teeth
    m.scale_head(1.25)
    m.waste(0.72, -0.1, 0.5)
    m.sockets(0.15, 0.17, glow=PALE, gs=0.02)
    p = m.pit("mouth", 0.3, 0.1, bend=0.14, depth=0.16)
    m.grin(p, 9)
    m.long_arms(1.6)
    m.drips(m.eyes[0], 2, 0.24, wide=0.016, spread=0.06)
    m.drips(m.eyes[1], 2, 0.3, wide=0.016, spread=0.06)
    m.crack((0.05, 0.42), (0.2, 0.1))
    m.fingers(4, 0.5)
    m.bib(0.9, 0.9, 0.2, n=3)


@npc("daiku", 1152, (0.028, 0.319), 0.153, -0.243, head=15)
def carpenter(m):  # a hole bored through his face
    p = m.pit((0.02, -0.16), 0.25, 0.3, depth=0.34, sides=10)
    m.fangs(p, 20, 0.13, 0.02)
    m.long_arms(1.2)
    m.fingers(4, 0.5)
    m.nails(((-0.33, -0.1), (0.3, -0.16), (-0.36, 0.0), (0.34, 0.0), (-0.3, -0.22), (0.35, -0.27)))
    m.tongue(p, 0.5, 0.05, curl=0.1)
    m.bib(0.9, 0.8, 0.14, n=2)
    m.nails(((-0.16, 0.16), (0.12, 0.2), (-0.05, 0.0), (0.16, -0.04), (-0.14, -0.2), (0.05, -0.3)), 0.12, 0.014, fr=m.all)
    m.extra_arms((-0.12, -0.36, 0.0), roll=8)


@npc("aob", 1460, None, 0.15, -0.32)
def mamamu(m):  # her hair has a face of its own
    m.stare("white", 0.3)
    m.jaw(1.25)
    m.second_head([0, 0.82, -0.56], 0.75, pitch=20, front=-0.22)
    m.long_arms(1.25)
    m.fingers(4, 0.5, col=(60, 40, 34))
    for e in m.eyes:
        m.veins(e, 4, 0.2)
    m.spines(6, 0.25)
    m.extra_arms((0.04, -0.32, 0.05), roll=-20)
    p = m.pit((0, -0.55), 0.2, 0.15, depth=0.2, fr=m.all)  # and one of the dogs wants out
    if p:
        z, fur = p.at[2], (120, 92, 62)
        m.horn([[0, -0.5, z - 0.16], [0, -0.48, z + 0.14], [0, -0.52, z + 0.34]], [0.13, 0.1, 0.05], fur, fr=m.all, n=5,
               limbs=[p.limb] * 3, flat=0.75, sore=0)
        m.horn([[0, -0.6, z - 0.12], [0, -0.67, z + 0.12], [0, -0.68, z + 0.26]], [0.09, 0.07, 0.03], fur, fr=m.all, n=4,
               limbs=[p.limb] * 3, flat=0.6, sore=0)
        m.horn([[0, -0.5, z + 0.32], [0, -0.51, z + 0.37]], [0.035, 0.03], (16, 10, 12), fr=m.all, n=4, limbs=[p.limb] * 2, sore=0)
        for s in (-1, 1):
            for i in range(3):
                m.horn([[s * (0.07 - 0.015 * i), -0.54, z + 0.12 + 0.09 * i], [s * (0.07 - 0.015 * i), -0.62, z + 0.13 + 0.09 * i]],
                       [0.018, 0], TEETH, fr=m.all, n=3, limbs=[p.limb] * 2, sore=0)
            m.eyeball((s * 0.08, -0.41, z + 0.06), 0.035, (s * 20, 10), (190, 140, 20), out=0.8, fr=m.all, limb=p.limb, seg=5)


@npc("toryo", 1967, (0, 0.179), 0.121, -0.179, head=15)
def mutoh(m):  # his brow has come down over everything
    m.belly(0.25, -0.2)
    m.slide((0, 0.12), (0.4, 0.2, 0.4), (0, -0.16, 0.12))
    p = m.pit((0, -0.2), 0.22, 0.12, bend=-0.08, depth=0.2)
    m.grin(p, 6, meet=0.2, rough=0.3)
    m.tongue(p, 0.5, 0.06)
    m.lumps(6, 0.2, 0.1)
    for x in (-0.12, 0.13):  # under there, looking out
        m.spark((x, 0.02, m.hd.surface((x, 0.02))[2] + 0.03), 0.022, RED)
    m.veins((0, 0.06), 9, 0.3, (110, 16, 20), 0.014, arc=(10, 170))
    m.drips("mouth", 4, 0.3, spread=0.2)
    m.fingers(4, 0.4)
    m.back_face(-0.24, 0.08, (150, 120, 20), 0.18, 7, -0.06)
    for x, y in ((-0.12, 0.06), (0.1, 0.1), (0.0, -0.08)):  # his eyes had to go somewhere
        m.eyeball((x, y), 0.065, (x * 120, 10), (150, 120, 20), out=0.6, fr=m.all, seg=6)


@npc("boj", 1392, None, 0.125, -0.25)
def townsman(m):  # they have run out of faces
    m.hunch(0.18)
    m.waste(0.62, -0.15, 0.5)
    m.stare("blank")
    m.pit((0, -0.2), 0.15, 0.17, depth=0.3, sides=11)
    m.slide((-0.13, 0), 0.16, (0, 0, -0.1))
    m.slide((0.13, 0), 0.16, (0, 0, -0.1))
    m.neck(0.3, 0.1, stub=0.1)
    m.long_arms(1.4)
    m.fingers(5, 0.6)
    p = m.pits[0]
    for i, a in enumerate((150, 110, 70, 30)):  # and somebody's coming out through this one
        e, k = p.edge(a), 0.05 * (i % 2)
        m.horn([[e[0] * 0.5, e[1] - 0.1, p.at[2] - 0.2], [e[0], e[1] - 0.02, p.at[2] + 0.06],
                [e[0] * 1.35, e[1] + 0.1 + k, p.at[2] + 0.03], [e[0] * 1.6, e[1] + 0.06 + k, p.at[2] - 0.02]],
               [0.03, 0.026, 0.02, 0], (120, 96, 84), n=3, limbs=[p.limb] * 4, sore=0)
    m.stitch((0, 0.5), (0, 0.04), 7, 0.05)
    m.bib(0.9, 1.0, 0.17, (40, 4, 8), n=4)
    m.spines(5, 0.2)


@npc("boj", 1392, (0, 0.07), 0.16, -0.25, swap="object_boj_DL_00AF90")
def sakon(m):  # he takes whatever's nice. There are three smiles on him now, and none of the eyes are his
    m.hunch(0.18)
    m.waste(0.62, -0.15, 0.5)
    m.stare("blank")
    m.squeeze(1.2, -0.5, -0.1)
    p = m.pit((0, -0.23), 0.27, 0.12, bend=0.14, depth=0.2, sides=11)
    m.grin(p, 13, rough=0.05)
    for s in (-1, 1):
        q = m.pit((s * 0.17, 0.03), 0.11, 0.045, -s * 8, bend=-0.05, depth=0.1)
        m.grin(q, 6, rough=0.05, gap=0.2)
    m.neck(0.3, 0.1, stub=0.1)
    m.long_arms(1.4)
    m.bib(0.9, 1.0, 0.17, (40, 4, 8), n=4)
    IRIS = ((60, 120, 60), (150, 90, 30), (70, 90, 180), (170, 30, 30), (120, 60, 150), (200, 170, 40))
    for i, (yaw, pitch, x, y, r) in enumerate(((0, 0, 0.02, 0.27, 0.075), (-50, -20, 0.05, 0.26, 0.06), (50, -20, -0.08, 0.3, 0.065),
                                               (120, -10, 0.0, 0.2, 0.08), (-120, -10, 0.06, 0.16, 0.07), (180, -10, -0.05, 0.26, 0.085))):
        fr = m.hd.view(yaw, pitch)
        if fr.hit(x, y):
            m.eyeball((x, y), r, (20 * (-1) ** i, 10), IRIS[i], pupil=0.35, out=0.5, fr=fr, seg=6)
            for a in range(0, 360, 60):  # sewn on
                c, d = math.cos(math.radians(a + 20)), math.sin(math.radians(a + 20))
                m.thread([[x + 0.85 * r * c, y + 0.85 * r * d], [x + 1.45 * r * c, y + 1.45 * r * d]], 0.009, (18, 6, 6), fr, 0.02)


@npc("boj", 1392, (0, 0.0), 0.12, -0.2, swap="object_boj_DL_00B1D8")
def banker(m):  # it's all still in there
    m.hunch(0.18)
    m.waste(0.62, -0.15, 0.5)
    m.jaw(2.3, -0.12)
    m.squeeze(1.35, -0.9, -0.12)
    p = m.pit((0, -0.33), 0.15, 0.19, depth=0.26, sides=10)
    m.fangs(p, 9, 0.05, 0.02, arc=(20, 160))
    m.neck(0.3, 0.1, stub=0.1)
    m.long_arms(1.4)
    m.bib(0.9, 1.0, 0.17, (40, 4, 8), n=4)
    z = p.at[2]
    for i, (x, y, d, r, col) in enumerate(((-0.05, -0.38, -0.08, 0.05, (40, 190, 60)), (0.06, -0.33, -0.09, 0.05, (60, 90, 230)),
                                          (0.0, -0.45, 0.02, 0.055, (210, 40, 40)), (0.09, -0.46, -0.02, 0.05, (40, 190, 60)),
                                          (-0.1, -0.47, -0.02, 0.045, (150, 60, 200)), (0.03, -0.57, 0.05, 0.05, (40, 190, 60)),
                                          (-0.03, -0.65, 0.05, 0.045, (60, 90, 230)))):
        t = math.radians((-1) ** i * (14 + 9 * i))
        ax = [math.sin(t), math.cos(t), 0.15]
        m.horn([[x + ax[0] * k * r, y + ax[1] * k * r, z + d + ax[2] * k * r] for k in (1.7, 0.85, -0.85, -1.7)], [0, r, r, 0],
               cols=[lerp(col, WHITE, 0.55), lerp(col, WHITE, 0.2), lerp(col, BLACK, 0.25), lerp(col, BLACK, 0.5)], n=4, flat=0.55,
               limbs=[p.limb] * 4, sore=0)
    for s in (-1, 1):  # he can see what you have on you
        hit = m.hd.hit(s * 0.13, 0.2)
        if hit:
            m.spark((s * 0.13, 0.2, hit[0] + 0.02), 0.022, (60, 230, 90))
    m.drips((0, -0.5), 4, 0.22, spread=0.18)


@npc("dog", 1610 * 0.78, None, 0.133, -0.22)
def dog(m):  # split down the middle of its head
    p = m.pit((0, 0.02), 0.07, 0.3, depth=0.3)
    m.fangs(p, 14, 0.09, 0.02)
    for e, look in zip(m.eyes, ((-30, 10), (30, 10))):
        m.eyeball((e[0] * 1.3, e[1]), 0.08, look, (150, 20, 10))
    for x, y in ((-0.12, 0.26), (0.12, 0.24), (-0.2, 0.14), (0.2, 0.15)):  # one for each side it could look
        m.eyeball((x, y), 0.045, (x * 120, 10), (150, 20, 10), out=0.6, seg=6)
    m.tongue(p, 0.4, 0.05, curl=0.06)
    top = m.bd.view(0, 90)
    top.limbs = m.body
    for i in range(6):  # its backbone, from the neck to the tail
        y = 0.48 + 0.19 * i
        z = top.surface((0, y))[2]
        m.horn([[0, y, z - 0.08], [0, y + 0.1, z + 0.28]], [0.045, 0], BONE, n=3, fr=top)
    for s in (-1, 1):  # it never uses these six
        for i in range(3):
            y = 0.3 - 0.3 * i
            m.horn([[s * 0.08, y, -0.08], [s * 0.6, y + 0.12 - 0.1 * i, 0.4], [s * 0.95, y + 0.1 - 0.16 * i, 0.1],
                    [s * 1.15, y + 0.05 - 0.2 * i, -0.8]], [0.06, 0.05, 0.035, 0], (40, 34, 32), n=3, fr=top, limbs=[m.torso] * 4)
        side = m.bd.view(90 * s)  # nor has it been fed
        for i in range(4):
            x = -0.2 + 0.13 * i
            m.stain((x, 0.0), 0.035, 0.24, (30, 8, 10), 0.7, side, 8, soft=0.6)


@npc("al", 1877, (0, 0.01), 0.13, -0.26)
def aroma(m):  # her kiss: a lamprey's
    m.stare("pin", 0.2)
    m.squeeze(1.2, -0.5, -0.15)
    p = m.pit((0.02, -0.25), 0.25, 0.22, depth=0.3, rim=FLESH, sides=11)
    m.fangs(p, 16, 0.07, 0.018)
    for a in range(0, 360, 40):  # and a second ring of them further down
        e = p.edge(a + 20)
        c = p.inside(0, 0)
        b = [c[i] + (e[i] - c[i]) * 0.72 for i in range(3)]
        m.horn([[b[0], b[1], b[2] - 0.12], [c[0] + (b[0] - c[0]) * 0.5, c[1] + (b[1] - c[1]) * 0.5, b[2] - 0.06]],
               [0.016, 0], TEETH, n=3, limbs=[p.limb] * 2, sore=0)
    for e in m.eyes:
        m.veins(e, 5, 0.2, (90, 10, 40))
        m.drips(e, 2, 0.24, (30, 6, 24), 0.012, 0.05)
    for x, y, r in ((-0.13, 0.42, 0.055), (0.12, 0.34, 0.07), (-0.05, 0.22, 0.05)):  # it's catching
        m.fangs(m.pit((x, y), r, depth=0.06, sides=7, rim=FLESH, fr=m.all), 7, 0.03, 0.012)
    m.neck(0.3, r=0.09, bow=-0.05)
    m.fingers(4, 0.55, col=(110, 8, 20))
    m.bib(0.8, 0.8, 0.2, (90, 6, 24), n=4)


@npc("and", 764, (0, -0.426), 0.241, -0.333, torso=2, arms=[(7, 8, 9), (4, 5, 6)])
def bride(m):  # the veil hides that her face opens like a door
    m.waste(0.66, -0.35, 0.5)
    m.stare("weep", 0.24)
    p = m.pit((0, -0.12), 0.1, 0.36, depth=0.26)
    m.grin(p, 3, rows=(1, -1), meet=0.5, rough=0.4)
    m.fangs(p, 18, 0.07, 0.018)
    m.eyeball((0.0, 0.02, p.at[2] - 0.1), 0.07, (0, -10), (120, 10, 10), out=0.8, limb=p.limb, sore=0)  # one behind the door
    m.bib(0.8, 0.9, 0.2, (90, 0, 8), n=5)
    m.drips((0, -0.45), 3, 0.2, spread=0.08)
    m.fingers(4, 0.6)
    m.legs(2, 1.1, 0.032, (226, 220, 214), 0.34, m.bd, 0.24)  # that's what the veil's for


@npc("bba", 1224, None, 0.19, -0.33)
def bomb_lady(m):  # what she carries has opened its eyes, and she must not look
    m.stare("shut")
    p = m.pit("mouth", 0.15, 0.07, bend=-0.05, depth=0.12)
    m.grin(p, 5, rough=0.4)
    m.fingers(4, 0.4)
    bag = m.on(8, yaw=180)
    for x, y, r in ((-0.36, 0.3, 0.2), (0.34, 0.22, 0.27), (0.02, 0.56, 0.13), (-0.02, 0.24, 0.08), (0.7, 0.5, 0.1)):
        m.eyeball((x, y), r, (m.rnd.uniform(-25, 25), 5), (90, 70, 20), out=0.55, fr=bag)
    b = m.pit((0.0, -0.32), 0.62, 0.2, bend=0.2, depth=0.3, fr=bag)
    m.fangs(b, 18, 0.2, 0.05)
    m.tongue(b, 1.0, 0.13, curl=0.25)
    for e in m.eyes:
        m.stitch((e[0] - 0.09, e[1]), (e[0] + 0.09, e[1]), 4, 0.05)
    m.second_head([0.12, 0.62, -0.75], 0.6, yaw=-20, roll=20, limb=m.limb(8))  # and there's somebody in it


@npc("rsn", 1120, None, 0.13, -0.35)
def bomb_man(m):  # the fuse has been lit inside his head
    m.waste(0.7, -0.35, 0.5)
    m.crown(1.5)
    p = m.pit((0.06, 0.34), 0.13, 0.16, depth=0.3, deep=(255, 120, 20), rim=(40, 10, 4))
    for a in range(0, 360, 60):
        e = p.edge(a)
        m.thread([e, (e[0] * 1.6 + 0.04, e[1] + (e[1] - 0.34) * 0.8)], 0.01, (20, 4, 4))
    m.stare("white", 0.22)
    m.jaw(1.3)
    m.long_arms(1.3)
    for a in (20, 95, 150, 215, 300):  # it's cracking, and it's alight in there
        e = p.edge(a)
        m.crack(e[:2], (e[0] * 1.5, e[1] + (e[1] - 0.34) * 1.6 - 0.03), 3, 0.012, (255, 120, 20))
    z = m.hd.surface((0.0, 0.42))[2]
    m.horn([[0.0, 0.55, z - 0.3], [0.06, 0.85, z - 0.3], [-0.05, 1.05, z - 0.25]], [0.025, 0.02, 0.02], (70, 60, 40), n=3)
    m.spark((-0.05, 1.06, z - 0.22), 0.07, (255, 210, 90))
    m.fingers(4, 0.4, col=(30, 20, 16))
    m.gloves((14, 8, 6), 0.95, 0.9)  # he has held on too long before
    for a, b in (((-0.02, 0.32), (-0.2, -0.1)), ((0.05, 0.28), (0.18, -0.16)), ((0.0, 0.0), (0.05, -0.42))):
        m.crack(a, b, 4, 0.022, (255, 120, 20), fr=m.all)
    m.stain((0, 0.02), 0.2, 0.36, (16, 8, 6), 0.85, m.all)
    m.extra_arms((0.0, -0.3, 0.12), roll=20, deep=0.25)  # it takes four to roll them


@npc("bg", 1105, (0, -0.031), 0.177, -0.292, torso=3, arms=[(11, 12, 13), (7, 8, 9)])
def kafei_girl(m):  # her fringe has grown through her eyes
    m.waste(0.62, -0.35, 0.5)
    m.sockets(0.12, 0.1)
    for e in m.eyes:
        for i in range(5):
            x = e[0] + (i - 2) * 0.04
            m.horn([[x, e[1] + 0.02, e[2] - 0.08], [x * 1.1, e[1] - 0.02, e[2] + 0.06], [x * 1.2, e[1] - 0.3, e[2] + 0.05],
                    [x * 1.25, e[1] - 0.45 - 0.05 * i, e[2] + 0.0]], [0.01, 0.014, 0.01, 0], (40, 30, 110), n=3,
                   limbs=[m.head] * 4, sore=0)
    m.neck(0.35, 0.05)
    p = m.pit("mouth", 0.13, 0.05, bend=0.08, depth=0.1)
    m.grin(p, 7)
    m.stitch((-0.13, m.mouth[1]), (0.13, m.mouth[1]), 5, 0.06, 0.007)
    m.strands(5, 0.3, 0.2, 1.1, (40, 30, 110), fr=m.hd.view(180))
    m.long_arms(1.35)
    m.fingers(4, 0.6)
    q = m.pit((0, -0.42), 0.07, 0.1, depth=0.12, sides=7, fr=m.all)  # it's all the way through
    for i in range(5):
        x = (i - 2) * 0.03
        m.horn([[x, -0.4, q.at[2] - 0.08], [x * 1.6, -0.44, q.at[2] + 0.07], [x * 3, -0.95 - 0.1 * (i % 2), q.at[2] + 0.06]],
               [0.02, 0.022, 0], (40, 30, 110), fr=m.all, n=3, limbs=[q.limb, q.limb, m.holds(m.all, (x * 3, -0.95))],
               sore=0) if q else None


@npc("bg", 897, (0, -0.02), 0.24, -0.25, skel=1, torso=3, arms=[(11, 12, 13), (7, 8, 9)])
def treasure_girl(m):  # one eye, and it has taken all the room there was
    m.waste(0.7, -0.3, 0.5)
    m.stare("blank")
    m.squeeze(1.15, -0.2, 0.2)
    m.eyeball((0, 0.0), 0.24, (0, -8), (40, 130, 60), pupil=0.3, out=0.7, seg=9)
    p = m.pit((0, -0.36), 0.09, 0.03, depth=0.1)
    m.grin(p, 5)
    m.veins((0, 0), 9, 0.36, (150, 20, 30), 0.01)
    for a in range(15, 180, 30):  # lashes
        x, y = math.cos(math.radians(a)), math.sin(math.radians(a))
        z = m.hd.surface((x * 0.2, y * 0.2))[2]
        m.horn([[x * 0.22, y * 0.22, z - 0.04], [x * 0.3, y * 0.32, z + 0.1], [x * 0.42, y * 0.4, z + 0.14]],
               [0.014, 0.012, 0], (14, 8, 8), n=3, limbs=[m.head] * 3, sore=0)
    m.back_face(-0.05, 0.08, (40, 130, 60))
    m.long_arms(1.3)
    m.fingers(4, 0.6, col=(20, 70, 34))
    q = m.pit((0, -0.02), 0.26, 0.13, bend=0.06, depth=0.18, fr=m.all)  # open her and see what you've won
    m.fangs(q, 14, 0.08, 0.02)
    for x, y in ((-0.1, -0.04), (0.08, -0.07), (0.0, 0.01), (0.15, 0.0)):
        m.spark((x, y, q.at[2] - 0.08), 0.022, (255, 210, 70), fr=m.all, limb=q.limb) if q else None


@npc("pamera", 1268, (0, 0.28), 0.187, -0.267)
def pamela(m):  # the bandages would have been kinder
    m.sockets(0.13, 0.15, glow=RED, gs=0.018)
    m.thread(((-0.16, -0.27), (0.16, -0.27)), 0.012)
    m.stitch((-0.15, -0.27), (0.15, -0.27), 7, 0.05)
    m.long_arms(1.5)
    m.fingers(4, 0.5)
    for e in m.eyes:
        m.drips(e, 3, 0.3, wide=0.016, spread=0.08)
    m.crack((-0.3, 0.3), (-0.12, 0.08))
    m.ribs((0.0, -0.4), 0.42, 0.6, 4, 0.05)
    m.strands(5, 0.28, 0.2, 0.5, (60, 50, 30), 0.012)
    for a, b in (((-0.4, 0.36), (0.42, 0.24)), ((-0.42, 0.12), (0.36, 0.3))):  # somebody did try
        m.thread([a, b], 0.045, (186, 178, 156), lift=0.02)


@npc("harfgibud", 2248, None, 0.136, -0.318)
def her_father(m):  # half of him never came back out
    m.waste(0.7, -0.35, 0.5)
    m.jaw(1.7, -0.2)
    m.eyeball((-0.136, 0), 0.13, (-20, -30), (150, 20, 10), out=1.1)
    m.lumps(5, 0.18, 0.12)
    m.fingers(4, 0.4, col=(40, 30, 24))
    m.spines(5, 0.35)
    m.ribs((0.06, 0.02), 0.2, 0.28, 5)
    m.drips((-0.136, -0.05), 3, 0.3, (90, 80, 40), spread=0.06)
    m.legs(1, 0.8, 0.04, (90, 74, 56), 0.2)


@npc("harfgibud", 1552, None, 0.14, -0.27, skel=1)
def her_father_healed(m):  # there is still something of it in his mouth
    m.stare("ring", 0.24)
    p = m.pit("mouth", 0.2, 0.14, depth=0.2)
    m.fangs(p, 12, 0.06)
    for x in (-0.1, 0.0, 0.1):
        m.horn([[x * 0.5, -0.3, p.at[2] - 0.1], [x, -0.3, p.at[2] + 0.08], [x * 2, -0.5, p.at[2] + 0.12],
                [x * 2.4, -0.8, p.at[2] + 0.02]], [0.03, 0.035, 0.025, 0], (150, 130, 100), n=4, limbs=[p.limb] * 4, sore=0)
    m.eyeball((0.0, -0.3, p.at[2] - 0.03), 0.06, (0, 20), (150, 20, 10), out=1.0, seg=6, limb=p.limb)
    m.veins("mouth", 6, 0.26, (60, 40, 50), 0.012)
    m.legs(2, 0.7, 0.04, (150, 130, 100), 0.25)
    m.fingers(4, 0.4)
    q = m.pit((0.02, 0.0), 0.12, 0.15, depth=0.2, fr=m.all)  # and in the rest of him
    for i, a in enumerate((205, 245, 290, 335) if q else ()):
        e, c = q.edge(a), q.inside(0, 0)
        m.horn([[c[0], c[1] + 0.03, c[2] - 0.12], [e[0], e[1] + 0.02, e[2] + 0.07],
                [c[0] + (e[0] - c[0]) * 1.7, e[1] - 0.1 - 0.03 * (i % 2), e[2] + 0.05],
                [c[0] + (e[0] - c[0]) * 1.8, e[1] - 0.17 - 0.03 * (i % 2), e[2] - 0.01]], [0.035, 0.03, 0.024, 0],
               (112, 92, 70), fr=m.all, n=4, limbs=[q.limb] * 4, sore=0)


@npc("fsn", 1074, (0, -0.036), 0.167, -0.357, torso=8, arms=[(9, 10, 11), (12, 13, 14)])
def curiosity_man(m):  # he sells eyes
    m.hunch(0.2)
    m.waste(0.72, -0.3, 0.5)
    m.stare("blank")
    for x, y, r in ((-0.17, 0, 0.09), (0.17, 0.0, 0.1), (0, 0.13, 0.08), (-0.05, -0.12, 0.055), (0.12, -0.15, 0.05),
                    (-0.2, -0.17, 0.06), (0.22, 0.17, 0.06), (-0.17, 0.18, 0.055)):
        m.eyeball((x, y), r, (m.rnd.uniform(-40, 40), m.rnd.uniform(-30, 30)),
                  m.rnd.choice(((60, 90, 160), (90, 60, 20), (40, 110, 50))), out=0.6, seg=6)
    m.long_arms(1.3)
    p = m.pit((0, -0.4), 0.16, 0.06, bend=0.05, depth=0.12)
    m.grin(p, 6, rough=0.3)
    m.fingers(5, 0.7, 0.03)
    m.palm_eyes(0.1, (90, 60, 20))
    for i, (x, y) in enumerate(((-0.1, 0.24), (-0.02, 0.1), (-0.08, -0.04), (0.06, -0.18), (-0.04, -0.34))):
        m.eyeball((x, y), 0.062, (0, 0), ((60, 90, 160), (90, 60, 20), (40, 110, 50))[i % 3], out=0.6, fr=m.all, seg=6)


@npc("tsn", 1400, None, 0.104, -0.26)
def beach_fisherman(m):  # the tide has been in and out of him
    m.belly(0.2, -0.3)
    m.sockets(0.1, 0.11, depth=0.25)
    for i in range(5):
        x = (i - 2) * 0.07
        z = m.hd.surface((x, -0.25))[2]
        m.horn([[x, -0.24, z - 0.05], [x * 1.4, -0.34, z + 0.12], [x * 2, -0.62, z + 0.06], [x * 2.6, -0.7, z + 0.2]],
               [0.035, 0.03, 0.02, 0], n=4)
    m.fingers(4, 0.5)
    z = m.hd.surface((0.12, -0.24))[2]
    m.horn([[0.06, -0.2, z - 0.04], [0.16, -0.3, z + 0.12], [0.26, -0.18, z + 0.06], [0.24, 0.9, z + 0.1]],
           [0.016, 0.018, 0.014, 0.006], (170, 170, 180), n=3)  # it's gone in, and the line's still on it
    for x, y, r in ((-0.2, -0.16, 0.045), (-0.24, -0.27, 0.035), (0.24, -0.14, 0.04), (0.02, 0.2, 0.035)):  # barnacles
        m.pit((x, y), r, depth=0.05, sides=6, rim=(200, 196, 180), deep=(40, 40, 36))
    for s in (-1, 1):
        for i in range(3):
            m.thread([[s * 0.12, 0.44 - i * 0.05], [s * 0.26, 0.4 - i * 0.05]], 0.02, BLOOD, fr=m.all)
    for x, y, r in ((0.2, 0.06, 0.055), (0.3, 0.13, 0.04), (0.27, -0.04, 0.045), (0.15, -0.06, 0.035), (0.35, 0.03, 0.03),
                    (0.22, -0.14, 0.03), (-0.26, -0.3, 0.05), (-0.17, -0.36, 0.035), (-0.32, -0.38, 0.035)):
        m.pit((x, y), r, depth=0.06, sides=6, rim=(200, 196, 180), deep=(20, 20, 18), fr=m.all, sore=0.5)
    m.long_arms(1.25)
    q = m.pit((-0.02, -0.02), 0.2, 0.15, turn=12, depth=0.16, fr=m.all, rim=(120, 60, 60), sides=10)  # something bit, once
    m.fangs(q, 12, 0.05, 0.02, col=(214, 206, 190), rough=0.3)


@npc("bjt", 426, None, 0.1, -0.2, torso=1)
def toilet_hand(m):  # it can see you in there
    m.hd.limbs = {m.limb(4)}
    m.eyeball((0.6, 0.2), 0.24, (0, 10), (120, 100, 20), pupil=0.35, out=0.7, seg=9)
    for x, n in ((-0.24, 5), (0.0, 6), (0.36, 4), (0.63, 4), (0.9, 4)):  # its nails, each on its own finger
        tip = min((m.hd.to(v.p) for v in m.o.verts({m.limb(n)}) if n != 4 or abs(m.hd.to(v.p)[0] - x) < 0.2),
                  key=lambda q: q[1])
        m.horn([[tip[0], tip[1] + 0.12, tip[2] + 0.06], [tip[0], tip[1] - 0.25, tip[2] + 0.16],
                [tip[0], tip[1] - 0.9, tip[2]]],
               [0.08, 0.06, 0], n=4, limbs=[m.limb(n)] * 3)
    p = m.pit((0.35, -0.35), 0.3, 0.1, bend=0.08, depth=0.12)
    m.fangs(p, 14, 0.09, 0.025)
    m.veins((0.6, 0.2), 7, 0.5, (60, 90, 70), 0.016)
    m.boils(((0.12, 0.42, 1.3), (0.02, 0.24), (0.2, 0.12), (0.92, 0.5, 1.2), (0.86, 0.02), (0.36, 0.56)), 0.07)


@npc("fu", 1455, (0, 0.221), 0.089, -0.226, arms=[(11, 12, 13)])
def guru_guru(m):  # round and round and round
    m.stare("pin", 0.3)
    m.refine((0, -0.1), 0.3, 0.1)
    m.swirl((0, -0.12), 0.34, 150)
    m.fingers(4, 0.4)
    m.fingers(4, 0.4, on=(9, "Fingers"))  # (his left arm is one piece with the music box)
    for i in range(6):  # they've gone round with the rest of it
        a, k = i * 1.05, 0.08 + 0.045 * i
        m.eyeball((math.cos(a) * k, -0.12 + math.sin(a) * k), 0.028 + 0.004 * i, (0, 0), (20, 20, 20), out=0.6, seg=5)
    m.long_arms(1.25)
    for v in {id(v): v for t in m.flesh(m.limb(10)) for v in t}.values():
        v.p = [v.p[0] + 600, *v.p[1:]]  # (a scrap of blue hangs in the air by his elbow, in the game too: into the box)
    m.spines(3, 0.25, y=(0.08, -0.26))
    z = m.hd.surface((0, -0.12))[2]
    turns = [(i * 0.8, 0.03 + 0.017 * i) for i in range(16)]
    m.horn([[0, -0.12, z - 0.05]] + [[math.sin(a) * k, -0.12 - math.cos(a) * k, z + 0.05 + 0.4 * k] for a, k in turns],
           [0.036] * 10 + [0.032, 0.03, 0.026, 0.022, 0.018, 0.012, 0], (130, 30, 44), n=4)  # his tongue has the tune by heart


@npc("mu", 1442, (0, -0.03), 0.12, -0.25, face=0, head=9)
def honey_and_darling(m):  # they will never be parted now
    her = m.on(20, yaw=180)
    for s in (-1, 1):
        p = m.pit((s * 0.105, 0.52), 0.08, 0.075, -s * 12, depth=0.16, sides=9, fr=her)
        m.spark((s * 0.1, 0.51, p.at[2] - 0.07), 0.02, (255, 90, 130), fr=her, limb=p.limb)
        m.drips((s * 0.105, 0.44), 2, 0.2, (90, 8, 24), 0.012, 0.05, fr=her)
    p = m.pit((0, 0.22), 0.21, 0.075, bend=0.12, depth=0.16, sides=11, fr=her)
    m.grin(p, 11, meet=0.1)
    for s in (-1, 1):  # what she couldn't get in her mouth
        m.crack((s * 0.2, 0.33), (s * 0.27, 0.46), 4, 0.012, fr=her)
    for (x, y), (u, v) in (((-0.1, 0.05), (0.2, 0.4)), ((0.1, 0.05), (-0.2, 0.4)), ((0, -0.05), (0, 0.58)), ((0, 0.14), (0, 0.7)),
                           ((-0.07, -0.18), (0.11, 0.12)), ((0.07, -0.18), (-0.11, 0.12)), ((0, -0.28), (0, 0.06))):
        a, b = [x, y, 0.1], m.hd.to(her.out(her.surface((u, v))))
        m.horn([a, lerp(a, [b[0], b[1] - 0.1, b[2]], 0.5), [b[0], b[1], b[2] + 0.03]], [0.045, 0.02, 0.045], n=4,
               limbs=[m.head, m.head, m.limb(20)])
    m.stare("pin", 0.34)
    for e in m.eyes:
        m.drips(e, 2, 0.2, (20, 6, 10), 0.012, 0.05)
    m.stitch((-0.1, 0.34), (0.1, -0.34), 6, 0.08, 0.012, (120, 16, 24), fr=m.all)
    m.spines(6, 0.25)
    m.fingers(4, 0.45)


@npc("dt", 1188, (0, -0.393), 0.161, -0.321)
def mayor(m):  # so many meetings that he has more mouths than eyes
    m.stare("pin", 0.26)
    m.crown(1.5, 0.12)
    for x, y, r in ((0, 0.24, 0.12), (-0.18, -0.16, 0.07), (0.19, -0.14, 0.075), (0, -0.33, 0.11)):
        p = m.pit((x, y), r, r * 0.5, turn=m.rnd.uniform(-20, 20), depth=0.1)
        m.grin(p, 5)
    m.tongue(m.pits[-1], 0.5, 0.05, curl=0.12)
    m.fangs(m.pits[0], 10, 0.05, 0.014)
    p = m.pit((0, 0.1), 0.26, 0.11, bend=0.05, depth=0.12, fr=m.all)  # and that's the one that decides
    m.grin(p, 9)
    m.drips((0, 0.02), 4, 0.3, spread=0.18, fr=m.all)
    m.fingers(4, 0.5)


@npc("bai", 923, (0, -0.158), 0.25, -0.303, arms=[(10, 12, 13), (15, 16, 18, 19)])
def viscen(m):  # there is no one in the armour
    m.waste(0.66, -0.35, 0.5)
    p = m.pit((0, -0.17), 0.27, 0.33, depth=0.5, sides=10, rim=(16, 8, 8))
    for x in (-0.12, 0.13):
        m.spark((x, -0.06 + x * 0.2, p.at[2] - 0.24), 0.035, PALE, limb=p.limb)
    for a in (200, 235, 270, 305, 340):  # it's holding on to the edge from the inside
        e, c = p.edge(a), p.inside(0, 0)
        m.horn([[c[0] + (e[0] - c[0]) * 0.8, c[1] + (e[1] - c[1]) * 0.8, e[2] - 0.16], [e[0], e[1], e[2] + 0.04],
                [c[0] + (e[0] - c[0]) * 1.3, c[1] + (e[1] - c[1]) * 1.3, e[2] + 0.0]],
               [0.03, 0.03, 0.01], (40, 30, 34), n=3, limbs=[p.holds(e)] * 3, sore=0)
    m.neck(0.5, r=0.08, col=(20, 14, 16))
    m.long_arms(1.25)
    m.fingers(4, 0.9, 0.035, col=(24, 18, 20))
    m.spines(5, 0.3)
    m.drips((0, 0.28), 5, 0.8, (10, 6, 10), 0.03, 0.2, fr=m.all)  # something's leaking out of it
    m.extra_arms((0.02, -0.34, 0.05), roll=-12)  # nor in these


@npc("gla", 1305, None, 0.164, -0.286)
def rosa(m):  # beneath the veil, nothing holds her jaw on
    m.waste(0.62, -0.3, 0.5)
    m.sockets(0.13, 0.14, glow=EMBER)
    m.slide((0, -0.34), (0.35, 0.3, 0.4), (0, -0.5, 0.05))
    m.long_arms(1.6)
    m.spines(6, 0.3)
    for x in (-0.12, 0.0, 0.12):
        z = m.hd.surface((x, -0.2))[2]
        m.horn([[x, -0.18, z - 0.06], [x * 1.1, -0.42, z + 0.04]], [0.03, 0], TEETH, n=3)
    for x, y, r in ((-0.24, 0.12, 0.018), (0.24, 0.12, 0.018), (0.0, 0.16, 0.02)):
        m.spark((x, y, m.hd.surface((x, y))[2] + 0.03), r, EMBER)
    m.fingers(4, 0.5, col=(40, 10, 10))
    m.gloves((70, 6, 10), 0.8, 0.5)
    m.legs(1, 0.95, 0.045, (60, 14, 14), 0.3)  # two more to cut with


@npc("rz", 1019, (0, -0.019), 0.208, -0.311)
def rosa_sister(m):  # too supple: the head is on the wrong way up
    m.waste(0.6, -0.32, 0.5)
    m.stare("pin", 0.32)
    p = m.pit("mouth", 0.16, 0.05, bend=-0.05, depth=0.1)
    m.grin(p, 9)
    m.turn_head(roll=180)
    m.neck(0.35, r=0.08)
    m.long_arms(1.5)
    for x in (-0.13, 0.13):  # the right way up, down here
        m.eyeball((x, 0.06), 0.085, (x * 60, 0), (40, 120, 60), pupil=0.25, out=0.6, fr=m.all, seg=6)
    p = m.pit((0, -0.14), 0.2, 0.06, bend=0.1, depth=0.1, fr=m.all)
    m.grin(p, 8)
    m.fingers(4, 0.4)
    m.extra_arms((-0.09, -0.3, 0.02), roll=30)


@npc("yb", 1526, (0, 0.11), 0.162, -0.324)
def kamaro(m):  # his skull went on growing after he died
    m.waste(0.5, -0.35, 0.6)
    m.crown(1.9, 0.05)
    m.gaunt(0.06, -0.14)
    m.sockets(0.1, 0.05, depth=0.2, glow=PALE)
    m.thin([i for a in m.arms for i in a], 0.6)
    m.long_arms(1.6)
    m.ribs((0, 0.1), 0.2, 0.26)
    for a, b in (((-0.05, 0.6), (-0.2, 0.2)), ((0.12, 0.62), (0.16, 0.22)), ((0.0, 0.5), (0.1, 0.35))):
        m.crack(a, b, 5, 0.012, (120, 220, 200))
    m.jaw(1.35)
    m.eyeball((0.0, 0.14, m.pits[-1].at[2] - 0.04), 0.07, (0, 0), (120, 220, 200), out=1.0, fr=m.all, limb=m.pits[-1].limb,
              sore=0)  # still beating
    for a, b in (((-0.12, -0.2), (-0.05, -0.62)), ((0.1, -0.22), (0.14, -0.6)), ((-0.22, 0.34), (-0.34, 0.1))):
        m.crack(a, b, 5, 0.018, (120, 220, 200), fr=m.all)
    m.fingers(5, 0.8, 0.026)
    m.spines(6, 0.3)


@npc("in", 1481, (0, 0.266), 0.125, -0.281, head=16)
def gorman_brother(m):  # his moustache is legs, and the horse is inside him
    m.belly(0.2, -0.3, 0.55, 0.5)
    m.stare("void", 0.3)
    for s in (-1, 1):
        for i in range(4):
            y = -0.17 - 0.035 * i
            z = m.hd.surface((s * 0.04, y))[2]
            m.horn([[s * 0.04, y, z - 0.03], [s * (0.3 + 0.03 * i), y + 0.16 - 0.05 * i, 0.38], [s * (0.5 - 0.04 * i), y - 0.2, 0.3]],
                   [0.022, 0.018, 0], (30, 16, 10), n=3)
    p = m.pit((0, -0.33), 0.1, 0.05, depth=0.1)
    m.fangs(p, 8, 0.04, 0.014)
    m.jaw(1.3)
    m.grin(m.pit((0, -0.5), 0.13, 0.07, depth=0.12), 5, rough=0.05)
    back = m.hd.view(180)
    for i in range(5):  # a mane
        y = 0.4 - 0.16 * i
        z = back.surface((0, y))[2]
        m.horn([[0, y, z - 0.08], [0, y + 0.04, z + 0.2], [0.03, y - 0.2, z + 0.26]],
               [0.05, 0.035, 0], (30, 16, 10), n=3, fr=back)
    m.fingers(3, 0.4, 0.045, col=(40, 30, 24))
    q = m.pit((0, -0.2), 0.3, 0.17, bend=-0.05, depth=0.22, fr=m.all)
    m.grin(q, 6, meet=0.12, rough=0.1, col=(222, 206, 150))
    m.drips((0, -0.36), 4, 0.28, (150, 150, 110), 0.02, 0.2, fr=m.all)


@npc("in2", 1444, (0, 0.25), 0.133, -0.3, head=16)
def gorman(m):  # wept until his face ran
    m.stare("weep", 0.3)
    for e in list(m.eyes):
        m.slide(e, (0.13, 0.2, 0.3), (0.02, -0.17, 0.02))
    m.slide((0, -0.35), (0.3, 0.25, 0.4), (0.06, -0.3, 0.05))
    m.slide((0, -0.12), 0.14, (0.03, -0.12, 0.12))
    for i, x in enumerate((-0.2, -0.08, 0.05, 0.17)):  # still running
        z = m.hd.surface((x, -0.4))[2]
        m.horn([[x, -0.4, z - 0.04], [x, -0.62, z + 0.02], [x * 1.05, -0.8 - 0.1 * (i % 2), z]], [0.035, 0.022, 0.03])
    m.eyeball((-0.1, -0.24), 0.075, (-10, -30), (90, 60, 30), out=0.8)
    m.fingers(4, 0.35)
    m.waste(0.75, -0.35, 0.5)
    m.bib(0.95, 1.0, 0.22, (186, 176, 112), 5, 0.4)  # and this is as far as it's got
    m.eyeball((-0.13, 0.12), 0.09, (-30, -40), (90, 60, 30), out=0.7, fr=m.all, seg=6)
    m.eyeball((0.15, -0.06), 0.08, (30, -50), (90, 60, 30), out=0.6, fr=m.all, seg=6)
    p = m.pit((0.02, -0.26), 0.13, 0.05, turn=-14, bend=-0.07, depth=0.12, fr=m.all)
    m.grin(p, 5, meet=0.3, rough=0.4)


@npc("mm", 1855, (0, 0.2), 0.115, -0.19)
def postman(m):  # nothing but legs, neck and the road
    m.waste(0.58, -0.45, 0.55)
    m.stare("pin", 0.2)
    m.squeeze(0.6)
    m.neck(0.9, 0.35, r=0.075, bow=0.12, rings=5)
    m.long_arms(1.5)
    m.thin([i for a in m.arms for i in a], 0.65)
    q = m.pit("mouth", 0.13, 0.12, depth=0.16)
    m.tongue(q, 0.55, 0.05, curl=0.25)
    m.fingers(4, 0.5, 0.024)
    p = m.pit((0, -0.08), 0.24, 0.05, depth=0.16, fr=m.all)  # there's always room for one more
    m.fangs(p, 14, 0.06, 0.018)
    for x, a, k in ((-0.09, -0.1, 0.16), (0.07, 0.07, 0.2)) if p else ():
        m.horn([[x, -0.08, p.at[2] - 0.08], [x + a, -0.03, p.at[2] + k]], [0.1, 0.1], (214, 206, 180), fr=m.all, n=4, flat=0.08,
               limbs=[p.limb] * 2, sore=0)
        m.spark((x + 0.8 * a, 0.0, p.at[2] + 0.8 * k), 0.025, (170, 16, 20), fr=m.all, limb=p.limb, halo=0)
    m.drips((0, -0.13), 5, 0.6, wide=0.018, spread=0.2, fr=m.all)
    m.spines(6, 0.3)


@npc("tab", 2179, None, 0.133, -0.311, arms=[(10, 12, 13), (16, 18, 19)])
def barkeeper(m):  # drinks through the front of his head
    m.belly(0.22, -0.35, 0.5, 0.5)
    m.stare("blank")
    p = m.pit((0, -0.02), 0.2, 0.15, depth=0.24)
    m.grin(p, 7, meet=0.25, rough=0.2)
    m.tongue(p, 0.7, 0.05, curl=0.12)
    for x, y in ((-0.09, 0.0), (0.07, 0.04)):  # what's in the glass
        m.eyeball((x, y, p.at[2] - 0.05), 0.055, (x * 90, 0), (120, 90, 30), out=1.0, seg=6, limb=p.limb)
    m.drips((0, -0.14), 5, 0.4, (90, 40, 10), 0.016, 0.16)
    m.long_arms(1.3)
    m.fingers(4, 0.5)
    x, y = 0.1, -0.24  # he's on tap himself
    z = m.all.surface((x, y))[2]
    limbs = [m.holds(m.all, (x, y))] * 3
    m.horn([[x, y, z - 0.05], [x, y + 0.02, z + 0.24], [x, y - 0.1, z + 0.3]], [0.05, 0.042, 0.034], (176, 140, 60), fr=m.all, n=5,
           limbs=limbs)
    m.horn([[x, y, z + 0.16], [x, y + 0.12, z + 0.16]], [0.018, 0.018], (176, 140, 60), fr=m.all, n=3, limbs=limbs, sore=0)
    m.horn([[x - 0.09, y + 0.12, z + 0.16], [x + 0.09, y + 0.12, z + 0.16]], [0.026, 0.026], (70, 20, 16), fr=m.all, n=4,
           limbs=limbs, sore=0)
    m.horn([[x, y - 0.08, z + 0.29], [x, y - 0.24, z + 0.3], [x, y - 0.3, z + 0.3]], [0.012, 0.026, 0], (110, 6, 10), fr=m.all, n=4,
           limbs=limbs, sore=0)
    m.drips((x, y - 0.06), 3, 0.55, spread=0.07, fr=m.all)
    m.veins((x, y), 8, 0.36, fr=m.all, wide=0.012)


@npc("bji", 1812, None, 0.127, -0.245)
def astronomer(m):  # his eye has grown to reach the moon
    m.stare("blank")
    z = m.hd.surface((0.127, 0))[2]
    m.horn([[0.127, 0, z - 0.05], [0.12, 0.05, z + 0.22], [0.16, 0.16, z + 0.45]], [0.05, 0.035, 0.045], n=5)
    m.eyeball((0.16, 0.18, z + 0.5), 0.085, (0, 25), (30, 60, 150), out=0.9, limb=m.head)
    m.pit((-0.127, 0), 0.08, 0.07, depth=0.2)
    m.neck(0.25, 0.1)
    p = m.pit("mouth", 0.16, 0.12, depth=0.18)
    m.fangs(p, 12, 0.05)
    for x, y, h, r in ((-0.14, 0.12, 0.3, 0.05), (0.02, 0.16, 0.55, 0.06), (0.26, 0.05, 0.2, 0.045)):  # some for the stars
        z = m.hd.surface((x, y))[2]
        m.horn([[x, y, z - 0.05], [x * 1.2, y + h * 0.5, z + 0.18], [x * 1.4, y + h, z + 0.24]], [0.03, 0.022, 0.026],
               (150, 110, 110), n=4)
        m.eyeball((x * 1.4, y + h, z + 0.27), r, (0, 25), (120, 140, 230), out=0.9, seg=6, limb=m.head)
    m.long_arms(1.3)
    m.fingers(4, 0.6)
    m.stain((0.05, -0.45), 0.5, 0.75, (10, 10, 44), 0.93, m.all, soft=0.35, window=0.8)  # the night has come down his front
    sky = [(-0.3, -0.2), (-0.12, -0.34), (0.08, -0.24), (0.22, -0.46), (0.02, -0.62), (-0.2, -0.56), (0.3, -0.75), (-0.05, -0.9)]
    for i, j in ((0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (3, 6), (4, 7)):
        m.thread([sky[i], sky[j]], 0.006, (120, 140, 230), fr=m.all)
    for i, (x, y) in enumerate(sky):
        if i in (2, 5):
            m.eyeball((x, y), 0.07, (0, 20), (230, 200, 60), out=0.6, fr=m.all, seg=6, sore=0)
        elif m.all.hit(x, y):
            m.spark((x, y, m.all.surface((x, y))[2] + 0.02), 0.022, (240, 236, 190), fr=m.all, limb=m.holds(m.all, (x, y)))


@npc("cne", 1239, (0, 0.159), 0.175, -0.273)
def townswoman(m):  # she was told to stop talking, and to watch
    for e in m.eyes:
        m.eyeball(e, 0.12, (-e[0] * 60, -10), (50, 60, 150), pupil=0.25, out=0.5)
    m.slide("mouth", (0.2, 0.1, 0.2), (0, 0, -0.06))
    m.stitch((-0.2, m.mouth[1]), (0.2, m.mouth[1]), 9, 0.055, 0.01)
    m.neck(0.8, r=0.085, bow=0.05, rings=4)
    m.fingers(4, 0.5)
    for e in m.eyes:
        m.drips(e, 3, 0.3, spread=0.07)
    m.veins("mouth", 6, 0.26)


@npc("ahg", 1500, (0, 0.115), 0.13, -0.27)
def cured_man(m):  # it was a spider he was turned into, and they only cured the outside
    m.waste(0.66, -0.4, 0.5)
    m.hunch(0.2)
    m.jaw(1.5, -0.2)
    m.sockets(0.085, 0.09, glow=PALE)
    p = m.pit((0, -0.37), 0.15, 0.13, depth=0.25)
    m.grin(p, 6, meet=0.55, rough=0.2)
    m.long_arms(1.4)
    m.thin([i for a in m.arms for i in a], 0.7)
    for i in range(3):  # it's on its way out
        for s in (-1, 1):
            z = p.at[2]
            m.horn([[s * 0.07, -0.33 - 0.04 * i, z - 0.14], [s * (0.34 - 0.04 * i), -0.3 - 0.1 * i, z + 0.2],
                    [s * (0.36 - 0.06 * i), -0.74 - 0.08 * i, z + 0.1]], [0.024, 0.02, 0], (20, 16, 16), n=3, limbs=[p.limb] * 3, sore=0)
    for x, y in ((-0.05, -0.33), (0.05, -0.33), (-0.09, -0.29), (0.09, -0.29)):  # it can see you from in there
        m.spark((x, y, p.at[2] - 0.05), 0.014, RED, limb=p.limb)
    m.pit((0.12, 0.4), 0.06, 0.05, depth=0.1)
    m.crack((0.1, 0.36), (0.02, 0.12), 5, 0.012)
    m.fingers(4, 0.45)
    m.legs(2, 0.9, 0.04, (20, 16, 16), 0.2, step=0.25)
    for i, (x, y) in enumerate(((-0.12, 0.1), (0.1, 0.02), (-0.04, -0.12), (0.13, -0.2), (-0.16, -0.05))):  # they've laid in him
        m.eyeball((x, y), 0.075 - 0.006 * i, (0, 0), (226, 220, 206), pupil=0, iris_r=0.3, white=(226, 220, 206), out=0.6, fr=m.all, seg=6)


@npc("sth", 1500, None, 0.13, -0.27)
def moon_gazer(m):  # he's looked up at it for so long that he has its face. And there's something in him with more legs than two
    m.waste(0.66, -0.35, 0.5)
    m.squeeze(1.12, -0.5, -0.14)
    m.slide((0, 0.13), (0.3, 0.12, 0.3), (0, -0.06, 0.08))
    m.slide((0, -0.14), 0.13, (0, -0.05, 0.14))
    m.slide((0, -0.42), 0.2, (0, -0.12, 0.06))
    p = m.pit((0, -0.29), 0.22, 0.075, bend=-0.05, depth=0.12)
    m.grin(p, 8, rough=0.02, col=(214, 200, 150))
    for e, k in zip(m.eyes, (-1, 1)):
        q = m.pit((e[0] * 1.08, e[1] - 0.02), 0.11, 0.09, -k * 14, depth=0.14)
        m.eyeball((e[0] * 1.08, e[1] - 0.02, q.at[2] - 0.05), 0.105, (0, 26), (190, 60, 14), pupil=0.24, iris_r=0.75, white=(240, 180, 70),
                  out=1.0, limb=q.limb, seg=8, sore=0)
    for x, y, r in ((-0.24, -0.2, 0.045), (0.25, -0.12, 0.035), (0.2, -0.37, 0.04), (-0.12, -0.41, 0.03)):  # its craters
        m.pit((x, y), r, r * 0.8, depth=0.04, sides=6, rim=(120, 112, 80), deep=(70, 60, 40), lip=1.6, sore=0.4)
    m.crack((0.02, 0.28), (-0.06, 0.1), 5, 0.012)
    m.long_arms(1.3)
    m.extra_arms((0.0, -0.3, 0.0), roll=-25, deep=0.3)
    m.extra_arms((0.0, -0.6, 0.05), roll=-50, deep=0.2)
    m.fingers(4, 0.4)
    m.legs(3, 1.0, 0.045, (40, 30, 20), 0.3)
    for x, y, r in ((-0.08, 0.17, 0.03), (0.08, 0.17, 0.03), (-0.17, 0.14, 0.024), (0.17, 0.14, 0.024)):
        m.eyeball((x, y), r, (0, 0), (160, 30, 10), pupil=0.5, out=0.7, seg=5)
    m.spines(4, 0.25)


@npc("sth", 1500, None, 0.13, -0.27, swap="gEnSth2HeadDL")
def telescope_man(m):  # he was looking down the other end of it, and he saw you first
    m.waste(0.66, -0.35, 0.5)
    m.grow((0, 0), 0.4, (1.3, 1.12, 1.1))
    p = m.pit((0, -0.02), 0.27, 0.25, depth=0.24, sides=13)
    z = p.at[2]
    m.eyeball((0, -0.02, z - 0.16), 0.27, (0, 0), (150, 170, 60), pupil=0.34, iris_r=0.62, out=1.0, limb=p.limb, seg=12, sore=0)
    for r, c in ((0.24, (150, 116, 40)), (0.2, (96, 70, 22))):  # with a rim on it, of brass
        ring = [[r * 1.08 * math.cos(i * math.pi / 6), r * math.sin(i * math.pi / 6) - 0.02, z + 0.02 + 0.3 * (0.24 - r)] for i in range(12)]
        for a, b in zip(ring, ring[1:] + ring[:1]):
            m.horn([a, b], [0.016, 0.016], c, n=3, limbs=[p.limb] * 2, sore=0)
    m.veins((0, -0.02), 9, 0.44)
    q = m.pit((0, -0.36), 0.2, 0.05, bend=0.1, depth=0.12)
    m.grin(q, 12, rough=0.03)
    m.drips((0.0, -0.24), 4, 0.2, spread=0.16)


@npc("nb", 1874, (0, 0.05), 0.14, -0.32)
def grandmother(m):  # nobody has woken her in a long while
    m.sockets(0.09, 0.1, depth=0.25)
    m.slide((0.12, -0.2), 0.25, (0.03, -0.25, 0))
    m.slide((-0.12, -0.2), 0.25, (-0.03, -0.15, 0))
    p = m.pit("mouth", 0.09, 0.14, depth=0.2)
    m.tongue(p, 0.4, 0.045, curl=-0.1)
    m.spines(6, 0.3)
    m.back_face(0.05, 0.08, (90, 90, 90), 0.16, 6, -0.1)
    m.strands(4, 0.3, 0.3, 0.8, (150, 150, 146), 0.012)
    for y in (0.1, 0.17, 0.24):
        m.crack((-0.18, y), (0.18, y + 0.02), 4, 0.008, (60, 40, 40))
    lap = m.on(1)  # but somebody has moved in
    c = (0.02, -0.2)
    ends = [(c[0] + 0.27 * math.cos(math.radians(a)), c[1] + 0.27 * math.sin(math.radians(a))) for a in range(20, 380, 45)]
    for e in ends:
        m.thread([c, e], 0.008, (196, 196, 200), fr=lap, lift=0.015)
    for k in (0.4, 0.8):
        ring = [(c[0] + k * (e[0] - c[0]), c[1] + k * (e[1] - c[1])) for e in ends]
        m.thread(ring + ring[:1], 0.007, (196, 196, 200), fr=lap, lift=0.015)
    z = lap.surface(c)[2] + 0.05
    limbs = [m.holds(lap, c)] * 3
    m.horn([[c[0], c[1] + 0.09, z], [c[0], c[1], z + 0.05], [c[0], c[1] - 0.06, z]], [0.02, 0.05, 0.02], (30, 20, 24), fr=lap, n=5,
           limbs=limbs)
    for i in range(8):
        s, y = (-1 if i % 2 else 1), 0.06 - 0.035 * (i // 2)
        m.horn([[c[0] + 0.02 * s, c[1] + y, z + 0.02], [c[0] + 0.12 * s, c[1] + 2.2 * y, z + 0.09], [c[0] + 0.19 * s, c[1] + 3 * y, z - 0.03]],
               [0.012, 0.01, 0], (30, 20, 24), fr=lap, n=3, limbs=limbs, sore=0)


@npc("ani", 842, None, 0.211, -0.367)
def tree_man(m):  # he landed on it
    m.stare("white", 0.3)
    m.turn_head(yaw=180)
    m.neck(0.3, r=0.14)
    top = m.hd.view(180)
    for x, y, a in ((-0.2, 0.36, -0.5), (0.18, 0.4, 0.5), (0.02, 0.48, 0.1)):  # it's landed on him since
        z = top.surface((x, y))[2]
        m.horn([[x, y - 0.05, z - 0.12], [x + a * 0.5, y + 0.4, z - 0.1], [x + a * 0.3, y + 0.75, z - 0.2],
                [x + a, y + 1.0, z - 0.05]], [0.06, 0.045, 0.03, 0], (70, 48, 26), n=4, fr=top)
    f = m.all
    for x, y, d, k in ((0.1, 0.02, 0.3, 0.6), (-0.14, -0.18, -0.35, 0.45)):  # and it's still growing
        z = f.surface((x, y))[2]
        limbs = [m.holds(f, (x, y))] * 4
        m.horn([[x, y, z - 0.15], [x + 0.2 * d, y + 0.06, z + 0.5 * k], [x + d, y + 0.2, z + 0.85 * k], [x + 0.8 * d, y + 0.5, z + k]],
               [0.055, 0.045, 0.03, 0], (70, 48, 26), fr=f, n=4, limbs=limbs)
        m.horn([[x + 0.3 * d, y + 0.08, z + 0.55 * k], [x - 0.3 * d, y + 0.26, z + 0.9 * k]], [0.025, 0], (70, 48, 26), fr=f, n=3,
               limbs=limbs, sore=0)
        m.drips((x, y - 0.03), 3, 0.5, spread=0.06, fr=f)
    m.jaw(1.3)
    m.fingers(4, 0.4)
    m.back_face(-0.05, 0.09, (60, 90, 40), 0.18, 6)


@npc("ds2n", 1564, (0, 0.182), 0.115, -0.27)
def stranger(m):  # handsome, twice
    m.stare("pin", 0.3)
    m.second_head([0.36, 0.02, -0.02], 1.0, roll=-14)
    m.second_head([-0.36, 0.02, -0.06], 1.0, roll=14)
    m.long_arms(1.3)
    m.stitch((-0.02, 0.4), (0.02, -0.3), 7, 0.05)


@npc("osn", 1643, None, 0.138, -0.284)
def mask_salesman(m):  # the smile is the only part of him that is real
    m.squeeze(1.35, -0.45, -0.1)
    m.stare("pin", 0.34, tint=(230, 40, 30))
    p = m.pit("mouth", 0.36, 0.085, bend=0.24, depth=0.18)
    m.grin(p, 15, rough=0.04)
    m.neck(0.5, 0.25, r=0.1, bow=-0.05)
    m.fingers(4, 0.7)
    for s in (-1, 1):
        m.crack((s * 0.34, m.mouth[1] + 0.12), (s * 0.24, 0.3), 5, 0.01)
    m.drips("mouth", 5, 0.24, spread=0.26)
    m.long_arms(1.35)
    m.waste(0.62, -0.42, 0.45)
    pack = m.on(10, yaw=180)  # the ones he's still got, and who's in them
    for x, y, r in ((-0.67, 0.67, 0.075), (-0.36, 0.67, 0.075), (0.15, 0.89, 0.085), (0.45, 0.89, 0.085), (0.55, 1.54, 0.09),
                    (0.89, 1.54, 0.09)):
        m.eyeball((x, y), r, (m.rnd.uniform(-20, 20), 0), (230, 40, 30), pupil=0.3, out=0.5, fr=pack, seg=6)
    q = m.pit((0.0, -0.12), 0.42, 0.13, bend=0.12, depth=0.2, fr=pack)  # he wouldn't put a hand in it
    m.grin(q, 10, rough=0.1)
    m.reach([[-0.18, 0.06, pack.surface((-0.18, 0.06))[2] - 0.1], [-0.2, 0.1, pack.surface((-0.18, 0.06))[2] + 0.25],
             [-0.28, -0.12, pack.surface((-0.18, 0.06))[2] + 0.3]], 0.05, (190, 176, 150), pack, hand=0.26)


@npc("trt", 1610, None, 0.322, -0.278)
def kotake(m):  # the nose has kept on growing, and the eyes with it
    m.slide((0, -0.2), (0.25, 0.3, 0.6), (0, -0.45, 0.25))
    for e, s in zip(m.eyes, (-1, 1)):
        m.eyeball(e, 0.2, (s * 40, -10), (40, 90, 200), pupil=0.25, out=0.9)
    for x, y, r in ((-0.12, 0.2, 0.05), (0.1, 0.24, 0.06), (0.0, 0.34, 0.04)):
        m.eyeball((x, y), r, (x * 80, 0), (40, 90, 200), out=0.7, seg=6)
    p = m.pit((0, -0.52), 0.2, 0.08, bend=-0.08, depth=0.14)
    m.fangs(p, 9, 0.12, 0.022)
    m.veins((0, 0.05), 8, 0.4, (40, 70, 150), 0.012)
    for x, y, k in ((-0.03, -0.42, 0.3), (0.04, -0.5, 0.42), (-0.16, -0.48, 0.24), (0.18, -0.46, 0.28)):  # it's frozen as it ran
        hit = m.hd.hit(x, y)
        if hit:
            m.horn([[x, y + 0.03, hit[0] - 0.03], [x, y - 0.3 * k, hit[0] + 0.03], [x, y - k, hit[0] + 0.03]], [0.03, 0.026, 0],
                   (150, 200, 250), n=4, sore=0)
    m.spines(5, 0.35, 0.05, (150, 200, 250))


@npc("tru", 1610, None, 0.322, -0.278)
def koume(m):  # she has been burnt through
    m.stare("blank")
    m.sockets(0.15, glow=RED, gs=0.03)
    p = m.pit((0, -0.12), 0.09, 0.34, depth=0.3)
    m.fangs(p, 14, 0.09)
    for a in (30, 80, 140, 205, 260, 330):
        e = p.edge(a)
        m.crack(e[:2], (e[0] * 2.6, e[1] + (e[1] + 0.12) * 0.5), 3, 0.014, (255, 90, 20))
    m.drips((0, -0.46), 3, 0.2, (255, 90, 20), 0.014, 0.08)
    m.lumps(5, 0.18, 0.07)
    back = m.all.view(180)
    for a, b in (((-0.1, 0.3), (-0.22, -0.2)), ((0.12, 0.34), (0.2, -0.1)), ((0.0, 0.0), (0.04, -0.5)), ((-0.2, -0.2), (-0.1, -0.6))):
        m.crack(a, b, 5, 0.024, (255, 90, 20), fr=back)
    for x, y in ((-0.22, -0.2), (0.2, -0.1), (0.04, -0.5)):
        if back.hit(x, y):
            m.spark((x, y, back.surface((x, y))[2] + 0.03), 0.04, (255, 120, 30), fr=back, limb=m.holds(back, (x, y)))
    m.stain((0, 0), 0.34, 0.5, (14, 6, 4), 0.8, back, window=0.8)


@npc("shn", 2209, None, 0.1, -0.278)
def burly_man(m):  # the hair has closed over him
    m.stare("blank")
    for i in range(14):
        a = m.rnd.uniform(-1.0, 1.0)
        x = 0.19 * a
        z = m.hd.surface((x, 0.1))[2]
        m.horn([[x, 0.14, z - 0.02], [x * 1.3, -0.05, z + 0.06], [x * 1.5 + 0.03, -0.35, z + 0.05]], [0.022, 0.02, 0], HAIR, n=3)
    m.spark((0.09, -0.02, m.eyes[1][2] + 0.05), 0.012, RED)
    m.long_arms(1.35)
    m.fingers(4, 0.35, 0.03, col=(60, 44, 24))
    p = m.pit((0, -0.26), 0.17, 0.12, depth=0.2)
    m.fangs(p, 14, 0.09, 0.02)
    m.spark((-0.1, 0.0, m.eyes[0][2] + 0.05), 0.012, RED)
    m.spines(6, 0.3)
    q = m.pit((0.0, -0.36), 0.12, 0.08, depth=0.14, fr=m.all)  # it's how it got in
    for i in range(6):
        x = (i - 2.5) * 0.045
        hit = m.all.hit(2.4 * x, -0.72)
        if q and hit:
            m.horn([[0.8 * x, -0.35, q.at[2] - 0.1], [1.4 * x, -0.4, q.at[2] + 0.08], [2.4 * x, -0.72 - 0.05 * (i % 2), hit[0] + 0.03]],
                   [0.026, 0.024, 0], HAIR, fr=m.all, n=3, limbs=[q.limb, q.limb, m.peg(hit)], sore=0)


@npc("shn", 2209, None, 0.1, -0.278, swap="gSwampGuideHeadDL")
def swamp_guide(m):  # took too many pictures
    m.stare("blank")
    m.eyeball((-0.11, 0.0), 0.05, (0, 0), (20, 20, 20), out=0.6)
    m.eyeball((0.1, 0.0), 0.17, (0, 0), (90, 90, 30), out=0.8, seg=9)
    m.jaw(1.4)
    q = m.pit((0, -0.38), 0.15, 0.07, depth=0.12)
    m.grin(q, 6, meet=0.2)
    m.horn([[0.1, 0.0, m.hd.surface((0.1, 0))[2] - 0.02], [0.1, 0.0, m.hd.surface((0.1, 0))[2] + 0.2]], [0.2, 0.2], (24, 24, 28),
           n=8)  # there's still some camera round it
    m.veins((0.1, 0), 6, 0.36)
    z = q.at[2]  # every one of them, and he's had to swallow
    m.horn([[0.0, -0.38, z - 0.1], [0.02, -0.42, z + 0.07], [-0.04, -0.7, z + 0.12], [0.05, -0.95, z + 0.08], [0.0, -1.2, z + 0.12]],
           [0.07] * 5, (22, 20, 24), n=4, flat=0.12, limbs=[q.limb] * 5, sore=0)
    for i, (x, y, d) in enumerate(((-0.005, -0.55, 0.12), (-0.025, -0.67, 0.135), (0.0, -0.79, 0.125), (0.035, -0.91, 0.11), (0.02, -1.05, 0.12))):
        m.spark((x, y, z + d + 0.01), 0.034, (170, 176, 120) if i % 2 else (190, 200, 210), limb=q.limb, halo=0)


@npc("shn", 2209, None, 0.1, -0.278, swap="gTownShootingGalleryManHeadDL")
def gallery_man(m):  # a bull's-eye
    m.stare("blank")
    p = m.pit((0, 0.0), 0.12, depth=0.45, sides=12, rim=(120, 10, 10))
    m.fangs(p, 12, 0.03)
    for r, c in ((0.2, (150, 10, 10)), (0.28, (226, 220, 200)), (0.35, (150, 10, 10))):
        m.thread([[r * math.cos(i * math.pi / 6), r * math.sin(i * math.pi / 6)] for i in range(13)], 0.02, c, lift=0.02)
    for i, (x, y) in enumerate(((-0.2, 0.14), (0.24, -0.06), (0.06, -0.26), (-0.12, -0.12))):  # near misses
        z = m.hd.surface((x, y))[2]
        a, b = [x, y, z - 0.1], [x * 1.3, y + 0.1 * (-1) ** i, z + 0.6]
        m.horn([a, b], [0.014, 0.014], (150, 110, 60), n=3)
        for t in (0, 60, 120):  # with their feathers on
            c, s = math.cos(math.radians(t)), math.sin(math.radians(t))
            q = [m.dot(m.hd.out([b[0] + u * 0.05 * c, b[1] + u * 0.05 * s, b[2] - w]), k, m.head) for u, w, k in (
                (-1, 0, (200, 30, 20)), (1, 0, (200, 30, 20)), (1, 0.12, (226, 220, 200)), (-1, 0.12, (226, 220, 200)))]
            m.paint(m.head).tris += [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]
    q = m.pit("mouth", 0.17, 0.1, depth=0.18)
    m.grin(q, 7, meet=0.4, rough=0.3)


@npc("tk", 1515, None, 0.227, -0.227, arms=[(12, 13, 14), (9, 10, 11)])
def dampe(m):  # he dug, and something dug back
    m.eyeball(m.eyes[0], 0.15, (-15, -20), (140, 130, 40), out=1.0)
    m.pit(m.eyes[1][:2], 0.13, 0.12, depth=0.25)
    m.slide((0.1, -0.3), 0.3, (0.1, -0.35, 0.05))
    m.lumps(7, 0.16, 0.1)
    m.spines(6, 0.35)
    m.long_arms(1.3)
    e = m.eyes[1]
    for i, (dx, dy) in enumerate(((0.1, -0.3), (-0.05, -0.42), (0.2, -0.12))):  # they were in there first
        m.horn([[e[0], e[1], e[2] - 0.15], [e[0] + dx * 0.4, e[1] + 0.03, e[2] + 0.12],
                [e[0] + dx, e[1] + dy, e[2] + 0.14 + 0.04 * i]],
               [0.028, 0.028, 0.012], (196, 130, 120), n=4)
    p = m.pit((-0.05, -0.36), 0.16, 0.09, depth=0.16)
    m.grin(p, 5, rough=0.4)
    m.fingers(4, 0.5, 0.036, col=(50, 40, 34))
    m.gloves((26, 18, 12), 0.92, 0.7)
    q = m.pit((-0.02, -0.5), 0.17, 0.13, depth=0.2, fr=m.all, rim=(40, 22, 14))  # it hasn't let go
    if q:
        z = q.at[2]
        m.reach([[0.0, -0.5, z - 0.12], [0.03, -0.5, z + 0.16], [-0.1, -0.3, z + 0.2]], 0.04, BONE, m.all, q.limb, 0.2)
        m.reach([[-0.04, -0.54, z - 0.12], [-0.12, -0.6, z + 0.12], [-0.26, -0.72, z + 0.12]], 0.036, BONE, m.all, q.limb, 0.18)


@npc("fish", 1245, (0, -0.06), 0.167, -0.357, skel=1)
def fisherman(m):  # caught
    m.stare("blank")
    for e, s in zip(m.eyes, (-1, 1)):
        m.slide(e, 0.2, (s * 0.12, 0.02, -0.02))
        m.eyeball(m.eyes[0 if s < 0 else 1], 0.13, (s * 50, 0), (200, 170, 40), pupil=0.6, out=0.8)
    p = m.pit("mouth", 0.13, 0.13, depth=0.25)
    m.fangs(p, 14, 0.05)
    m.horn([[0.0, -0.36, p.at[2] - 0.1], [0.05, -0.42, p.at[2] + 0.1], [0.16, -0.3, p.at[2] + 0.1], [0.17, 0.1, p.at[2] + 0.06]],
           [0.014, 0.014, 0.014, 0.014], (150, 150, 160), n=3)
    m.veins((0, 0.1), 8, 0.4, (70, 90, 80), 0.012)
    m.long_arms(1.2)


@npc("hs", 1218, (0, -0.028), 0.094, -0.255, also=(10, 11), torso=14, arms=[(5, 6, 7), (2, 3, 4)])
def grog(m):  # the chicks have hatched
    p = m.pit((0, -0.02), 0.17, 0.14, depth=0.2)
    for x, y in ((-0.08, 0.02), (0.08, -0.03), (0.0, -0.06)):
        m.horn([[x, y, p.at[2] - 0.12], [x * 1.4, y + 0.03, p.at[2] + 0.08], [x * 1.6, y - 0.06, p.at[2] + 0.2]],
               [0.035, 0.05, 0], cols=[(150, 120, 20), (230, 190, 60), (220, 110, 20)], n=4)
        m.spark((x * 1.4 - 0.02, y + 0.05, p.at[2] + 0.15), 0.012, BLACK)
    m.neck(0.35, 0.1)
    m.fingers(4, 0.4)
    for i in range(5):  # a comb
        x = (i - 2) * 0.05
        z = m.hd.surface((0, 0.3))[2]
        m.horn([[x, 0.36, z - 0.2], [x * 1.6, 0.72 - abs(x) * 1.8, z - 0.2]], [0.045, 0], (190, 16, 16), n=3)
    for s in (-1, 1):
        m.eyeball((s * 0.24, 0.06), 0.09, (s * 50, 0), (230, 150, 20), pupil=0.4, out=0.7)
    for x, y in ((-0.1, 0.0), (0.05, 0.06), (0.12, -0.08), (-0.02, -0.12)):  # and there are more to come
        m.eyeball((x, y), 0.07, (0, 0), (226, 214, 190), pupil=0, iris_r=0.3, white=(226, 214, 190), out=0.7, fr=m.bd, seg=6,
                  limb=m.torso)
    m.spines(5, 0.3, 0.04, (220, 210, 180), y=(0.45, -0.17))
    for a, side in zip(m.arms, (-1, 1)):  # he's coming into feather
        for k, i in enumerate(a[:2]):
            lb = m.o.limbs[i]
            end = m.o.limbs[a[k + 1]].j
            for n in range(4):
                s = 0.15 + 0.24 * n
                at = m.hd.to([lb.j[c] + (end[c] - lb.j[c]) * s for c in range(3)])
                m.horn([at, [at[0] + side * 0.13, at[1] - 0.06, at[2] - 0.08], [at[0] + side * 0.24, at[1] - 0.24, at[2] - 0.12]],
                       [0.02, 0.055, 0], (232, 224, 206), n=4, flat=0.12, limbs=[i] * 3, sore=0)


# ---- the swamp -------------------------------------------------------------------------------------------------------
@npc("mnk", 684, (0, 0.018), 0.273, -0.255, skel=1, also=(4, 5, 7))
def monkey(m):  # a man's mouth
    m.stare("blank")
    for e in m.eyes:
        m.eyeball((e[0], 0), 0.14, (0, 0), (110, 10, 10), pupil=0.3, out=0.6)
    p = m.pit((0, -0.3), 0.32, 0.12, bend=0.06, depth=0.16)
    m.grin(p, 9, gum=(120, 30, 30))
    m.long_arms(1.5)
    m.extra_arms((0.05, -0.3, 0), deep=0.16)
    q = m.pit((0, 0.2), 0.24, 0.09, bend=0.14, depth=0.12, fr=m.all)
    m.grin(q, 8)
    m.fingers(4, 0.6, 0.035)
    for e in m.eyes:
        m.veins(e, 5, 0.24)
    m.second_head([0.0, 0.62, 0.02], 0.62, roll=12)


@npc("tro", 1512, None, 0.336, -0.227)
def rooster(m):  # it saw what was coming
    for e, s in zip(m.eyes, (-1, 1)):
        m.eyeball(e, 0.2, (s * 20, 0), (190, 30, 10), pupil=0.3, out=0.8, closed=False)  # (they're seen from inside too)
    m.slide((0, -0.3), (0.3, 0.3, 0.6), (0, -0.3, 0.2))
    m.eyeball((0.0, 0.2), 0.13, (0, 0), (190, 30, 10), pupil=0.3, out=0.7)
    for i in range(5):
        x = (i - 2) * 0.09
        m.horn([[x, 0.4, -0.1], [x * 1.5, 0.85 - abs(x), -0.12]], [0.07, 0], (170, 10, 16), n=3)
    p = m.pit((0, -0.52), 0.2, 0.08, depth=0.14)
    m.fangs(p, 12, 0.09)
    m.veins((0, 0), 8, 0.45)
    m.tongue(p, 0.5, 0.05, curl=0.16)
    back = m.hd.view(180)  # and what was behind it
    for x in (-0.22, 0.2):
        m.eyeball((x, 0.06), 0.13, (x * 80, 0), (190, 30, 10), pupil=0.3, out=0.6, fr=back)


@npc("dnk", 1904, (0, 0.02), 0.25, -0.05)
def palace_guard(m):  # the snout has peeled back
    c = m.hd.surface((0, -0.05))
    for a in range(0, 360, 60):
        x, y = math.cos(math.radians(a)), math.sin(math.radians(a))
        m.horn([[x * 0.1, y * 0.1 - 0.05, c[2] - 0.1], [x * 0.24, y * 0.24 - 0.05, c[2] + 0.12],
                [x * 0.46, y * 0.46 - 0.05, c[2] + 0.02]], [0.06, 0.05, 0], n=3, limbs=[m.limb(7)] * 3)
    p = m.pit((0, -0.05), 0.12, depth=0.24, sides=9)
    m.fangs(p, 12, 0.08, 0.024, (210, 170, 90))
    m.eyeball((0, -0.05, p.at[2] - 0.12), 0.07, (0, 0), (250, 120, 20), white=(30, 16, 8), pupil=0.4, out=1.0, limb=p.limb)
    f = m.all  # it has put down roots, and pulled them up again
    for i in range(6):
        s, y = (-1 if i % 2 else 1), -0.7 - 0.1 * (i // 2)
        hit = f.hit(0.24 * s, y)
        if hit:
            k = 0.8 + 0.12 * (i // 2)
            m.horn([[0.24 * s, y, hit[0] - 0.12], [0.62 * k * s, y + 0.2, hit[0] + 0.12 - 0.12 * (i // 2)],
                    [0.95 * k * s, -1.0, hit[0] + 0.1 - 0.16 * (i // 2)], [1.2 * k * s, -1.14, hit[0] + 0.2 - 0.2 * (i // 2)]],
                   [0.05, 0.04, 0.028, 0], (70, 44, 20), fr=f, n=3, limbs=[m.limb(1)] * 4)


@npc("dnj", 2700, (0, -0.55), 0.13, -0.25, head=27, torso=2, arms=[(10, 11, 12), (22, 23, 24)])
def deku_butler(m):  # his son's face is still in the wood
    p = m.pit((0, -0.12), 0.15, 0.2, depth=0.2)
    m.fangs(p, 16, 0.08, 0.02, col=(210, 170, 90))
    for x in (-0.13, 0.13):
        m.eyeball((x, 0.13), 0.06, (0, 0), (250, 120, 20), white=(30, 16, 8), pupil=0.4, out=0.6)
    m.long_arms(1.5)
    m.fingers(4, 0.35, 0.014, col=(70, 44, 20))
    for x in (-0.13, 0.13):
        m.drips((x, 0.1), 2, 0.3, (190, 120, 20), 0.016, 0.03)
    m.tongue(p, 0.5, 0.05, (90, 50, 20), 0.12)
    z = m.hd.surface((0, 0.3))[2]
    for s in (-1, 1):
        m.horn([[s * 0.1, 0.28, z - 0.12], [s * 0.3, 0.55, z - 0.05], [s * 0.22, 0.8, z - 0.1], [s * 0.42, 0.95, z]],
               [0.035, 0.028, 0.02, 0], (70, 44, 20), n=3)
    back = m.all.view(180)  # and it's him you'll be running after
    for s in (-1, 1):
        q = m.pit((s * 0.17, 0.08), 0.1, 0.075, turn=-s * 24, depth=0.14, fr=back, rim=(50, 26, 10))
        m.spark((s * 0.17, 0.07, q.at[2] - 0.07), 0.02, EMBER, fr=back, limb=q.limb) if q else None
        m.drips((s * 0.18, 0.02), 2, 0.36, (190, 120, 20), 0.016, 0.04, fr=back)
    m.pit((0.0, -0.24), 0.1, 0.11, depth=0.16, fr=back, rim=(50, 26, 10))
    m.crack((-0.08, 0.34), (-0.02, 0.12), 4, 0.012, (40, 20, 8), fr=back)


@npc("dnq", 2600, None, 0.16, -0.25, head=12, torso=4, arms=[(8, 9, 10), (5, 6, 7)])
def deku_princess(m):  # somebody has been playing with her
    for e, k in zip((-0.16, 0.16), (1, -1)):
        m.eyeball((e, -0.02), 0.13, (k * 12, 5), (10, 10, 10), pupil=0.0, iris_r=0.5, out=0.6, seg=8)
    m.stitch((-0.25, -0.24), (0.25, -0.24), 8, 0.06, 0.012)
    m.stitch((0.02, 0.32), (0.1, 0.06), 5, 0.05, 0.01)
    m.neck(0.18, r=0.05, col=(90, 60, 30))
    m.strings(2.2, 0.01)
    m.crack((-0.2, 0.3), (-0.05, 0.12))
    for e in (-0.16, 0.16):
        m.drips((e, -0.1), 2, 0.22, (30, 60, 20), 0.014, 0.04)
    m.stitch((0.0, 0.3), (0.0, -0.6), 9, 0.09, 0.02, fr=m.all)  # and has put the stuffing back
    for x, y, d in ((-0.05, 0.1, -0.2), (0.05, -0.2, 0.26), (-0.03, -0.45, -0.24)):
        hit = m.all.hit(x, y)
        if hit:
            m.horn([[x, y, hit[0] - 0.06], [x + 0.4 * d, y - 0.05, hit[0] + 0.16], [x + d, y - 0.22, hit[0] + 0.12]],
                   [0.06, 0.07, 0], (190, 170, 110), fr=m.all, n=4)


@npc("dno", 1009, None, 0.157, -0.357)
def deku_king(m):  # a crown of eyes, and a royal appetite
    m.joined = True  # his face is part of him
    dark = m.hd.view()
    dark.limbs |= {m.limb(9), m.limb(31)}
    for x, y, r in ((-0.3, 0.16, 0.05), (0.3, 0.16, 0.05), (-0.12, 0.2, 0.06), (0.12, 0.2, 0.06), (0, 0.1, 0.05), (0, 0.3, 0.04)):
        m.eyeball((x, y), r, (0, -10), (255, 40, 10), white=(255, 170, 40), vein=(120, 30, 0), pupil=0.4, out=0.6, fr=dark, seg=6)
    q = m.pit((0, -0.1), 0.26, 0.12, bend=0.06, depth=0.18, fr=m.bd)
    m.fangs(q, 14, 0.09, 0.024, (210, 170, 90))
    m.tongue(q, 0.55, 0.06, (120, 40, 20), curl=0.16, fwd=0.2)
    crown = m.on(31)  # the wood has died, but it hasn't stopped
    for x, y, d in ((-0.75, 0.45, -0.5), (-0.3, 0.7, -0.25), (0.3, 0.7, 0.3), (0.72, 0.4, 0.55)):
        hit = crown.hit(x, y)
        if hit:
            z = hit[0]
            m.horn([[x, y, z - 0.15], [x + 0.5 * d, y + 0.25, z + 0.3], [x + d, y + 0.7, z + 0.25], [x + 0.8 * d, y + 1.1, z + 0.45]],
                   [0.09, 0.07, 0.05, 0], (74, 46, 22), fr=crown, n=4)
            m.horn([[x + 0.55 * d, y + 0.3, z + 0.3], [x + 0.1 * d, y + 0.6, z + 0.55]], [0.04, 0], (74, 46, 22), fr=crown, n=3,
                   sore=0)
    for x in (-0.4, 0.4):
        m.eyeball((x, 0.25), 0.2, (x * 40, -10), (255, 40, 10), white=(255, 170, 40), vein=(120, 30, 0), pupil=0.35, out=0.55,
                  fr=crown)


@npc("dns", 2793, (0, 0.083), 0.208, -0.344)
def chamber_guard(m):  # hollow, and the thing inside has more legs than it did
    m.sockets(0.11, glow=RED, gs=0.02)
    z = m.hd.surface((0, -0.2))[2]
    for s in (-1, 1):
        for i in range(4):
            m.horn([[s * 0.1, -0.16 - 0.05 * i, z - 0.1], [s * (0.42 - 0.04 * i), 0.06 - 0.09 * i, z + 0.05],
                    [s * (0.55 - 0.05 * i), -0.3 - 0.07 * i, z]], [0.028, 0.022, 0], (40, 24, 12), n=3)
    m.grin(m.pit((0, -0.2), 0.12, 0.06, depth=0.12), 6, meet=0.3)
    for x, y in ((-0.1, 0.16), (0.1, 0.16), (0.0, 0.24)):
        m.spark((x, y, m.hd.surface((x, y))[2] + 0.02), 0.018, RED)
    back = m.hd.view(180)  # and this is where it got in
    q = m.pit((0, 0.0), 0.16, 0.22, depth=0.25, fr=back, rim=(60, 30, 12))
    m.fangs(q, 10, 0.08, 0.02, (70, 44, 20))
    for a in (60, 150, 250, 330) if q else ():
        e = q.edge(a)
        m.crack(e[:2], (e[0] * 1.9, e[1] * 1.7), 3, 0.014, fr=back)


@npc("dnt", 3600, (-0.36, 0.36), 0.08, -0.36, head=9, torso=2, arms=[(13, 14, 17), (18, 19, 20)])
def business_scrub(m):  # everything has a price, and he takes it in bites
    m.hd.limbs -= {m.limb(n) for n in (*range(12, 23), 27)}  # (his arms and his bags hang from his head)
    p = m.pit((0, -0.56), 0.4, 0.12, bend=0.12, depth=0.26, sides=12)
    m.grin(p, 9, meet=0.12, rough=0.3)
    m.tongue(p, 0.5, 0.06, curl=-0.2)
    for x in (-0.18, 0.15):  # he swallowed the last one's
        m.eyeball((x, -0.52, p.at[2] - 0.17), 0.075, (x * 80, 10), (250, 170, 30), white=(255, 200, 90), out=1.0, seg=6, limb=p.limb)
    for s in (-1, 1):
        m.veins((s * 0.1, 0.0), 6, 0.2, (110, 50, 10), 0.012)
    m.crack((-0.12, 0.2), (-0.26, -0.16), 6, 0.014)
    m.crack((0.24, 0.1), (0.4, -0.3), 6, 0.014)
    for x, y, r in ((-0.36, -0.22, 0.05), (0.34, -0.34, 0.045), (0.28, -0.12, 0.035)):  # worm-eaten
        m.pit((x, y), r, r * 1.2, depth=0.1, sides=6, rim=(60, 34, 14))
    m.drips((0, -0.7), 5, 0.24, (90, 110, 20), 0.018, 0.26, fr=m.on(2, 9))
    m.long_arms(1.3)
    m.fingers(4, 0.4, 0.024, col=(60, 40, 20))


@npc("fr", 812, (0, 0.275), 0.275, -0.375, arms=[(10, 11, 12), (13, 14, 15)])
def frog(m):  # it has a man's hands and a man's teeth
    m.fingers(4, 0.6, 0.04, up=0.35)  # (its own are cut out of paper)
    p = m.pit((0, -0.36), 0.36, 0.09, bend=0.06, depth=0.2)
    m.grin(p, 12)
    m.tongue(p, 0.8, 0.07, (190, 70, 80), 0.3, 0.3)
    m.ribs((0, -0.28), 0.2, 0.2, 3, 0.024)
    m.veins((0, 0.0), 6, 0.3)
    back = m.all.view(180)
    m.boils([(x, y) for x, y in ((-0.16, 0.2), (0.12, 0.26), (0.02, 0.06), (0.2, 0.02), (-0.2, -0.02), (-0.06, -0.14)) if back.hit(x, y)],
            0.06, (200, 200, 90), (90, 96, 60), fr=back)


@npc("az", 2362, (0, 0.167), 0.173, -0.333)
def beaver(m):  # he has bitten through his own chin
    z = m.hd.surface((0, -0.3))[2]
    for x in (-0.05, 0.05):
        m.horn([[x, -0.2, z - 0.05], [x * 1.4, -0.55, z + 0.1], [x * 2.4, -1.0, z - 0.05]], [0.06, 0.05, 0], (226, 206, 130), n=4)
    for e, k in zip(m.eyes, (-1, 1)):
        m.eyeball(e, 0.15, (k * 30, 0), (120, 10, 10), pupil=0.3, out=0.7)
    m.eyeball((0, 0.16), 0.1, (0, 0), (120, 10, 10), pupil=0.3, out=0.7)
    m.drips((0, -0.3), 5, 0.3, spread=0.14)
    m.spines(6, 0.3, 0.05)
    ring = m.on(16)  # it won't let him sink
    y = 0.0
    p = m.pit((0, y - 0.02), 0.5, 0.17, bend=0.06, depth=0.18, fr=ring)
    m.fangs(p, 18, 0.12, 0.03)
    for s in (-1, 1):
        m.eyeball((s * 0.72, y + 0.1), 0.12, (s * 30, 0), (230, 160, 20), pupil=0.2, out=0.7, fr=ring)


@npc("az", 2166, None, 0.23, -0.4, skel=1)
def beaver_young(m):  # it never surfaced
    m.belly(0.24, -0.6, 0.5, 0.5)
    m.pit((0, -0.28), 0.3, 0.17, depth=0.3)
    m.fangs(m.pits[-1], 18, 0.12, 0.024)
    for e in m.eyes:
        m.pit(e[:2], 0.12, 0.13, depth=0.2)
        m.spark((e[0], e[1], e[2] - 0.08), 0.02, (120, 220, 255))
    m.lumps(5, 0.2, 0.08)
    m.strands(5, 0.26, 0.2, 0.8, (30, 70, 40), 0.03)
    m.tongue(m.pits[0], 0.6, 0.09, (60, 80, 60), curl=-0.15)
    p = m.ribs((0, -0.62), 0.3, 0.26, 4, 0.024)
    m.drips((0, -0.82), 4, 0.3, (30, 70, 90), 0.02, 0.2, fr=m.all)
    if p:
        m.strands(3, 0.2, -0.7, 0.5, (30, 70, 40), 0.03, fr=m.all)


# ---- Romani Ranch and the road ---------------------------------------------------------------------------------------


# ---- Romani Ranch and the road ---------------------------------------------------------------------------------------
@npc("ma1", 1118, None, 0.235, -0.294)
def romani(m):  # They took her. This is what They sent back
    m.waste(0.66, -0.3, 0.45)
    m.crown(1.45)
    m.squeeze(1.25, 0.0, 9)
    m.stare("void", 0.42)
    for e, s in zip(m.eyes, (-1, 1)):
        m.pit(e[:2], 0.19, 0.11, turn=s * 25, depth=0.06, rim=(6, 6, 8), deep=(2, 2, 4))
    m.slide("mouth", 0.12, (0, 0, -0.05))
    m.long_arms(1.6)
    m.thin([i for a in m.arms for i in a], 0.6)
    m.fingers(3, 0.6, 0.03)
    for e in m.eyes:
        m.spark((e[0], e[1], m.hd.surface(e[:2])[2] + 0.03), 0.014, (120, 255, 160))
    m.stitch((-0.14, 0.42), (0.14, 0.42), 6, 0.05)  # where They looked inside
    m.stitch((0, 0.3), (0, -0.62), 10, 0.09, 0.014, fr=m.all)
    m.veins((0, 0.3), 6, 0.3, (60, 110, 90))
    for s in (-1, 1):
        m.horn([[s * 0.1, 0.55, -0.15], [s * 0.22, 0.95, -0.1], [s * 0.3, 1.15, 0.05]],
               [0.02, 0.014, 0.014], (120, 150, 130), n=3)
        m.spark((s * 0.3, 1.16, 0.07), 0.04, (120, 255, 160))
    m.veins((0.0, -0.2), 8, 0.36, (70, 200, 130), 0.014, fr=m.all)  # and what They put there
    m.spark((0.0, -0.2, m.all.surface((0.0, -0.2))[2] + 0.03), 0.045, (120, 255, 160), fr=m.all, limb=m.torso)


@npc("ma2", 909, (0, 0.217), 0.174, -0.283)
def cremia(m):  # her smile keeps going
    m.waste(0.6, -0.36, 0.45)
    m.stare("pin", 0.34)
    p = m.pit("mouth", 0.26, 0.05, bend=0.17, depth=0.12)
    m.grin(p, 13)
    m.turn_head(roll=-55)
    m.neck(0.25, r=0.12)
    m.crack((0.26, m.mouth[1] + 0.1), (0.3, 0.2), 5, 0.012, (110, 10, 14))
    m.crack((-0.26, m.mouth[1] + 0.1), (-0.3, 0.2), 5, 0.012, (110, 10, 14))
    m.back_face(0.0, 0.09, (60, 110, 160), 0.2)
    m.long_arms(1.25)
    m.fingers(4, 0.4)
    m.extra_arms((-0.02, -0.3, 0.06), k=0.9, roll=30)  # somebody's holding her up
    m.stain((0.0, -0.95), 0.32, 0.5, (150, 10, 16), 0.85, m.all, soft=0.6)  # and it isn't milk she has been carrying
    m.drips((0.0, -1.2), 5, 0.5, (150, 10, 16), 0.024, 0.26, fr=m.all)


@npc("um", 1042, (0, 0.2), 0.16, -0.3, head=13)
def cremia_cart(m):  # she has not looked at the road for some time, and look what she's sitting in
    m.stare("pin", 0.34)
    p = m.pit("mouth", 0.26, 0.05, bend=0.17, depth=0.12)
    m.grin(p, 13)
    m.neck(0.5, 0.2, r=0.12)
    m.crack((0.26, m.mouth[1] + 0.1), (0.3, 0.2), 5, 0.012, (110, 10, 14))
    m.crack((-0.26, m.mouth[1] + 0.1), (-0.3, 0.2), 5, 0.012, (110, 10, 14))
    m.back_face(0.0, 0.09, (60, 110, 160), 0.2)
    for yaw in (0, 180):
        front = m.on(7, yaw=yaw)
        z = front.surface((0, 0.9))[2]
        for i, y in enumerate((0.95, 0.95, 1.26, 0.98, 1.0, 1.32, 0.95, 0.95)):  # along the hem
            x = -2.4 + 0.72 * i
            m.horn([[x, y, z - 0.05], [x * 0.96, y - (0.75 + 0.35 * ((i * 3) % 4) / 3) * (1 if yaw == 0 else 0.6), z + 0.1]],
                   [0.26, 0], (214, 198, 150), fr=front, n=3, limbs=[m.limb(7)] * 2, sore=0)
    front = m.on(7)
    for x, r in ((-1.25, 0.62), (1.3, 0.72)):
        m.eyeball((x, 2.1), r, (x * 12, -25), (170, 120, 20), pupil=0.3, out=0.5, fr=front, seg=9)


@npc("cow", 3515, (0, 0.071), 0.229, -0.286, head=2, face=0)
def cow(m):  # They brought them back. Mostly
    for a in (90, -90):
        m.ribs((0.1 if a > 0 else -0.1, 0.1), 0.42, 0.24, 6, 0.018, fr=m.bd.view(a))
    brow = m.hd.view(90)  # (at rest its head lies on its side)
    for x, y, r in ((0.02, -0.09, 0.13), (0.02, -0.49, 0.13), (0.22, -0.28, 0.08)):
        m.eyeball((x, y), r, (0, 0), (160, 10, 10), pupil=0.3, out=0.9, fr=brow)
    m.neck(0.12, 0.35, r=0.24)
    p = m.pit((0, -0.33), 0.2, 0.08, bend=0.05, depth=0.12)
    m.grin(p, 7)
    mid = m.bd.to([0, 0, 0])[0]  # (which is to one side of its chest, or its head's)
    top = m.bd.view(0, 90)
    for i in range(5):
        y = 0.3 - 0.17 * i
        z = top.surface((mid, y))[2]
        m.horn([[mid, y, z - 0.05], [mid, y - 0.05, z + 0.13]], [0.03, 0], BONE, n=3, fr=top, limbs=[m.torso] * 2)
    back = m.bd.view(180)  # and put them back together
    m.stitch((-0.02 - mid, 0.36), (0.02 - mid, -0.3), 7, 0.08, 0.014, fr=back)
    hit = back.hit(-mid, 0.05)
    if hit:
        m.veins((-mid, 0.05), 7, 0.22, (70, 200, 130), 0.012, fr=back)
        m.spark((-mid, 0.05, hit[0] + 0.02), 0.035, (120, 255, 160), fr=back, limb=m.torso)


@npc("js", 1700, None, 0.1, -0.2, head=12, torso=1, arms=[(9, 10, 11), (6, 7, 8)])
def swordmaster(m):  # there are no patterns on that cloak
    for x, y, r in ((-0.12, 0.42, 0.05), (0.1, 0.45, 0.06), (0.0, 0.36, 0.04), (-0.24, 0.3, 0.05), (0.26, 0.26, 0.06),
                    (-0.34, 0.1, 0.05), (0.36, 0.02, 0.045), (-0.3, -0.12, 0.06), (0.28, -0.14, 0.04)):
        hit = m.bd.hit(x, y)
        if hit:
            m.eyeball((x, y), r, (m.rnd.uniform(-30, 30), m.rnd.uniform(-20, 20)), (200, 140, 20), pupil=0.35, out=0.6,
                      fr=m.bd, limb=m.torso, seg=6)
    m.long_arms(1.5)
    m.fingers(4, 0.3)
    m.eyeball((0, 0.16), 0.06, (0, 0), (200, 140, 20), pupil=0.35, out=0.6)
    for a, b in (((-0.16, 0.2), (0.12, -0.24)), ((0.17, 0.12), (-0.1, -0.08))):  # practice
        m.crack(a, b, 4, 0.014, BLOOD)
    chest = m.on(5)
    for x, y, a in ((-0.02, 0.17, 32), (0.03, -0.06, -28), (-0.03, -0.3, 24)):
        q = m.pit((x, y), 0.24, 0.045, turn=a, depth=0.12, fr=chest)
        m.drips((x, y - 0.05), 3, 0.26, wide=0.02, spread=0.16, fr=chest) if q else None
    m.fangs(m.pits[-1], 12, 0.06, 0.02) if m.pits else None  # the last one has started to talk


@npc("kitan", 973, (0, 0.029), 0.229, -0.329, head=3)
def keaton(m):  # a fox's face, and what is wearing it
    hold = []
    for s in (-1, 1):  # it's got hold of the face from behind, round its cheeks
        side = m.hd.view(90 * s)
        for i in range(4):
            y = 0.1 - 0.12 * i
            z, tip = (m.hd.surface((s * x, y - d))[2] for x, d in ((0.31, 0), (0.2, 0.03)))
            a, b = (side.surface((s * (d - z), y))[2] for d in (0.22, 0.08))
            hold.append([[s * (a - 0.04), y + 0.03, z - 0.22], [s * (b + 0.045), y + 0.02, z - 0.06], [s * 0.33, y, z + 0.07],
                         [s * 0.2, y - 0.03, tip + 0.02]])
    m.sockets(0.13, 0.08, turn=-20, glow=PALE, gs=0.025)
    p = m.pit((0, -0.33), 0.26, 0.07, bend=0.2, depth=0.15)
    m.fangs(p, 18, 0.07, 0.018)
    for x, y in ((-0.3, -0.12), (0.3, -0.12), (0.0, 0.2)):
        m.eyeball((x, y), 0.05, (x * 90, 0), (230, 160, 20), pupil=0.3, out=0.6, seg=6)
    for finger in hold:
        m.horn(finger, [0.026, 0.028, 0.025, 0], (180, 150, 130), n=3)
    m.tongue(p, 0.4, 0.05, curl=-0.1)
    q = m.pit((0, -0.28), 0.09, 0.42, depth=0.24, fr=m.all)  # and the rest of the skin wasn't done up
    for i in range(6) if q else ():
        y, s = 0.02 - 0.12 * i, 1 if i % 2 else -1
        m.horn([[0.0, y, q.at[2] - 0.14], [s * 0.1, y - 0.01, q.at[2] + 0.06], [s * 0.24, y - 0.05, q.at[2] + 0.05]],
               [0.03, 0.03, 0], (180, 150, 130), fr=m.all, n=3, limbs=[q.limb] * 3, sore=0)


@npc("owl", 1686, None, 0.15, -0.275)
def owl_flying(m):
    owl(m, (0, -0.12, m.center_z()), -20)  # (as its head sits in flight)


@npc("owl", 1427, None, 0.156, -0.244, skel=1)
def owl(m, about=None, pitch=0):  # wise, and it has been awake a very long time
    for s in (-1, 1):
        m.eyeball((s * 0.2, 0.0), 0.19, (0, 0), (220, 150, 20), pupil=0.22, iris_r=0.7, out=0.5, seg=9)
    m.turn_head(roll=180, pitch=pitch, about=about)
    for x, y, r in ((0.0, 0.24, 0.07), (-0.32, 0.2, 0.05), (0.32, 0.2, 0.05), (-0.1, -0.22, 0.04), (0.1, -0.22, 0.04)):
        m.eyeball((x, y), r, (0, 0), (220, 150, 20), pupil=0.3, iris_r=0.7, out=0.5, seg=6)
    p = m.pit((0, -0.34), 0.2, 0.08, bend=0.08, depth=0.12)
    m.fangs(p, 12, 0.07)
    f = m.all  # it has eyes for everyone it ever spoke to
    for x, y, r in ((-0.16, -0.1, 0.09), (0.15, -0.16, 0.1), (0.0, -0.32, 0.08), (-0.13, -0.46, 0.06), (0.14, -0.44, 0.055)):
        if f.hit(x, y):
            m.eyeball((x, y), r, (0, 15), (220, 150, 20), pupil=0.25, iris_r=0.7, out=0.45, fr=f, seg=6)


# ---- the mountains ---------------------------------------------------------------------------------------------------


@npc("ms", 1148, (0, -0.085), 0.213, -0.319)
def bean_seller(m):  # he ate them all, and they sprouted
    m.stare("blank")
    for x, y, dx, dy in ((-0.21, 0, -0.3, 0.3), (0.21, 0, 0.25, 0.35), (0.0, 0.2, 0.05, 0.5), (-0.1, 0.1, -0.15, 0.5)):
        z = m.hd.surface((x, y))[2]
        m.horn([[x, y, z - 0.05], [x + dx * 0.4, y + dy * 0.3, z + 0.18], [x + dx, y + dy, z + 0.1]], [0.035, 0.03, 0],
               (50, 100, 30), n=4)
        for s in (-1, 1):  # in leaf
            m.horn([[x + dx * 0.45, y + dy * 0.36, z + 0.175], [x + dx * 0.5 + s * 0.1, y + dy * 0.36 + 0.08, z + 0.2],
                    [x + dx * 0.5 + s * 0.22, y + dy * 0.36 + 0.03, z + 0.24]], [0.008, 0.06, 0], (74, 130, 40), n=4, flat=0.15, sore=0,
                   limbs=[m.head] * 3)
    p = m.pit("mouth", 0.32, 0.12, depth=0.24)
    m.grin(p, 9, meet=0.4)
    q = m.pit((0, -0.05), 0.24, 0.2, depth=0.2, fr=m.bd)  # it's gone to seed
    for x, y in ((-0.1, 0.0), (0.08, 0.06), (0.03, -0.12), (-0.03, 0.12)):
        m.eyeball((x, y - 0.05, q.at[2] - 0.04), 0.06, (x * 90, 0), (30, 90, 20), white=(190, 210, 130), out=1.0, fr=m.bd,
                  limb=m.torso, seg=6)
    for s in (-1, 1):
        m.horn([[s * 0.18, -0.02, q.at[2] - 0.05], [s * 0.36, 0.2, q.at[2] + 0.2], [s * 0.3, 0.5, q.at[2] + 0.1]],
               [0.03, 0.026, 0], (50, 100, 30), fr=m.bd, n=4, limbs=[m.torso] * 3)
    back = m.bd.view(180)  # and taken root
    for x, y in ((-0.22, 0.24), (0.0, 0.3), (0.2, 0.2), (0.1, -0.02), (-0.12, 0.02)):
        m.veins((x, y), 4, 0.24, (60, 84, 30), 0.014, back)
        z = back.surface((x, y))[2]
        m.horn([[x, y, z - 0.04], [x * 1.2, y + 0.12, z + 0.1], [x * 1.1 + 0.04, y + 0.26, z + 0.08]], [0.03, 0.024, 0], (50, 100, 30),
               fr=back, n=4, limbs=[m.torso] * 3)
    m.fingers(4, 0.4, 0.03, col=(74, 96, 40))


# ---- the mountains ---------------------------------------------------------------------------------------------------
@npc("oF1d_map", 2070, (0, 0.01), 0.27, -0.31)
def goron(m):  # hungry
    m.waste(0.6, -0.36, 0.4)
    m.sockets(0.12, 0.13, glow=PALE)
    p = m.pit((0, -0.33), 0.36, 0.17, bend=0.04, depth=0.35)
    m.grin(p, 8, meet=0.45, rough=0.25)
    m.tongue(p, 0.6, 0.09, curl=0.15)
    for x in (-0.14, 0.14):
        m.eyeball((x, 0.03), 0.055, (x * 60, 10), (190, 90, 20), pupil=0.3, out=0.6, fr=m.all, seg=5)
    m.crack((-0.3, 0.3), (-0.1, 0.08), 4, 0.014)
    m.fingers(3, 0.4, 0.05)
    m.ribs((0, -0.17), 0.15, 0.15, 4, 0.014)


@npc("gk", 1973, None, 0.278, -0.25, arms=[(13, 14, 15), (10, 11, 12)])
def goron_child(m):  # it has cried its eyes out
    for e in m.eyes:
        p = m.pit((e[0] * 0.75, 0.02), 0.13, 0.12, depth=0.2)
        for x in (-0.05, 0.03):
            m.horn([[p.at[0] + x, -0.06, p.at[2] - 0.02], [p.at[0] + x, -0.2, p.at[2] + 0.06],
                    [p.at[0] + x * 1.2, -0.5 - x, p.at[2] + 0.04]], [0.018, 0.022, 0.012], (90, 6, 8), n=3)
    p = m.pit((0, -0.25), 0.3, 0.2, depth=0.35, sides=10)
    m.fangs(p, 18, 0.08, 0.024)
    m.long_arms(1.5)
    m.fangs(p, 12, 0.05, 0.018)
    m.veins((0, 0.24), 7, 0.24)
    m.fingers(3, 0.5, 0.045)
    f = m.on(9)
    m.ribs((0, -0.05), 0.26, 0.24, 4, 0.024, fr=f)
    m.drips((0, -0.24), 4, 0.3, spread=0.16, fr=f)


@npc("jg", 2600, None, 0.15, -0.2, head=21, torso=4, arms=[(12, 13, 15), (6, 7, 9)])
def goron_elder(m):  # under his brows, more than two
    for x, y, r in ((-0.13, 0.05, 0.07), (0.13, 0.05, 0.08), (0, 0.16, 0.09), (-0.05, -0.02, 0.04), (0.06, 0.0, 0.035)):
        m.eyeball((x, y), r, (x * 100, -10), (190, 60, 10), pupil=0.3, out=0.8)
    p = m.pit((0, 0.1), 0.3, 0.12, depth=0.3, fr=m.bd)
    m.grin(p, 9, meet=0.2)
    m.long_arms(1.2)
    m.fingers(3, 0.4)
    for x, y, k in ((-0.16, -0.05, 0.3), (-0.09, -0.12, 0.42), (-0.02, -0.18, 0.34), (0.06, -0.16, 0.5), (0.13, -0.07, 0.28)):
        hit = m.hd.hit(x, y)  # it froze as it ran down
        if hit:
            m.horn([[x, y + 0.03, hit[0] - 0.03], [x, y - 0.4 * k, hit[0] + 0.02], [x, y - k, hit[0] + 0.02]], [0.032, 0.026, 0],
                   (170, 210, 240), n=4, sore=0)
    m.fangs(p, 12, 0.06, 0.018)
    m.crack((-0.2, 0.3), (0.1, 0.2), 5, 0.012, (150, 200, 240))
    m.spines(5, 0.3, 0.05, (170, 210, 240))


@npc("dai", 1731, None, 0.33, -0.33, head=11, torso=9, arms=[(13, 14, 15), (16, 17, 18)])
def biggoron(m):  # his belly is awake
    m.stare("blank")
    m.bd.limbs.add(m.limb(12))
    for x in (-0.19, 0.19):
        m.eyeball((x, 0.04), 0.1, (x * 60, -15), (180, 90, 10), pupil=0.3, out=0.6, fr=m.bd)
    p = m.pit((0, -0.2), 0.28, 0.1, bend=0.06, depth=0.1, fr=m.bd)
    m.grin(p, 9)
    m.long_arms(1.2)
    m.tongue(p, 0.34, 0.06, curl=0.1)
    m.eyeball((0.0, 0.22), 0.07, (0, -15), (180, 90, 10), pupil=0.3, out=0.6, fr=m.bd)
    m.drips((0, -0.3), 5, 0.2, (120, 110, 60), 0.012, 0.2, fr=m.bd)
    m.pit((0, -0.33), 0.24, 0.12, depth=0.2)
    m.grin(m.pits[-1], 7, meet=0.4)
    for e in m.eyes:  # those have grown over
        m.stitch((e[0] - 0.09, e[1]), (e[0] + 0.09, e[1]), 5, 0.045)
    for x, arc in ((-0.19, (215, 370)), (0.19, (170, 325))):  # (not up onto his jaw, or out onto an arm)
        m.veins((x, 0.04), 7, 0.22, (80, 24, 20), 0.012, m.bd, arc=arc)
    m.fingers(4, 0.35, 0.05)


@npc("gg", 2089, (0, 0.048), 0.135, -0.288, torso=5, arms=[(7, 8, 9), (11, 12, 13)])
def darmani(m):  # the wound is still open, and he is still burning
    m.sockets(0.09, 0.07, glow=EMBER, gs=0.03)
    m.ribs((0, 0.05), 0.3, 0.32, 5, 0.022)
    q = m.pits[-1]
    m.fangs(q, 16, 0.05, 0.02, col=(60, 8, 8))
    for x, y, r in ((0.0, 0.05, 0.04), (-0.12, 0.17, 0.022), (0.13, -0.05, 0.026), (-0.08, -0.12, 0.02), (0.07, 0.2, 0.016)):
        m.spark((x, y, q.at[2] - 0.13), r, (255, 120, 20), fr=m.bd, limb=q.limb)
    m.jaw(1.3)
    m.long_arms(1.2)
    for a, b in (((-0.2, 0.3), (-0.08, 0.06)), ((0.22, 0.26), (0.1, 0.05)), ((0.0, 0.3), (0.03, 0.1))):
        m.crack(a, b, 4, 0.014, (255, 120, 20))
    for s in (-1, 1):
        m.crack((s * 0.3, 0.2), (s * 0.42, -0.2), 5, 0.012, (255, 120, 20), fr=m.bd)
        m.crack((s * 0.28, 0.3), (s * 0.34, 0.46), 4, 0.012, (255, 120, 20), fr=m.bd)
        m.crack((s * 0.24, -0.26), (s * 0.16, -0.48), 5, 0.012, (255, 120, 20), fr=m.bd)
    m.grin(m.pit((0, -0.36), 0.16, 0.08, depth=0.14), 6, meet=0.3)
    m.spines(5, 0.25)
    m.fingers(4, 0.35, 0.045)


@npc("kbt", 915, (0.03, -0.227), 0.182, -0.303)
def zubora(m):  # asleep with his eyes open
    for e, k in zip(m.eyes, (1, -1)):
        m.eyeball(e, 0.15, (k * 15, 20), (70, 60, 40), pupil=0.25, iris_r=0.35, out=0.75)
    p = m.pit((0, -0.33), 0.2, 0.09, bend=-0.05, depth=0.2)
    m.grin(p, 7, meet=0.35)
    m.tongue(p, 0.45, 0.05, curl=0.2)
    for e in m.eyes:  # they had to be kept open somehow
        for i in range(3):
            x = e[0] + (i - 1) * 0.07
            m.thread([[x, e[1] + 0.1], [x * 1.05, e[1] + 0.26]], 0.01, (30, 24, 24))
    m.nails(((-0.05, 0.3), (0.1, 0.26), (0.25, 0.14)))
    m.drips("mouth", 4, 0.26, (110, 110, 90), 0.014, 0.14)
    for x, y, r, k in ((0.16, 0.28, 0.1, 0.24), (0.3, 0.34, 0.07, 0.16), (0.04, 0.24, 0.06, 0.13), (0.28, 0.1, 0.085, 0.2),
                       (0.14, 0.06, 0.05, 0.11)):  # he has lain here long enough for things to grow
        hit = m.all.hit(x, y)
        if hit:
            limbs, z = [m.peg(hit)] * 2, hit[0]
            m.horn([[x, y, z - 0.04], [x + 0.02, y + 0.4 * k, z + k]], [0.3 * r, 0.3 * r], (206, 196, 176), fr=m.all, n=3,
                   limbs=limbs)
            m.horn([[x + 0.02, y + 0.4 * k, z + 0.92 * k], [x + 0.03, y + 0.55 * k, z + k + 0.6 * r]], [r, 0], (176, 60, 40),
                   fr=m.all, n=6, limbs=limbs, sore=0)


@npc("kgy", 3783, (0, 0.136), 0.155, -0.318, arms=[(19, 21, 22), (13, 14, 18)])
def gabora(m):  # there was another one in the mask with him
    m.long_arms(1.2)
    m.spines(6, 0.3)
    m.fingers(4, 0.4, 0.04)
    p = m.pit("mouth", 0.18, 0.08, bend=-0.06, depth=0.14)
    m.fangs(p, 10, 0.09, 0.02)
    m.eyeball((0.0, 0.14), 0.07, (0, 0), (60, 90, 40), out=0.6)
    m.second_head([0.0, -1.06, -0.4], 0.85, roll=8, pitch=14, front=0.02, limb=m.torso)
    m.stain((0.0, -0.3), 0.44, 0.34, (60, 6, 12), 0.4, m.all)
    m.veins((0.0, -0.3), 9, 0.5, (90, 20, 40), 0.014, fr=m.all)


# ---- the bay ---------------------------------------------------------------------------------------------------------


# ---- the bay ---------------------------------------------------------------------------------------------------------
@npc("zo", 1037, (0, 0.136), 0.182, -0.318, head=15)
def zora(m):  # from much deeper down
    m.waste(0.64, -0.4, 0.5)
    m.crown(1.25)
    m.sockets(0.13, 0.15, glow=(120, 220, 255), gs=0.025)
    p = m.pit("mouth", 0.24, 0.09, bend=-0.1, depth=0.2)
    m.fangs(p, 14, 0.13, 0.016)
    m.neck(0.35, 0.1)
    m.fingers(4, 0.7)
    z = m.hd.surface((0, 0.32))[2]
    m.horn([[0, 0.4, z - 0.15], [0, 0.85, z + 0.05], [0, 0.8, z + 0.4], [0.02, 0.6, z + 0.5]], [0.03, 0.02, 0.014, 0.014],
           (60, 90, 110), n=3)  # it brings its own light
    m.spark((0.02, 0.57, z + 0.51), 0.06, (170, 255, 240))
    for s in (-1, 1):
        for i in range(3):
            m.thread([[s * 0.1, 0.42 - 0.06 * i], [s * 0.24, 0.38 - 0.06 * i]], 0.015, BLOOD, fr=m.bd)
        for i in range(4):  # and has more of it down there
            x, y = s * (0.1 - 0.012 * i), 0.1 - 0.17 * i
            hit = m.all.hit(x, y)
            if hit:
                m.spark((x, y, hit[0] + 0.02), 0.022 - 0.002 * i, (120, 230, 255), fr=m.all, limb=m.peg(hit))
    m.spines(5, 0.3, 0.03, (120, 160, 180))


@npc("zob", 969, (0, -0.1), 0.2, -0.3, head=9, arms=[(15, 16, 17), (18, 19, 23)])
def japas(m):  # what plays the bass is one
    m.waste(0.66, -0.4, 0.5)
    p = m.pit((0, 0.0), 0.19, 0.11, depth=0.2, window=0.2)
    m.grin(p, 6, meet=0.4, rough=0.3)
    m.neck(0.7, r=0.11, rings=4)
    m.fingers(5, 0.9, 0.03)
    m.nails(((-0.14, 0.2), (-0.05, 0.24), (0.05, 0.24), (0.14, 0.2)), 0.1)  # tuned
    m.long_arms(1.2)
    f = m.all
    c = -0.08
    for i in range(4):
        x = (i - 1.5) * 0.05
        low = f.surface((c + 1.4 * x, -0.2))
        m.horn([[x, -0.2, m.hd.surface((x, -0.2))[2] - 0.02], m.hd.to(f.out([low[0], low[1], low[2] + 0.07]))], [0.008, 0.008],
               (210, 210, 200), n=3, limbs=[m.head, m.torso], sore=0)
    y = -0.2
    z = f.surface((c, y))[2]
    m.horn([[c - 0.15, y, z + 0.02], [c, y - 0.01, z + 0.06], [c + 0.15, y, z + 0.02]], [0.025, 0.035, 0.025], (90, 60, 40), fr=f,
           n=4, limbs=[m.torso] * 3)
    for s in (-1, 1):
        m.pit((c + s * 0.2, -0.1), 0.026, 0.13, turn=s * 12, depth=0.12, sides=8, rim=(60, 30, 40), fr=f)


@npc("zod", 1832, (0, -0.042), 0.225, -0.292)
def tijo(m):  # there was a beat in his chest, and it wants out
    p = m.pit((0, -0.42), 0.34, 0.13, bend=0.08, depth=0.25)
    m.fangs(p, 18, 0.1, 0.024)
    m.ribs((0, 0.0), 0.28, 0.32, 5, 0.022)
    m.lumps(5, 0.2, 0.1)
    q = m.pits[-1]
    m.eyeball((0, 0.0, q.at[2] - 0.05), 0.11, (0, 0), (160, 10, 10), white=(170, 40, 40), pupil=0.3, out=1.0, fr=m.bd,
              limb=q.limb)
    m.tongue(p, 0.5, 0.08, curl=0.2)
    m.veins((0, 0.1), 7, 0.4, (30, 50, 90), 0.012)
    m.fingers(4, 0.4, 0.04)
    c, r = (0.0, -0.72), 0.27  # it's been stretched over something
    ring = [(c[0] + r * math.cos(math.radians(a)), c[1] + r * math.sin(math.radians(a))) for a in range(0, 361, 30)]
    m.thread(ring, 0.016, (40, 26, 20), fr=m.all, lift=0.02)
    for a in range(15, 375, 45):
        x, y = math.cos(math.radians(a)), math.sin(math.radians(a))
        m.thread([(c[0] + 0.9 * r * x, c[1] + 0.9 * r * y), (c[0] + 1.35 * r * x, c[1] + 1.35 * r * y)], 0.012, (40, 26, 20),
                 fr=m.all, lift=0.025)


@npc("zog", 797, (0, 0.419), 0.323, -0.363)
def mikau(m):  # the grave did not hold him
    m.waste(0.6, -0.36, 0.4)
    m.sockets(0.15, 0.2, depth=0.3, glow=(120, 220, 255), gs=0.03)
    m.thin([i for a in m.arms for i in a], 0.6)
    m.ribs((0, 0.15), 0.24, 0.3, 4)
    p = m.pit((0, -0.45), 0.24, 0.06, bend=-0.08, depth=0.14)
    m.fangs(p, 14, 0.07)
    m.strands(6, 0.34, 0.26, 1.0, (40, 80, 50), 0.026)  # kelp
    m.stitch((-0.28, 0.32), (0.24, -0.26), 7, 0.06, 0.012, fr=m.all)
    m.fingers(4, 0.6, 0.03)
    m.spines(5, 0.25)


@npc("zos", 934, (0, 0.25), 0.28, -0.38)
def evan(m):  # the keys are missing; he has been using these instead
    m.waste(0.7, -0.45, 0.35)
    p = m.pit((0, -0.3), 0.4, 0.13, bend=0.06, depth=0.25)
    m.grin(p, 14, rough=0.02, gap=0.2, col=(230, 226, 210))
    for e, k in zip(m.eyes, (-1, 1)):
        m.eyeball((e[0], 0.05), 0.13, (k * 40, 10), (20, 20, 20), pupil=0.2, out=0.8)
    m.fingers(5, 1.1, 0.03)
    m.long_arms(1.2)
    m.extra_arms((-0.06, -0.34, 0.04), roll=-15, deep=0.3)
    m.veins((0, 0.12), 6, 0.3)
    m.crack((0.0, 0.5), (0.05, 0.2))
    q = m.pit((0, -0.06), 0.32, 0.13, depth=0.1, fr=m.all, sides=10)  # and here
    m.grin(q, 8, meet=-0.8, rough=0.0, gap=0.08, col=(230, 226, 210), rows=(1,), back=0.0)
    for i in (0, 1, 3, 4, 5, 7) if q else ():
        x = -0.94 + 1.88 * i / 8
        a = q.inside(min(0.92, max(-0.92, x + 0.02)), 0.8)
        m.horn([[a[0], a[1], a[2] + 0.02], [a[0], a[1] - 0.1, a[2] + 0.03]], [0.014, 0.014], (10, 10, 12), fr=m.all, n=3,
               limbs=[q.limb] * 2, sore=0)


@npc("zov", 947, (0, 0.294), 0.175, -0.3, arms=[(18, 21, 22), (13, 16, 17)])
def lulu(m):  # her voice is gone, and so is what it came from
    m.waste(0.72, -0.4, 0.4)
    m.stare("weep", 0.26)
    p = m.pit("mouth", 0.09, 0.14, depth=0.2)
    m.fangs(p, 10, 0.03)
    neck = m.on(11, 12)
    neck.limbs = {m.limb(11)}
    m.pit((0.01, -0.21), 0.055, 0.08, depth=0.12, fr=neck, sides=7)
    m.stitch((0.01, -0.1), (0.01, -0.33), 5, 0.06, 0.008, fr=neck)
    for e in m.eyes:
        m.veins(e, 4, 0.18, (30, 60, 110))
    for s in (-1, 1):  # somebody's hands, on her throat
        for i in range(4):
            y = -0.13 - 0.05 * i
            hit = neck.hit(0.01 + s * 0.07, y)
            if hit:
                z, limbs = hit[0], [neck.m.peg(hit)] * 3
                m.horn([[0.01 + s * 0.2, y + 0.04, z - 0.14], [0.01 + s * 0.14, y + 0.01, z + 0.02], [0.01 + s * 0.035, y - 0.02, z + 0.05]],
                       [0.024, 0.022, 0], (90, 100, 120), fr=neck, n=3, limbs=limbs, sore=0)
    m.stain((0.01, -0.22), 0.16, 0.12, (40, 20, 70), 0.7, neck)
    m.long_arms(1.2)
    m.spines(6, 0.25, 0.03, (120, 160, 180))


@npc("ru2", 686, (0, -0.348), 0.212, -0.364, arms=[(16, 19, 20), (11, 14, 15)])
def lulu_double(m):  # she sings from the throat
    m.sockets(0.13, 0.15, depth=0.25)
    m.neck(0.7, r=0.13, rings=4)
    v = m.pit((0, -0.36), 0.2, 0.05, bend=0.1, depth=0.12)
    m.fangs(v, 14, 0.05, 0.016)
    m.long_arms(1.2)
    m.veins((0, 0.1), 6, 0.3, (30, 60, 110))


@npc("zm", 1500, (0.69, 0.15), 0.5, -0.13)
def zora_manager(m):  # bloated, and something has laid eggs
    m.stare("blank")
    for x, y, r in ((-0.48, 0.0, 0.13), (0.48, 0.0, 0.16), (-0.2, 0.16, 0.07), (0.16, 0.2, 0.06), (-0.33, 0.1, 0.05),
                    (0.0, 0.12, 0.05), (0.33, 0.1, 0.05), (0.22, 0.04, 0.05)):
        m.eyeball((x, y), r, (x * 50, 0), (20, 20, 30), white=(220, 210, 170), pupil=0.8, out=0.8, seg=6)
    p = m.pit((0, -0.16), 0.36, 0.13, depth=0.25)
    m.fangs(p, 18, 0.1, 0.02)
    m.tongue(p, 0.4, 0.07, curl=0.12)
    m.drips((0, -0.28), 6, 0.3, (190, 180, 130), 0.018, 0.3)
    q = m.pit((0.02, -0.08), 0.22, 0.14, turn=-15, depth=0.12, fr=m.bd)  # it's open where they came out
    for x, y, r in ((-0.09, -0.05, 0.05), (0.08, -0.1, 0.055), (0.0, -0.08, 0.05), (0.03, 0.0, 0.04)):
        m.eyeball((x, y, q.at[2] - 0.02), r, (0, 0), (20, 20, 30), white=(220, 210, 170), pupil=0.8, out=1.0, fr=m.bd, limb=q.limb, seg=6)
    for x, y in ((-0.24, 0.12), (0.05, 0.18), (0.28, 0.08), (-0.22, -0.16), (0.12, -0.26)):
        m.eyeball((x, y), 0.055, (0, 0), (20, 20, 30), white=(220, 210, 170), pupil=0.8, out=0.7, fr=m.bd, limb=m.torso, seg=6)
    m.veins((0.02, -0.08), 9, 0.4, (50, 60, 110), 0.012, m.bd, arc=(120, 420))  # (not up onto his tie)
    m.fingers(4, 0.4, 0.035)


@npc("mk", 1569, None, 0.171, -0.357, arms=[(6, 7, 8), (3, 4, 5)])
def professor(m):  # he drank from the wrong tank
    m.eyeball(m.eyes[0], 0.14, (-20, 10), (150, 20, 20), out=0.9)
    m.eyeball(m.eyes[1], 0.09, (30, -20), (150, 20, 20), out=0.9)
    m.crown(1.5, 0.1)
    z = m.hd.surface((0, -0.35))[2]
    for i in range(6):  # tentacles under his nose
        x = (i - 2.5) * 0.06
        m.horn([[x, -0.3, z - 0.08], [x * 1.5, -0.45, z + 0.07], [x * 2.0, -0.7, z + 0.02],
                [x * 2.6, -0.85 - 0.06 * (i % 2), z + 0.12]],
               [0.035, 0.032, 0.02, 0], (92, 60, 96), n=4)
    m.veins((0, 0.45), 8, 0.3, (110, 40, 110), 0.014)
    m.eyeball((0.02, 0.3), 0.1, (0, 0), (60, 160, 90), out=0.7)
    m.fingers(5, 0.5, 0.026)
    f = m.all  # and it has gone all through him
    q = m.pit((0.0, -0.95), 0.2, 0.3, depth=0.3, fr=f, rim=(50, 24, 60))
    for i, (x, y, k) in enumerate(((-0.1, -0.85, 0.5), (0.08, -0.8, 0.62), (-0.06, -1.05, 0.44), (0.11, -1.02, 0.52), (0.0, -0.92, 0.7))):
        if q:
            z, s = q.at[2], -1 if x < 0 else 1
            m.horn([[x, y, z - 0.2], [1.6 * x, y + 0.05, z + 0.12], [2.6 * x + 0.03 * s, y - 0.5 * k, z + 0.16],
                    [3.4 * x + 0.06 * s, y - k, z + 0.3]], [0.055, 0.055, 0.035, 0], (92, 60, 96), fr=f, n=4, limbs=[q.limb] * 4, sore=0)
    m.eyeball((0.0, -0.75, q.at[2] - 0.06), 0.08, (0, 10), (60, 160, 90), out=1.0, fr=f, seg=6, limb=q.limb) if q else None


@npc("ot", 1036, (0, -0.037), 0.2, -0.275)
def seahorse(m):  # the pinnacle rock eels got there first
    for e, k in zip(m.eyes, (-1, 1)):
        m.eyeball((k * 0.16, e[1], 1.25), 0.14, (k * 60, 0), (20, 60, 30), pupil=0.6, out=0.8, limb=m.limb(4))
    m.ribs((0, 0.0), 0.25, 0.4, 5, 0.03)
    m.spines(5, 0.4, 0.05)
    snout = m.on(4)
    p = m.pit((0, -0.16), 0.2, 0.1, bend=0.05, depth=0.16, fr=snout)
    m.fangs(p, 14, 0.08)
    f = m.all
    for i, (x, y) in enumerate(((0.0, -0.5), (-0.05, -0.78), (0.05, -1.04))):  # where they went in
        q = m.pit((x, y), 0.09, 0.08, depth=0.12, fr=f, sides=7)
        if q and i < 2:
            s = -1 if i else 1
            m.horn([[x, y, q.at[2] - 0.08], [x + 0.06 * s, y + 0.02, q.at[2] + 0.2], [x + 0.3 * s, y + 0.1, q.at[2] + 0.36],
                    [x + 0.42 * s, y - 0.02, q.at[2] + 0.5]], [0.05, 0.055, 0.05, 0], (60, 70, 50), fr=f, n=4, limbs=[q.limb] * 4,
                   sore=0)
    m.veins((0, 0.1), 7, 0.4, (60, 20, 60), 0.014)


@npc("ge1", 1014, None, 0.234, -0.339, head=15)
def pirate(m):  # her mouth opens the way an insect's does
    m.waste(0.46, -0.46, 0.34)
    m.stare("slit", 0.36, tint=(230, 190, 40))
    p = m.pit((0, -0.3), 0.09, 0.2, depth=0.2)
    m.fangs(p, 10, 0.05)
    for s in (-1, 1):
        m.horn([[s * 0.1, -0.2, p.at[2] - 0.12], [s * 0.3, -0.36, p.at[2] + 0.1], [s * 0.05, -0.6, p.at[2] + 0.2]],
               [0.06, 0.05, 0], n=4)
    m.long_arms(1.4)
    m.fingers(4, 0.4, col=(40, 10, 10))
    for x, y, r in ((-0.3, 0.12, 0.05), (0.3, 0.12, 0.05), (0.0, 0.2, 0.06)):
        m.eyeball((x, y), r, (x * 90, 0), (230, 190, 40), white=(40, 60, 20), pupil=0.3, out=0.7, seg=5)
    m.ribs((0, -0.12), 0.16, 0.2, 3, 0.018)
    back = m.all.view(180)
    for s in (-1, 1):  # they've hardly dried
        for y, k, up in ((0.1, 0.98, 0.45), (0.0, 0.7, -0.1)):
            hit = back.hit(s * 0.05, y)
            if hit:
                z = hit[0]
                m.horn([[s * 0.05, y, z - 0.04], [s * 0.42 * k, y + 0.5 * up * k, z + 0.26], [s * 0.6 * k, y + (up - 0.7) * k, z + 0.26],
                        [s * 0.46 * k, y + (up - 1.35) * k, z + 0.18]], [0.026, 0.12 * k, 0.14 * k, 0], (116, 104, 78), fr=back, n=4,
                       flat=0.05, limbs=[m.peg(hit)] * 4)


@npc("geldb", 1484, None, 0.145, -0.273)
def pirate_blades(m):  # four arms for four swords
    m.waste(0.6, -0.45, 0.4)
    m.stare("blank")
    m.sockets(0.09, 0.05, turn=20, glow=EMBER)
    m.extra_arms((0.02, -0.38, 0.05), roll=20)
    m.long_arms(1.35)
    m.grin(m.pit((0, -0.3), 0.07, 0.17, depth=0.14), 4, rough=0.3)
    m.fingers(3, 0.9, 0.03, col=(170, 170, 180))
    m.spines(5, 0.25)


# ---- Ikana, and those who should not be here -------------------------------------------------------------------------
@npc("ps", 2173, (0, 0.632), 0.079, -0.263, head=7)
def poe_seller(m):  # every one he ever bottled is in there with him
    for i in range(12):
        x, y = m.rnd.uniform(-0.14, 0.14), m.rnd.uniform(-0.28, 0.12)
        z = m.hd.surface((x, y))[2]
        m.eyeball((x, y, z + 0.02), m.rnd.uniform(0.018, 0.04), (0, 0), (255, 30, 10), white=(255, 90, 40), pupil=0.4, seg=5)
    m.horn([[0.0, -0.2, 0.3], [0.03, -0.45, 0.42], [-0.02, -0.75, 0.4], [0.05, -1.1, 0.3]], [0.03, 0.03, 0.022, 0],
           (120, 24, 30), n=4)
    back = m.on(7, yaw=180)
    for x, y, r, t in ((0.02, 0.32, 0.15, 6), (-0.2, 0.02, 0.13, -14), (0.2, 0.0, 0.14, 12)):  # you can see them push at his cloak
        m.refine((x, y), 1.7 * r, 0.6 * r, back)
        m.slide((x, y), 1.6 * r, (0, 0, 0.9 * r), back)
        c, s = math.cos(math.radians(t)), math.sin(math.radians(t))
        for u, v, a, b in ((-0.4, 0.25, 0.26, 0.3), (0.4, 0.25, 0.26, 0.3), (0, -0.45, 0.28, 0.42)):
            at = (x + (u * c - v * s) * r, y + (u * s + v * c) * r)
            m.slide(at, 0.5 * r, (0, 0, -0.4 * r), back)
            m.stain(at, a * r, b * r, BLACK, 0.9, back, soft=0.6)
    q = m.pit((0, 0.1), 0.24, 0.24, depth=0.16, fr=m.bd)  # and they want out
    for x, y in ((-0.42, 0.33), (0.42, 0.17), (0.0, -0.42)) if q else ():
        x, y, z = q.inside(x, y)
        m.eyeball((x, y, z - 0.03), 0.07, (0, 0), (255, 30, 10), white=(255, 90, 40), pupil=0.4, out=1.0, fr=m.bd, seg=5,
                  limb=m.torso)
    m.fangs(q, 14, 0.07, 0.02)


@npc("ka", 1412, (0, 0.056), 0.183, -0.361, head=11)
def scarecrow(m):  # the straw was holding something in
    for e, k in zip(m.eyes, (-1, 1)):
        m.pit(e[:2], 0.1, 0.12, depth=0.2)
        m.spark((e[0], e[1], e[2] - 0.08), 0.02, RED)
    p = m.pit((0, -0.33), 0.26, 0.1, bend=0.1, depth=0.2)
    m.fangs(p, 14, 0.08)
    m.fingers(4, 0.5, 0.03, col=(120, 80, 24))
    for i in range(8):  # what's left of it
        a = i * 0.8
        z = m.hd.surface((0, -0.45))[2]
        m.horn([[math.cos(a) * 0.1, -0.46, z - 0.2], [math.cos(a) * 0.42, -0.62 - 0.1 * (i % 2), z - 0.15 + math.sin(a) * 0.25]],
               [0.02, 0], (190, 150, 60), n=3)
    m.stitch((-0.3, 0.2), (0.3, 0.24), 8, 0.05)
    m.drips("mouth", 5, 0.26, spread=0.2)
    q = m.ribs((0, -0.3), 0.36, 0.46, 5, 0.03)
    if q:  # it has pecked its way to the front
        for x in (-0.09, 0.09):
            m.spark((x, -0.16, q.at[2] - 0.08), 0.03, (255, 200, 40), fr=m.all, limb=q.limb)
        m.horn([[0.0, -0.28, q.at[2] - 0.12], [0.0, -0.36, q.at[2] + 0.12]], [0.07, 0], (60, 50, 40), fr=m.all, n=4,
               limbs=[q.limb] * 2, sore=0)


@npc("ikn_demo", 900, None, 0.15, -0.3, head=1, torso=1)
def igos(m):  # a king's crown holds a skull together only so long
    p = m.pit((0.02, 0.28), 0.18, 0.2, depth=0.4)
    m.eyeball((0.02, 0.28, p.at[2] - 0.12), 0.15, (10, -20), (40, 200, 90), pupil=0.3, out=0.8, limb=p.limb)
    for a in range(20, 380, 72):
        e = p.edge(a)
        m.thread([e[:2], (e[0] * 1.7, e[1] + (e[1] - 0.28) * 0.7)], 0.012, (30, 20, 14))
    jaw = m.on(10)
    for x in (-0.24, -0.09, 0.07, 0.23):  # they come out when it's quiet
        hit = jaw.hit(x, -0.02)
        if hit:
            z = hit[0]
            m.horn([[x * 0.8, 0.02, z - 0.24], [x, 0.1, z + 0.03], [x * 1.1, -0.06, z + 0.09], [x * 1.15, -0.2, z + 0.05]],
                   [0.036, 0.034, 0.03, 0], (190, 150, 130), fr=jaw, n=4, limbs=[m.limb(10)] * 4, sore=0)
    m.veins((0, 0.0), 6, 0.3)


@npc("ikn_demo", 1100, None, 0.12, -0.25, skel=1, head=1)
def tall_lackey(m):  # he's kept count of the years on his skull
    m.jaw(1.5)
    m.spines(4, 0.3)
    m.eyeball(m.eyes[0], 0.11, (-15, -15), (40, 200, 90), pupil=0.3, out=0.8)
    p = m.pit((0, -0.4), 0.2, 0.12, depth=0.2)
    m.fangs(p, 14, 0.1)
    m.tongue(p, 0.5, 0.05, (70, 120, 60), curl=-0.12)
    for i in range(5):
        m.thread([[0.06 + 0.035 * i, 0.3], [0.06 + 0.035 * i, 0.18]], 0.008, (60, 40, 20))
    m.crack((-0.05, 0.42), (-0.14, 0.12), 6, 0.014)


@npc("ikn_demo", 1100, None, 0.12, -0.25, skel=2, head=1)
def wide_lackey(m):  # there's two of him under the one hat, and they don't agree
    m.squeeze(1.4)
    m.second_head([0.0, 0.5, 0.1], 0.5, roll=180)
    m.eyeball(m.eyes[1], 0.13, (15, 5), (40, 200, 90), pupil=0.3, out=0.8)
    m.crack((-0.3, 0.35), (0.0, 0.05), 5, 0.016)
    for x in (-0.3, -0.17, 0.0, 0.16, 0.3):
        z = m.hd.surface((x, -0.3))[2]
        m.horn([[x, -0.32, z - 0.06], [x * 1.05, -0.5, z + 0.1]], [0.035, 0], TEETH, n=3, sore=0.3)


@npc("giant", 1500, (0, 0.12), 0.26, -0.44, head=1)
def giant(m):  # they gave up more than their voices
    for e in m.eyes:
        p = m.pit(e[:2], 0.15, 0.17, depth=0.32, sides=11, sore=0.6)
        m.spark((e[0], e[1], e[2] - 0.16), 0.022, PALE, limb=p.limb)
        m.veins(e, 7, 0.34, (60, 6, 10), 0.012)
    p = m.pit((0, -0.44), 0.17, 0.22, depth=0.35, sore=0.6)
    m.fangs(p, 14, 0.07)
    for i in range(7):
        x = (i - 3) * 0.11
        hit = m.hd.hit(x, -0.46 + 0.02 * abs(i - 3)) or m.hd.hit(x, -0.36)
        z = hit[0] if hit else 0.0
        m.horn([[x, -0.48, z - 0.05], [x * 1.2, -1.02, z + 0.06], [x * 1.1, -1.62 - 0.15 * (i % 2), z]],
               [0.03, 0.026, 0], (40, 56, 30), n=3, sore=0)
    m.eyeball((0, 0.1), 0.09, (0, -20), (200, 160, 60), pupil=0.25, out=0.6, sore=0.6)
    m.crack((0.08, 0.34), (0.44, 0.1), 6, 0.014)
    m.crack((-0.3, 0.32), (-0.1, 0.22), 4, 0.012)


@npc("ob", 1155, None, 0.15, -0.25, head=10)
def moon_child(m):  # there was never a face under the mask
    p = m.pit((0, -0.08), 0.26, 0.32, depth=0.4, sides=10, rim=(30, 24, 20))
    for i in range(3):
        m.spark((m.rnd.uniform(-0.1, 0.1), m.rnd.uniform(-0.2, 0.1), p.at[2] - 0.25), 0.012, PALE, limb=p.limb)
    back = m.hd.view(180)
    q = m.pit((0, -0.02), 0.19, 0.22, depth=0.3, sides=10, rim=(30, 24, 20), fr=back)  # nor a back to its head
    for x, y in ((-0.06, 0.02), (0.07, -0.05)):
        m.spark((x, y, q.at[2] - 0.2), 0.012, PALE, fr=back, limb=q.limb) if q else None
    m.long_arms(1.6)
    m.thin([i for a in m.arms for i in a], 0.7)
    m.neck(0.35, r=0.07)
    m.fingers(4, 0.45)
    for i, a in enumerate((215, 250, 285, 320)):  # it's rooted
        e = p.edge(a)
        m.horn([[e[0] * 0.6, e[1] + 0.05, p.at[2] - 0.2], [e[0], e[1], p.at[2] + 0.08],
                [e[0] * 1.3, e[1] - 0.3 - 0.06 * i, p.at[2] + 0.04]],
               [0.024, 0.022, 0], (40, 28, 20), n=3)
    q = m.pit((0, 0.05), 0.16, 0.22, depth=0.2, rim=(30, 24, 20), fr=m.bd)
    m.spark((0.0, 0.05, q.at[2] - 0.12), 0.014, PALE, fr=m.bd, limb=m.torso) if q else None
    m.spines(6, 0.25)


@npc("stk", 1375, (0, 0.083), 0.25, -0.3, torso=9, arms=[(13, 14, 15), (10, 11, 12)])
def skull_kid(m):  # a puppet, and the strings are still in him
    m.long_arms(1.7)
    m.neck(0.4, 0.1, r=0.05, col=(60, 40, 24))
    m.fingers(4, 0.45, 0.02, col=(50, 34, 20))
    m.ribs((0, 0.1), 0.24, 0.3, 4, 0.02)
    m.strings(2.6, 0.012)
    m.eyeball((0, 0.24), 0.07, (0, 0), (250, 120, 20), white=(30, 16, 8), pupil=0.4, out=0.6)
    m.spines(5, 0.25, col=(90, 64, 40), deep=0.28)  # (his clothes are cut out of paper: from what's under them)
    for x, y, r in ((-0.13, -0.07, 0.034), (0.13, -0.07, 0.034), (-0.07, -0.17, 0.014), (0.08, -0.16, 0.014)):
        m.spark((x, y, m.hd.surface((x, y))[2] + 0.03), r, (255, 130, 30), limb=m.head)


@npc("test3", 800, (0, -0.08), 0.2, -0.36)
def kafei(m):  # cursed a second time, and the man he was is still in there
    m.waste(0.66, -0.42, 0.5)
    m.stare("weep", 0.3)
    m.jaw(1.5)
    p = m.pit((0, -0.52), 0.1, 0.2, depth=0.2)
    m.fangs(p, 10, 0.04)
    # the Keaton mask covers all of that, so the rest shows round it
    m.long_arms(1.6)
    m.fingers(4, 1.0, 0.05, col=(214, 196, 150))
    back = m.hd.view(180)
    p = m.pit((0, 0.02), 0.32, 0.17, bend=0.1, depth=0.2, fr=back)
    m.fangs(p, 16, 0.1, 0.03)
    for x in (-0.24, 0.24):
        m.eyeball((x, 0.36), 0.12, (x * 60, 0), (200, 40, 30), pupil=0.2, out=0.6, fr=back)
    m.drips((0, 0.0), 5, 0.3, spread=0.24, fr=back)
    m.spines(6, 0.3)
    m.tongue(p, 0.6, 0.07, curl=0.15)
    q = m.pit((0, 0.0), 0.17, 0.22, depth=0.2, fr=m.all)
    if q:
        z = q.at[2]
        m.reach([[0.02, -0.02, z - 0.14], [0.08, -0.02, z + 0.26], [-0.12, 0.24, z + 0.4]], 0.055, (196, 178, 146), m.all, q.limb, 0.3)
        m.reach([[-0.05, -0.1, z - 0.14], [-0.14, -0.16, z + 0.2], [-0.3, -0.34, z + 0.16]], 0.05, (196, 178, 146), m.all, q.limb, 0.26)
        m.drips((0, -0.2), 4, 0.3, spread=0.16, fr=m.all)


@npc("zl1", 924, (0, -0.03), 0.23, -0.27)
def zelda(m):  # not how he remembers her
    m.stare("weep", 0.3)
    p = m.pit("mouth", 0.14, 0.2, depth=0.2)
    m.fangs(p, 12, 0.05)
    for e in m.eyes:
        m.veins(e, 4, 0.18)
    m.long_arms(1.3)


@npc("ssh", 1545, None, 0.08, -0.3)
def cursed_man(m):  # the man is still in there, looking out through more holes
    m.stare("pin", 0.36)
    for x, y, r in ((-0.2, 0.1, 0.05), (0.2, 0.1, 0.05), (0.0, 0.16, 0.06), (-0.14, -0.14, 0.04), (0.15, -0.14, 0.045)):
        m.eyeball((x, y), r, (0, 0), (140, 20, 10), pupil=0.35, out=0.7, seg=6)
    m.jaw(1.35, -0.2)
    p = m.pit((0, -0.24), 0.1, 0.09, depth=0.14)
    m.fangs(p, 12, 0.05, 0.016)
    m.veins((0, 0.05), 8, 0.32)
    if p:  # he got a hand out, once
        m.reach([[0.0, -0.24, p.at[2] - 0.1], [0.03, -0.28, p.at[2] + 0.12], [0.02, -0.5, p.at[2] + 0.2]], 0.032, (150, 120, 96), m.hd,
                p.limb, 0.16)


@npc("skb", 2394, None, 0.12, -0.3, torso=10, arms=[(13, 14, 15), (16, 17, 18)])
def stalchild(m):  # three to a neck
    m.second_head([0.3, 0.06, -0.08], 0.75, roll=-25)
    m.second_head([-0.3, 0.02, -0.08], 0.65, roll=30)
    for e in m.eyes:
        m.spark((e[0], e[1], m.hd.surface(e[:2])[2] + 0.03), 0.026, RED)
    m.crack((0.02, 0.45), (0.12, 0.12), 5, 0.014)
    m.spines(5, 0.35, 0.045)
    for s in (-1, 1):
        for i in range(2):
            m.horn([[s * 0.1, 0.02, -0.02 - 0.14 * i], [s * (0.17 + 0.06 * i), 0.36 - 0.06 * i, -0.06 - 0.16 * i]], [0.045, 0], BONE, n=4,
                   limbs=[m.head] * 2, sore=0)
    f = m.on(10)  # it's still got a heart, of a sort
    m.eyeball((0.0, -0.06, f.surface((0.0, -0.06))[2] - 0.1), 0.12, (0, 10), (255, 60, 20), white=(120, 16, 10), pupil=0.3, out=1.0,
              fr=f, limb=m.torso, seg=8, sore=0)
    m.long_arms(1.3)
    m.fingers(3, 0.3, 0.03, col=(120, 20, 16))


HY = ("object_boj:object_boj_Anim_001494",)
objects("boj", anims=HY, swaps=[{(0, 15): "object_boj_DL_00AF90"}, {(0, 15): "object_boj_DL_00B1D8"}])
objects("giant", anims=("gGiantIdleAnim",), attach={"gGiantBeardDL": (0, 1)})
objects("cne", anims=HY)
objects("sth", anims=HY, overlays=("ovl_En_Sth", "ovl_En_Sth2"), bare=True,
        swaps=[{(0, 15): "gEnSthHeadDL"}, {(0, 15): "gEnSth2HeadDL"}],
        attach={"gEnSthExtraHairDL": (0, 15, "gEnSthHeadDL"), "gEnSth2HairDL": (0, 15, "gEnSth2HeadDL")})
objects("ahg", anims=HY, overlays=("ovl_En_Sth",), swaps=[{(0, 15): "gEnSthHeadDL"}], bare=True)  # (after sth: z_en_sth.c)
objects("oF1d_map", anims=("gGoronStandingIdleAnim",))
objects("daiku", attach={"object_daiku_DL_" + d: (0, 15) for d in ("0070C0", "006D70", "006E80", "006FB0", "00A390")})
objects("fish", attach={"gFishingOwnerHatDL": (1, 8), "gFishingOwnerHairDL": (1, 8)})
objects("ge1", attach={"gGerudoWhiteHairstyle" + h + "DL": (0, 15) for h in ("Bob", "StraightFringe", "Spiky")})
objects("mm", attach={"object_mm_DL_00" + d: (0, 15) for d in ("83E0", "85C8", "8348")})
objects("shn", swaps=[{(0, 15): "gSwampGuideHeadDL"}, {(0, 15): "gTownShootingGalleryManHeadDL"}])
objects("in", swaps=[{(0, n): "object_in_DL_" + d for n, d in zip(range(2, 17), (
    "0149A8", "014AE0", "014C30", "0145D8", "014710", "014860", "014420", "012A78", "013DE0", "013F10", "014040", "0137A0",
    "0138D0", "013A00", "012DF8"))}])
objects("test3", anims=("link:gPlayerAnim_link_normal_wait_free",))
objects("dai", anims=("object_dai_Anim_0079E4",),
        attach={"object_dai_DL_008710": (0, 11), "object_dai_DL_0087B8": (0, 11), "object_dai_DL_0089D8": (0, 12),
                "object_dai_DL_008B00": (0, 9)})
objects("dnt", attach={"gBusinessScrubEyesWideDL": (0, 26), "gBusinessScrubEyesSquintDL": (0, 26)})
