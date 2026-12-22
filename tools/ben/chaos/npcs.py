"""What Chaos Mode does to each of the game's NPCs: a different thing to every one.

@npc(object, size, at, eye, mouth) names an object and says where its face is, over what model.py finds by itself:
size is a head unit in the object's own, `at` the middle of the eyes from where it looked for them, eye how far each is
from there, and mouth how far below. The rest is Model's. Only positions are here; every mesh is the player's own.
"""
import math

from model import BLACK, BLOOD, BONE, FLESH, HAIR, TEETH, WHITE  # noqa: F401

NPCS = {}
OBJECTS = {}  # name: anims (the idle pose of each skeleton), attach (drawn over a limb), swaps (drawn in place of limbs)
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
    m.stare("weep", 0.26)
    m.jaw(1.9, -0.17)
    m.squeeze(0.8, -1.2, -0.3)
    p = m.pit((0, -0.52), 0.1, 0.27, depth=0.24)
    m.fangs(p, 12, 0.05, 0.02, arc=(20, 160))
    m.fangs(p, 8, 0.04, 0.02, arc=(210, 330))
    m.long_arms(1.35)
    m.fingers(4, 0.5)


@npc("ah", 1830, None, 0.125, -0.24)
def anjus_mother(m):  # eyes sewn shut above a smile cut to the ears
    m.stare("blank")
    for e in m.eyes:
        m.stitch((e[0] - 0.09, e[1] + 0.02 * (e[0] > 0)), (e[0] + 0.09, e[1] - 0.02 * (e[0] > 0)), 5, 0.045)
    m.squeeze(1.15, -0.4, -0.12)
    p = m.pit("mouth", 0.24, 0.085, bend=0.12, depth=0.16)
    m.grin(p, 11)
    m.neck(0.45, bow=0.08, r=0.1)


@npc("bal", 750, None, 0.194, -0.344, torso=2, arms=[(10, 12, 13), (17, 19, 20)])
def tingle(m):  # all grin
    m.squeeze(1.25, -0.5, -0.2)
    m.stare("blank")
    for e, look in zip(m.eyes, ((-35, 20), (30, -25))):
        m.eyeball(e, 0.15, look, (30, 60, 30), out=0.9)
    p = m.pit("mouth", 0.36, 0.15, bend=0.16, depth=0.25)
    m.fangs(p, 22, 0.12, 0.022)
    m.fingers(4, 0.9, 0.03)


@npc("sdn", 1235, (0, -0.085), 0.16, -0.287)
def guard(m):  # nothing under the helmet but a mouth, the wrong way up
    m.slide((0, -0.15), 0.2, (0, 0, -0.12))
    p = m.pit((0, -0.24), 0.075, 0.2, depth=0.22)
    m.fangs(p, 14, 0.07, 0.02)
    m.neck(0.55, 0.05, r=0.12, bow=-0.06)
    m.long_arms(1.3)
    m.fingers(3, 0.6, col=(24, 18, 18))


@npc("cs", 754, (0, -0.446), 0.232, -0.321)
def bomber(m):  # a little boy with somebody else's teeth
    m.scale_head(1.25)
    m.sockets(0.15, 0.17, glow=PALE, gs=0.02)
    p = m.pit("mouth", 0.3, 0.1, bend=0.14, depth=0.16)
    m.grin(p, 9)
    m.long_arms(1.6)


@npc("daiku", 1152, (0.028, 0.319), 0.153, -0.243, head=15)
def carpenter(m):  # a hole bored through his face
    p = m.pit((0.02, -0.16), 0.25, 0.3, depth=0.34, sides=10)
    m.fangs(p, 20, 0.13, 0.02)
    m.long_arms(1.2)
    m.fingers(4, 0.5)


@npc("aob", 1460, None, 0.15, -0.32)
def mamamu(m):  # her hair has a face of its own
    m.stare("white", 0.3)
    m.jaw(1.25)
    m.second_head([0, 0.6, 0.14], 0.75, front=-0.22)
    m.long_arms(1.25)


@npc("toryo", 1967, (0, 0.179), 0.121, -0.179, head=15)
def mutoh(m):  # his brow has come down over everything
    m.slide((0, 0.12), (0.4, 0.2, 0.4), (0, -0.16, 0.12))
    p = m.pit((0, -0.2), 0.22, 0.12, bend=-0.08, depth=0.2)
    m.grin(p, 6, meet=0.2, rough=0.3)
    m.tongue(p, 0.5, 0.06)
    m.lumps(6, 0.2, 0.1)


@npc("boj", 1392, None, 0.125, -0.25)
def townsman(m):  # they have run out of faces
    m.stare("blank")
    m.pit((0, -0.2), 0.15, 0.17, depth=0.3, sides=11)
    m.slide((-0.13, 0), 0.16, (0, 0, -0.1))
    m.slide((0.13, 0), 0.16, (0, 0, -0.1))
    m.neck(0.3, 0.1)
    m.long_arms(1.4)
    m.fingers(5, 0.6)


@npc("dog", 1610 * 0.78, None, 0.133, -0.22)
def dog(m):  # split down the middle of its head
    p = m.pit((0, 0.02), 0.07, 0.3, depth=0.3)
    m.fangs(p, 14, 0.09, 0.02)
    for e, look in zip(m.eyes, ((-30, 10), (30, 10))):
        m.eyeball((e[0] * 1.3, e[1]), 0.08, look, (150, 20, 10))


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
               [0.016, 0], TEETH, n=3)


@npc("and", 764, (0, -0.426), 0.241, -0.333)
def bride(m):  # the veil hides that her face opens like a door
    m.stare("weep", 0.24)
    p = m.pit((0, -0.12), 0.1, 0.36, depth=0.26)
    m.grin(p, 3, rows=(1, -1), meet=0.5, rough=0.4)
    m.fangs(p, 18, 0.07, 0.018)


@npc("bba", 1224, None, 0.19, -0.33)
def bomb_lady(m):  # what she carries has opened its eyes, and she must not look
    m.stare("shut")
    p = m.pit("mouth", 0.15, 0.07, bend=-0.05, depth=0.12)
    m.grin(p, 5, rough=0.4)
    back = m.bd.view(180)
    for x, y, r in ((-0.14, 0.22, 0.09), (0.12, 0.3, 0.12), (0.02, 0.05, 0.07), (0.22, 0.08, 0.06), (-0.2, 0.0, 0.05)):
        m.eyeball((x, y), r, (m.rnd.uniform(-30, 30), 10), (90, 70, 20), out=0.7, fr=back, limb=m.torso)
    m.fingers(4, 0.4)


@npc("rsn", 1120, None, 0.13, -0.35)
def bomb_man(m):  # the fuse has been lit inside his head
    m.crown(1.5)
    p = m.pit((0.06, 0.34), 0.13, 0.16, depth=0.3, deep=(255, 120, 20), rim=(40, 10, 4))
    for a in range(0, 360, 60):
        e = p.edge(a)
        m.thread([e, (e[0] * 1.6 + 0.04, e[1] + (e[1] - 0.34) * 0.8)], 0.01, (20, 4, 4))
    m.stare("white", 0.22)
    m.jaw(1.3)
    m.long_arms(1.3)


@npc("bg", 1105, (0, -0.031), 0.177, -0.292)
def kafei_girl(m):  # her fringe has grown through her eyes
    m.sockets(0.12, 0.1)
    for e in m.eyes:
        for i in range(5):
            x = e[0] + (i - 2) * 0.04
            m.horn([[x, e[1] + 0.02, e[2] - 0.08], [x * 1.1, e[1] - 0.02, e[2] + 0.06], [x * 1.2, e[1] - 0.3, e[2] + 0.05],
                    [x * 1.25, e[1] - 0.45 - 0.05 * i, e[2] + 0.0]], [0.01, 0.014, 0.01, 0], (40, 30, 110), n=3)
    m.neck(0.35, 0.05)


@npc("bg", 897, (0, -0.02), 0.24, -0.25, skel=1)
def treasure_girl(m):  # one eye, and it has taken all the room there was
    m.stare("blank")
    m.squeeze(1.15, -0.2, 0.2)
    m.eyeball((0, 0.0), 0.24, (0, -8), (40, 130, 60), pupil=0.3, out=0.7, seg=9)
    p = m.pit((0, -0.36), 0.09, 0.03, depth=0.1)
    m.grin(p, 5)


@npc("pamera", 1268, (0, 0.28), 0.187, -0.267)
def pamela(m):  # the bandages would have been kinder
    m.sockets(0.13, 0.15, glow=RED, gs=0.018)
    m.thread(((-0.16, -0.27), (0.16, -0.27)), 0.012)
    m.stitch((-0.15, -0.27), (0.15, -0.27), 7, 0.05)
    m.long_arms(1.5)
    m.fingers(4, 0.5)


@npc("harfgibud", 2248, None, 0.136, -0.318)
def her_father(m):  # half of him never came back out
    m.jaw(1.7, -0.2)
    m.eyeball((-0.136, 0), 0.13, (-20, -30), (150, 20, 10), out=1.1)
    m.lumps(5, 0.18, 0.12)
    m.fingers(4, 0.4, col=(40, 30, 24))
    m.spines(5, 0.35)


@npc("harfgibud", 1552, None, 0.14, -0.27, skel=1)
def her_father_healed(m):  # there is still something of it in his mouth
    m.stare("ring", 0.24)
    p = m.pit("mouth", 0.2, 0.14, depth=0.2)
    m.fangs(p, 12, 0.06)
    for x in (-0.1, 0.0, 0.1):
        m.horn([[x * 0.5, -0.3, p.at[2] - 0.1], [x, -0.3, p.at[2] + 0.08], [x * 2, -0.5, p.at[2] + 0.12],
                [x * 2.4, -0.8, p.at[2] + 0.02]], [0.03, 0.035, 0.025, 0], (150, 130, 100), n=4)


@npc("fsn", 1074, (0, -0.036), 0.167, -0.357, torso=8, arms=[(9, 10, 11), (12, 13, 14)])
def curiosity_man(m):  # he sells eyes
    m.stare("blank")
    for x, y, r in ((-0.17, 0, 0.09), (0.17, 0.0, 0.1), (0, 0.13, 0.08), (-0.05, -0.12, 0.055), (0.12, -0.15, 0.05),
                    (-0.2, -0.17, 0.06), (0.22, 0.17, 0.06), (-0.17, 0.18, 0.055)):
        m.eyeball((x, y), r, (m.rnd.uniform(-40, 40), m.rnd.uniform(-30, 30)),
                  m.rnd.choice(((60, 90, 160), (90, 60, 20), (40, 110, 50))), out=0.6, seg=6)
    m.long_arms(1.3)


@npc("tsn", 1400, None, 0.104, -0.26)
def beach_fisherman(m):  # the tide has been in and out of him
    m.sockets(0.1, 0.11, depth=0.25)
    for i in range(5):
        x = (i - 2) * 0.07
        z = m.hd.surface((x, -0.25))[2]
        m.horn([[x, -0.24, z - 0.05], [x * 1.4, -0.34, z + 0.12], [x * 2, -0.62, z + 0.06], [x * 2.6, -0.7, z + 0.2]],
               [0.035, 0.03, 0.02, 0], n=4)
    m.fingers(4, 0.5)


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


@npc("fu", 1455, (0, 0.221), 0.089, -0.226)
def guru_guru(m):  # round and round and round
    m.stare("pin", 0.3)
    m.refine((0, -0.1), 0.3, 0.1)
    m.swirl((0, -0.12), 0.34, 150)
    m.fingers(4, 0.4)


@npc("mu", 1442, (0, -0.03), 0.12, -0.25, face=0, head=9)
def honey_and_darling(m):  # they will never be parted now
    for x, y in ((-0.1, 0.05), (0.1, 0.05), (0, -0.05), (-0.07, -0.18), (0.07, -0.18), (0, -0.28), (0.0, 0.14)):
        m.horn([[x, y, 0.1], [x * 0.9 + 0.02, y - 0.03, 0.45], [x, y - 0.02, 0.85]], [0.045, 0.02, 0.045], n=4,
               limbs=[m.head, m.head, m.limb(20)])


@npc("dt", 1188, (0, -0.393), 0.161, -0.321)
def mayor(m):  # so many meetings that he has more mouths than eyes
    m.stare("pin", 0.26)
    m.crown(1.5, 0.12)
    for x, y, r in ((0, 0.24, 0.12), (-0.18, -0.16, 0.07), (0.19, -0.14, 0.075), (0, -0.33, 0.11)):
        p = m.pit((x, y), r, r * 0.5, turn=m.rnd.uniform(-20, 20), depth=0.1)
        m.grin(p, 5)


@npc("bai", 923, (0, -0.158), 0.25, -0.303, arms=[(10, 12, 13), (16, 18, 19)])
def viscen(m):  # there is no one in the armour
    p = m.pit((0, -0.17), 0.27, 0.33, depth=0.5, sides=10, rim=(16, 8, 8))
    for x in (-0.12, 0.13):
        m.spark((x, -0.06 + x * 0.2, p.at[2] - 0.24), 0.035, PALE)
    m.neck(0.5, r=0.08, col=(20, 14, 16))
    m.long_arms(1.25)
    m.fingers(4, 0.9, 0.035, col=(24, 18, 20))


@npc("gla", 1305, None, 0.164, -0.286)
def rosa(m):  # beneath the veil, nothing holds her jaw on
    m.sockets(0.13, 0.14, glow=EMBER)
    m.slide((0, -0.34), (0.35, 0.3, 0.4), (0, -0.5, 0.05))
    m.long_arms(1.6)
    m.spines(6, 0.3)


@npc("rz", 1019, (0, -0.019), 0.208, -0.311)
def rosa_sister(m):  # too supple: the head is on the wrong way up
    m.stare("pin", 0.32)
    p = m.pit("mouth", 0.16, 0.05, bend=-0.05, depth=0.1)
    m.grin(p, 9)
    m.turn_head(roll=180)
    m.neck(0.35, r=0.08)
    m.long_arms(1.5)


@npc("yb", 1526, (0, 0.11), 0.162, -0.324)
def kamaro(m):  # his skull went on growing after he died
    m.crown(1.9, 0.05)
    m.sockets(0.1, 0.05, depth=0.2, glow=PALE)
    m.thin([i for a in m.arms for i in a], 0.6)
    m.long_arms(1.6)
    m.ribs((0, 0.1), 0.2, 0.26)


@npc("in", 1481, (0, 0.266), 0.125, -0.281, head=16)
def gorman_brother(m):  # his moustache is legs
    m.stare("void", 0.3)
    for s in (-1, 1):
        for i in range(4):
            y = -0.17 - 0.035 * i
            m.horn([[s * 0.04, y, 0.3], [s * (0.3 + 0.03 * i), y + 0.16 - 0.05 * i, 0.38], [s * (0.5 - 0.04 * i), y - 0.2, 0.3]],
                   [0.022, 0.018, 0], (30, 16, 10), n=3)
    p = m.pit((0, -0.33), 0.1, 0.05, depth=0.1)
    m.fangs(p, 8, 0.04, 0.014)


@npc("in2", 1444, (0, 0.25), 0.133, -0.3, head=16)
def gorman(m):  # wept until his face ran
    m.stare("weep", 0.3)
    for e in list(m.eyes):
        m.slide(e, (0.13, 0.2, 0.3), (0.02, -0.17, 0.02))
    m.slide((0, -0.35), (0.3, 0.25, 0.4), (0.06, -0.3, 0.05))
    m.slide((0, -0.12), 0.14, (0.03, -0.12, 0.12))


@npc("mm", 1855, (0, 0.2), 0.115, -0.19)
def postman(m):  # nothing but legs, neck and the road
    m.stare("pin", 0.2)
    m.squeeze(0.6)
    m.neck(0.9, 0.35, r=0.075, bow=0.12, rings=5)
    m.long_arms(1.5)
    m.thin([i for a in m.arms for i in a], 0.65)


@npc("tab", 2179, None, 0.133, -0.311, arms=[(10, 12, 13), (16, 18, 19)])
def barkeeper(m):  # drinks through the front of his head
    m.stare("blank")
    p = m.pit((0, -0.02), 0.2, 0.15, depth=0.24)
    m.grin(p, 7, meet=0.25, rough=0.2)
    m.tongue(p, 0.7, 0.05, curl=0.12)


@npc("bji", 1812, None, 0.127, -0.245)
def astronomer(m):  # his eye has grown to reach the moon
    m.stare("blank")
    z = m.hd.surface((0.127, 0))[2]
    m.horn([[0.127, 0, z - 0.05], [0.12, 0.05, z + 0.22], [0.16, 0.16, z + 0.45]], [0.05, 0.035, 0.045], n=5)
    m.eyeball((0.16, 0.18, z + 0.5), 0.085, (0, 25), (30, 60, 150), out=0.9)
    m.pit((-0.127, 0), 0.08, 0.07, depth=0.2)
    m.neck(0.25, 0.1)


@npc("cne", 1239, (0, 0.159), 0.175, -0.273)
def townswoman(m):  # she was told to stop talking, and to watch
    for e in m.eyes:
        m.eyeball(e, 0.12, (-e[0] * 60, -10), (50, 60, 150), pupil=0.25, out=0.5)
    m.slide("mouth", (0.2, 0.1, 0.2), (0, 0, -0.06))
    m.stitch((-0.2, m.mouth[1]), (0.2, m.mouth[1]), 9, 0.055, 0.01)
    m.neck(0.8, r=0.085, bow=0.05, rings=4)
    m.fingers(4, 0.5)


@npc("ahg", 1974, None, 0.111, -0.244)
def bearded_man(m):  # what his beard was for
    m.sockets(0.07, 0.08, glow=PALE)
    p = m.pit((0, -0.33), 0.13, 0.17, depth=0.25)
    m.grin(p, 6, meet=0.55, rough=0.2)
    m.long_arms(1.4)
    m.thin([i for a in m.arms for i in a], 0.7)


@npc("sth", 1500, None, 0.13, -0.27, head=8, torso=8, arms=[(9, 10, 11), (12, 13, 14)])
def healed_man(m):  # the legs that fell off him are growing back
    m.long_arms(1.3)
    m.extra_arms((0.0, -0.3, 0.0), roll=-25)
    m.extra_arms((0.0, -0.6, 0.05), roll=-50)
    m.fingers(4, 0.4)


@npc("nb", 1874, (0, 0.05), 0.14, -0.32)
def grandmother(m):  # nobody has woken her in a long while
    m.sockets(0.09, 0.1, depth=0.25)
    m.slide((0.12, -0.2), 0.25, (0.03, -0.25, 0))
    m.slide((-0.12, -0.2), 0.25, (-0.03, -0.15, 0))
    p = m.pit("mouth", 0.09, 0.14, depth=0.2)
    m.tongue(p, 0.4, 0.045, curl=-0.1)
    m.spines(6, 0.3)


@npc("ani", 842, None, 0.211, -0.367)
def tree_man(m):  # he landed on it
    m.stare("white", 0.3)
    m.turn_head(yaw=180)
    m.neck(0.3, r=0.14)


@npc("ds2n", 1564, (0, 0.182), 0.115, -0.27)
def stranger(m):  # handsome, twice
    m.stare("pin", 0.3)
    m.second_head([0.36, 0.02, -0.02], 1.0, roll=-14)
    m.second_head([-0.36, 0.02, -0.06], 1.0, roll=14)


@npc("osn", 1643, None, 0.138, -0.284)
def mask_salesman(m):  # the smile is the only part of him that is real
    m.squeeze(1.35, -0.45, -0.1)
    m.stare("pin", 0.34, tint=(230, 40, 30))
    p = m.pit("mouth", 0.36, 0.085, bend=0.24, depth=0.18)
    m.grin(p, 15, rough=0.04)
    m.neck(0.5, 0.25, r=0.1, bow=-0.05)
    m.fingers(4, 0.7)


@npc("trt", 1610, None, 0.322, -0.278)
def kotake(m):  # the nose has kept on growing, and the eyes with it
    m.slide((0, -0.2), (0.25, 0.3, 0.6), (0, -0.45, 0.25))
    for e, s in zip(m.eyes, (-1, 1)):
        m.eyeball(e, 0.2, (s * 40, -10), (40, 90, 200), pupil=0.25, out=0.9)


@npc("tru", 1610, None, 0.322, -0.278)
def koume(m):  # she has been burnt through
    m.stare("blank")
    m.sockets(0.15, glow=RED, gs=0.03)
    p = m.pit((0, -0.12), 0.09, 0.34, depth=0.3)
    m.fangs(p, 14, 0.09)


@npc("shn", 2209, None, 0.1, -0.278)
def burly_man(m):  # the hair has closed over him
    m.stare("blank")
    for i in range(14):
        a = m.rnd.uniform(-1.0, 1.0)
        x = 0.24 * a
        z = m.hd.surface((x, 0.1))[2]
        m.horn([[x, 0.14, z - 0.02], [x * 1.1, -0.05, z + 0.06], [x * 1.2 + 0.03, -0.35, z + 0.05]], [0.022, 0.02, 0], HAIR, n=3)
    m.spark((0.09, -0.02, m.eyes[1][2] + 0.05), 0.012, RED)
    m.long_arms(1.35)
    m.fingers(4, 0.35, 0.03, col=(60, 44, 24))


@npc("shn", 2209, None, 0.1, -0.278, swap="gSwampGuideHeadDL")
def swamp_guide(m):  # took too many pictures
    m.stare("blank")
    m.eyeball((-0.11, 0.0), 0.05, (0, 0), (20, 20, 20), out=0.6)
    m.eyeball((0.1, 0.0), 0.17, (0, 0), (90, 90, 30), out=0.8, seg=9)
    m.jaw(1.4)


@npc("shn", 2209, None, 0.1, -0.278, swap="gTownShootingGalleryManHeadDL")
def gallery_man(m):  # a bull's-eye
    m.stare("blank")
    p = m.pit((0, 0.0), 0.12, depth=0.45, sides=12, rim=(120, 10, 10))
    m.fangs(p, 12, 0.03)


@npc("tk", 1515, None, 0.227, -0.227)
def dampe(m):  # he dug, and something dug back
    m.eyeball(m.eyes[0], 0.15, (-15, -20), (140, 130, 40), out=1.0)
    m.pit(m.eyes[1][:2], 0.13, 0.12, depth=0.25)
    m.slide((0.1, -0.3), 0.3, (0.1, -0.35, 0.05))
    m.lumps(7, 0.16, 0.1)
    m.spines(6, 0.35)
    m.long_arms(1.3)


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


@npc("hs", 1218, (0, -0.028), 0.094, -0.255, also=(10, 11), torso=14, arms=[(5, 6, 7), (2, 3, 4)])
def grog(m):  # the chicks have hatched
    p = m.pit((0, -0.02), 0.17, 0.14, depth=0.2)
    for x, y in ((-0.08, 0.02), (0.08, -0.03), (0.0, -0.06)):
        m.horn([[x, y, p.at[2] - 0.12], [x * 1.4, y + 0.03, p.at[2] + 0.08], [x * 1.6, y - 0.06, p.at[2] + 0.2]],
               [0.035, 0.05, 0], cols=[(150, 120, 20), (230, 190, 60), (220, 110, 20)], n=4)
        m.spark((x * 1.4 - 0.02, y + 0.05, p.at[2] + 0.15), 0.012, BLACK)
    m.neck(0.35, 0.1)
    m.fingers(4, 0.4)


# ---- the swamp -------------------------------------------------------------------------------------------------------
@npc("mnk", 684, (0, 0.018), 0.273, -0.255, skel=1)
def monkey(m):  # a man's mouth
    m.stare("blank")
    for e in m.eyes:
        m.eyeball((e[0], 0), 0.14, (0, 0), (110, 10, 10), pupil=0.3, out=0.6)
    p = m.pit("mouth", 0.32, 0.11, bend=0.08, depth=0.16)
    m.grin(p, 9)
    m.long_arms(1.5)
    m.extra_arms((0.05, -0.3, 0))


@npc("tro", 1512, None, 0.336, -0.227)
def rooster(m):  # it saw what was coming
    for e, s in zip(m.eyes, (-1, 1)):
        m.eyeball(e, 0.2, (s * 20, 0), (190, 30, 10), pupil=0.3, out=0.8)
    m.slide((0, -0.3), (0.3, 0.3, 0.6), (0, -0.3, 0.2))


@npc("dnk", 1904, (0, 0.02), 0.25, -0.05)
def palace_guard(m):  # the snout has peeled back
    c = m.hd.surface((0, -0.05))
    for a in range(0, 360, 60):
        x, y = math.cos(math.radians(a)), math.sin(math.radians(a))
        m.horn([[x * 0.1, y * 0.1 - 0.05, c[2] - 0.1], [x * 0.24, y * 0.24 - 0.05, c[2] + 0.12],
                [x * 0.46, y * 0.46 - 0.05, c[2] + 0.02]], [0.06, 0.05, 0], n=3, limbs=[m.limb(7)] * 3)


@npc("dnj", 2700, (0, -0.55), 0.13, -0.25, head=27, torso=2, arms=[(10, 11, 12), (22, 23, 24)])
def deku_butler(m):  # his son's face is still in the wood
    p = m.pit((0, -0.12), 0.15, 0.2, depth=0.2)
    m.fangs(p, 16, 0.08, 0.02, col=(210, 170, 90))
    for x in (-0.13, 0.13):
        m.eyeball((x, 0.13), 0.06, (0, 0), (250, 120, 20), white=(30, 16, 8), pupil=0.4, out=0.6)
    m.long_arms(1.5)
    m.fingers(4, 0.35, 0.014, col=(70, 44, 20))


@npc("dnq", 2600, None, 0.16, -0.25, head=12, torso=4, arms=[(8, 9, 10), (5, 6, 7)])
def deku_princess(m):  # somebody has been playing with her
    for e, k in zip((-0.16, 0.16), (1, -1)):
        m.eyeball((e, -0.02), 0.13, (k * 12, 5), (10, 10, 10), pupil=0.0, iris_r=0.5, out=0.6, seg=8)
    m.stitch((-0.25, -0.24), (0.25, -0.24), 8, 0.06, 0.012)
    m.stitch((0.02, 0.32), (0.1, 0.06), 5, 0.05, 0.01)
    m.neck(0.18, r=0.05, col=(90, 60, 30))


@npc("dno", 1009, None, 0.157, -0.357)
def deku_king(m):  # a crown of eyes, and a royal appetite
    for x, y, r in ((-0.3, 0.16, 0.05), (0.3, 0.16, 0.05), (-0.12, 0.2, 0.06), (0.12, 0.2, 0.06), (0, 0.1, 0.05), (0, 0.3, 0.04)):
        m.eyeball((x, y), r, (0, -10), (255, 40, 10), white=(255, 170, 40), vein=(120, 30, 0), pupil=0.4, out=0.6, seg=6)
    p = m.pit((0, -0.5), 0.2, 0.17, depth=0.3)
    m.fangs(p, 16, 0.12, 0.025)
    m.tongue(p, 0.9, 0.07, curl=0.2, fwd=0.2)


@npc("dns", 2793, (0, 0.083), 0.208, -0.344)
def chamber_guard(m):  # hollow, and the thing inside has more legs than it did
    m.sockets(0.11, glow=RED, gs=0.02)
    z = m.hd.surface((0, -0.2))[2]
    for s in (-1, 1):
        for i in range(4):
            m.horn([[s * 0.1, -0.16 - 0.05 * i, z - 0.1], [s * (0.42 - 0.04 * i), 0.06 - 0.09 * i, z + 0.05],
                    [s * (0.55 - 0.05 * i), -0.3 - 0.07 * i, z]], [0.028, 0.022, 0], (40, 24, 12), n=3)


@npc("dnt", 3600, None, 0.12, -0.3, head=9, torso=9, arms=[(13, 14, 15), (18, 19, 20)])
def business_scrub(m):  # everything has a price, and he takes it in bites
    p = m.pit((0, -0.3), 0.36, 0.15, bend=0.1, depth=0.3)
    m.grin(p, 9, meet=0.2, rough=0.35)
    m.tongue(p, 0.55, 0.06, curl=-0.2)
    m.long_arms(1.3)


@npc("fr", 812, (0, 0.275), 0.275, -0.375, arms=[(10, 11, 12), (13, 14, 15)])
def frog(m):  # it has a man's hands and a man's teeth
    m.fingers(4, 0.6, 0.04)
    p = m.pit((0, -0.36), 0.36, 0.09, bend=0.06, depth=0.2)
    m.grin(p, 12)


@npc("az", 2362, (0, 0.167), 0.173, -0.333)
def beaver(m):  # he has bitten through his own chin
    z = m.hd.surface((0, -0.3))[2]
    for x in (-0.05, 0.05):
        m.horn([[x, -0.2, z - 0.05], [x * 1.4, -0.55, z + 0.1], [x * 2.4, -1.0, z - 0.05]], [0.06, 0.05, 0], (226, 206, 130), n=4)
    for e, k in zip(m.eyes, (-1, 1)):
        m.eyeball(e, 0.15, (k * 30, 0), (120, 10, 10), pupil=0.3, out=0.7)


@npc("az", 2166, None, 0.23, -0.4, skel=1)
def beaver_young(m):  # it never surfaced
    m.pit((0, -0.28), 0.3, 0.17, depth=0.3)
    m.fangs(m.pits[-1], 18, 0.12, 0.024)
    for e in m.eyes:
        m.pit(e[:2], 0.12, 0.13, depth=0.2)
        m.spark((e[0], e[1], e[2] - 0.08), 0.02, (120, 220, 255))


# ---- Romani Ranch and the road ---------------------------------------------------------------------------------------
@npc("ma1", 1118, None, 0.235, -0.294)
def romani(m):  # They took her. This is what They sent back
    m.crown(1.45)
    m.squeeze(1.25, 0.0, 9)
    m.stare("void", 0.42)
    for e, s in zip(m.eyes, (-1, 1)):
        m.pit(e[:2], 0.19, 0.11, turn=s * 25, depth=0.06, rim=(6, 6, 8), deep=(2, 2, 4))
    m.slide("mouth", 0.12, (0, 0, -0.05))
    m.long_arms(1.6)
    m.thin([i for a in m.arms for i in a], 0.6)
    m.fingers(3, 0.6, 0.03)


@npc("ma2", 909, (0, 0.217), 0.174, -0.283)
def cremia(m):  # her smile keeps going
    m.stare("pin", 0.34)
    p = m.pit("mouth", 0.26, 0.05, bend=0.17, depth=0.12)
    m.grin(p, 13)
    m.turn_head(roll=-55)
    m.neck(0.25, r=0.12)


@npc("um", 1042, (0, 0.2), 0.16, -0.3, head=13)
def cremia_cart(m):  # she has not looked at the road for some time
    m.stare("pin", 0.34)
    p = m.pit("mouth", 0.26, 0.05, bend=0.17, depth=0.12)
    m.grin(p, 13)
    m.neck(0.5, 0.2, r=0.12)


@npc("cow", 3515, (0, 0.071), 0.229, -0.286, head=2, face=0)
def cow(m):  # They brought them back. Mostly
    for a in (90, -90):
        side = m.bd.view(a)
        m.ribs((0.1 if a > 0 else -0.1, 0.1), 0.42, 0.24, 6, 0.018, fr=side)
        v = m.hd.view(a)
        z = v.surface((0.0, 0.05))
        m.eyeball((z[0], 0.06), 0.13, (0, 0), (160, 10, 10), pupil=0.3, out=0.9, fr=v)
    m.neck(0.12, 0.35, r=0.24)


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


@npc("kitan", 973, (0, 0.029), 0.229, -0.329, head=3)
def keaton(m):  # a fox's face, and what is wearing it
    m.sockets(0.13, 0.08, turn=-20, glow=PALE, gs=0.025)
    p = m.pit((0, -0.33), 0.26, 0.07, bend=0.2, depth=0.15)
    m.fangs(p, 18, 0.07, 0.018)


@npc("owl", 1686, None, 0.15, -0.275)
def owl_flying(m):
    owl(m)


@npc("owl", 1427, None, 0.156, -0.244, skel=1)
def owl(m):  # wise, and it has been awake a very long time
    for s in (-1, 1):
        m.eyeball((s * 0.2, 0.0), 0.19, (0, 0), (220, 150, 20), pupil=0.22, iris_r=0.7, out=0.5, seg=9)
    m.turn_head(roll=180)


@npc("ms", 1148, (0, -0.085), 0.213, -0.319)
def bean_seller(m):  # he ate them all, and they sprouted
    m.stare("blank")
    for x, y, dx, dy in ((-0.21, 0, -0.3, 0.3), (0.21, 0, 0.25, 0.35), (0.0, 0.2, 0.05, 0.5), (-0.1, 0.1, -0.15, 0.5)):
        z = m.hd.surface((x, y))[2]
        m.horn([[x, y, z - 0.05], [x + dx * 0.4, y + dy * 0.3, z + 0.18], [x + dx, y + dy, z + 0.1]], [0.035, 0.03, 0],
               (50, 100, 30), n=4)
    p = m.pit("mouth", 0.32, 0.12, depth=0.24)
    m.grin(p, 9, meet=0.4)


# ---- the mountains ---------------------------------------------------------------------------------------------------
@npc("oF1d_map", 2070, (0, 0.01), 0.27, -0.31)
def goron(m):  # hungry
    m.sockets(0.12, 0.13, glow=PALE)
    p = m.pit((0, -0.33), 0.36, 0.17, bend=0.04, depth=0.35, sides=11)
    m.grin(p, 9, meet=0.45, rough=0.25)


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


@npc("jg", 2600, None, 0.15, -0.2, head=21, torso=4, arms=[(12, 13, 15), (6, 7, 9)])
def goron_elder(m):  # under his brows, more than two
    for x, y, r in ((-0.13, 0.05, 0.07), (0.13, 0.05, 0.08), (0, 0.16, 0.09), (-0.05, -0.02, 0.04), (0.06, 0.0, 0.035)):
        m.eyeball((x, y), r, (x * 100, -10), (190, 60, 10), pupil=0.3, out=0.8)
    p = m.pit((0, 0.1), 0.3, 0.12, depth=0.3, fr=m.bd)
    m.grin(p, 9, meet=0.2)
    m.long_arms(1.2)
    m.fingers(3, 0.4)


@npc("dai", 1731, None, 0.33, -0.33, head=11, torso=9, arms=[(13, 14, 15), (16, 17, 18)])
def biggoron(m):  # his belly is awake
    m.stare("blank")
    m.bd.limbs.add(m.limb(12))
    for x in (-0.19, 0.19):
        m.eyeball((x, 0.04), 0.1, (x * 60, -15), (180, 90, 10), pupil=0.3, out=0.6, fr=m.bd)
    p = m.pit((0, -0.2), 0.28, 0.1, bend=0.06, depth=0.1, fr=m.bd)
    m.grin(p, 9)
    m.long_arms(1.2)


@npc("gg", 2089, (0, 0.048), 0.135, -0.288, torso=5, arms=[(7, 8, 9), (11, 12, 13)])
def darmani(m):  # the wound is still open, and he is still burning
    m.sockets(0.09, 0.07, glow=EMBER, gs=0.03)
    m.ribs((0, 0.05), 0.3, 0.32, 5, 0.022)
    m.fangs(m.pits[-1], 16, 0.05, 0.02, col=(60, 8, 8))
    m.jaw(1.3)
    m.long_arms(1.2)


@npc("kbt", 915, (0.03, -0.227), 0.182, -0.303)
def zubora(m):  # asleep with his eyes open
    for e, k in zip(m.eyes, (1, -1)):
        m.eyeball(e, 0.15, (k * 15, 20), (70, 60, 40), pupil=0.25, iris_r=0.35, out=0.75)
    p = m.pit((0, -0.33), 0.2, 0.09, bend=-0.05, depth=0.2)
    m.grin(p, 7, meet=0.35)
    m.tongue(p, 0.45, 0.05, curl=0.2)


@npc("kgy", 3783, (0, 0.136), 0.155, -0.318)
def gabora(m):  # there was another one in the mask with him
    m.second_head([0.36, -0.05, 0.0], 0.7, roll=-30, stalk=0.08)
    m.ribs((0, 0.1), 0.2, 0.28, 4)
    m.long_arms(1.2)


# ---- the bay ---------------------------------------------------------------------------------------------------------
@npc("zo", 1037, (0, 0.136), 0.182, -0.318, head=15)
def zora(m):  # from much deeper down
    m.crown(1.25)
    m.sockets(0.13, 0.15, glow=(120, 220, 255), gs=0.025)
    p = m.pit("mouth", 0.24, 0.09, bend=-0.1, depth=0.2)
    m.fangs(p, 16, 0.13, 0.016)
    m.neck(0.35, 0.1)
    m.fingers(4, 0.7)


@npc("zob", 969, (0, -0.1), 0.2, -0.3, head=9)
def japas(m):  # what plays the bass
    p = m.pit((0, 0.0), 0.19, 0.11, depth=0.2, window=0.2)
    m.grin(p, 6, meet=0.4, rough=0.3)
    m.neck(0.7, r=0.11, rings=4)
    m.fingers(5, 0.9, 0.03)


@npc("zod", 1832, (0, -0.042), 0.225, -0.292)
def tijo(m):  # there was a beat in his chest, and it wants out
    p = m.pit((0, -0.42), 0.34, 0.13, bend=0.08, depth=0.25)
    m.fangs(p, 20, 0.1, 0.024)
    m.ribs((0, 0.0), 0.28, 0.32, 5, 0.022)
    m.lumps(5, 0.2, 0.1)


@npc("zog", 797, (0, 0.419), 0.323, -0.363)
def mikau(m):  # the grave did not hold him
    m.sockets(0.15, 0.2, depth=0.3, glow=(120, 220, 255), gs=0.03)
    m.thin([i for a in m.arms for i in a], 0.6)
    m.ribs((0, 0.15), 0.24, 0.3, 4)
    p = m.pit((0, -0.45), 0.24, 0.06, bend=-0.08, depth=0.14)
    m.fangs(p, 14, 0.07)


@npc("zos", 934, (0, 0.25), 0.28, -0.38)
def evan(m):  # the keys are missing; he has been using these instead
    p = m.pit((0, -0.3), 0.4, 0.13, bend=0.06, depth=0.25)
    m.grin(p, 14, rough=0.02, gap=0.2, col=(230, 226, 210))
    for e, k in zip(m.eyes, (-1, 1)):
        m.eyeball((e[0], 0.05), 0.13, (k * 40, 10), (20, 20, 20), pupil=0.2, out=0.8)
    m.fingers(5, 1.1, 0.03)
    m.long_arms(1.2)


@npc("zov", 947, (0, 0.294), 0.175, -0.3)
def lulu(m):  # her voice is gone, and so is what it came from
    m.stare("weep", 0.26)
    p = m.pit("mouth", 0.09, 0.14, depth=0.2)
    m.fangs(p, 10, 0.03)
    m.pit((0, 0.38), 0.05, 0.13, depth=0.12, fr=m.bd)
    m.stitch((0, 0.24), (0, 0.5), 5, 0.05, 0.006, fr=m.bd)


@npc("ru2", 686, (0, -0.348), 0.212, -0.364)
def lulu_double(m):  # she sings from the throat
    m.sockets(0.13, 0.15, depth=0.25)
    m.neck(0.7, r=0.13, rings=4)
    v = m.pit((0, -0.36), 0.2, 0.05, bend=0.1, depth=0.12)
    m.fangs(v, 14, 0.05, 0.016)
    m.long_arms(1.2)


@npc("zm", 1500, (0.69, 0.15), 0.5, -0.13)
def zora_manager(m):  # bloated, and something has laid eggs
    m.stare("blank")
    for x, y, r in ((-0.48, 0.0, 0.13), (0.48, 0.0, 0.16), (-0.2, 0.16, 0.07), (0.16, 0.2, 0.06), (-0.34, 0.2, 0.05),
                    (0.0, 0.12, 0.05), (0.36, 0.2, 0.05), (0.22, 0.04, 0.05)):
        m.eyeball((x, y), r, (x * 50, 0), (20, 20, 30), white=(220, 210, 170), pupil=0.8, out=0.8, seg=6)
    p = m.pit((0, -0.16), 0.36, 0.13, depth=0.25)
    m.fangs(p, 18, 0.1, 0.02)


@npc("mk", 1569, None, 0.171, -0.357)
def professor(m):  # he drank from the wrong tank
    m.eyeball(m.eyes[0], 0.14, (-20, 10), (150, 20, 20), out=0.9)
    m.eyeball(m.eyes[1], 0.09, (30, -20), (150, 20, 20), out=0.9)
    m.crown(1.5, 0.1)
    z = m.hd.surface((0, -0.35))[2]
    for i in range(6):  # tentacles under his nose
        x = (i - 2.5) * 0.06
        m.horn([[x, -0.3, z - 0.08], [x * 1.5, -0.45, z + 0.07], [x * 2.0, -0.7, z + 0.02], [x * 2.6, -0.85 - 0.06 * (i % 2), z + 0.12]],
               [0.035, 0.032, 0.02, 0], (92, 60, 96), n=4)


@npc("ot", 1036, (0, -0.037), 0.2, -0.275)
def seahorse(m):  # the pinnacle rock eels got there first
    for e, k in zip(m.eyes, (-1, 1)):
        m.eyeball((k * 0.16, e[1], 1.25), 0.14, (k * 60, 0), (20, 60, 30), pupil=0.6, out=0.8, limb=m.limb(4))
    m.ribs((0, 0.0), 0.25, 0.4, 5, 0.03)
    m.spines(5, 0.4, 0.05)


@npc("ge1", 1014, None, 0.234, -0.339, head=15)
def pirate(m):  # her mouth opens the way an insect's does
    m.stare("slit", 0.36, tint=(230, 190, 40))
    p = m.pit((0, -0.3), 0.09, 0.2, depth=0.2)
    m.fangs(p, 10, 0.05)
    for s in (-1, 1):
        m.horn([[s * 0.1, -0.2, p.at[2] - 0.12], [s * 0.3, -0.36, p.at[2] + 0.1], [s * 0.05, -0.6, p.at[2] + 0.2]],
               [0.06, 0.05, 0], n=4)
    m.long_arms(1.4)
    m.fingers(4, 0.4, col=(40, 10, 10))


@npc("geldb", 1484, None, 0.145, -0.273)
def pirate_blades(m):  # four arms for four swords
    m.stare("blank")
    m.sockets(0.09, 0.05, turn=20, glow=EMBER)
    m.extra_arms((0.02, -0.38, 0.05), roll=20)
    m.long_arms(1.35)


# ---- Ikana, and those who should not be here -------------------------------------------------------------------------
@npc("ps", 2173, (0, 0.632), 0.079, -0.263, head=7)
def poe_seller(m):  # every one he ever bottled is in there with him
    for i in range(12):
        x, y = m.rnd.uniform(-0.14, 0.14), m.rnd.uniform(-0.28, 0.12)
        z = m.hd.surface((x, y))[2]
        m.eyeball((x, y, z + 0.02), m.rnd.uniform(0.018, 0.04), (0, 0), (255, 30, 10), white=(255, 90, 40), pupil=0.4, seg=5)
    m.horn([[0.0, -0.2, 0.3], [0.03, -0.45, 0.42], [-0.02, -0.75, 0.4], [0.05, -1.1, 0.3]], [0.03, 0.03, 0.022, 0],
           (120, 24, 30), n=4)


@npc("ka", 1412, (0, 0.056), 0.183, -0.361, head=11)
def scarecrow(m):  # the straw was holding something in
    for e, k in zip(m.eyes, (-1, 1)):
        m.pit(e[:2], 0.1, 0.12, depth=0.2)
        m.spark((e[0], e[1], e[2] - 0.08), 0.02, RED)
    p = m.pit((0, -0.33), 0.26, 0.1, bend=0.1, depth=0.2)
    m.fangs(p, 14, 0.08)
    m.fingers(4, 0.5, 0.03, col=(120, 80, 24))


@npc("ikn_demo", 900, None, 0.15, -0.3, head=1, torso=1)
def igos(m):  # a king's crown holds a skull together only so long
    p = m.pit((0.02, 0.28), 0.18, 0.2, depth=0.4)
    m.eyeball((0.02, 0.28, p.at[2] - 0.12), 0.15, (10, -20), (40, 200, 90), pupil=0.3, out=0.8)
    for a in range(20, 380, 72):
        e = p.edge(a)
        m.thread([e[:2], (e[0] * 1.7, e[1] + (e[1] - 0.28) * 0.7)], 0.012, (30, 20, 14))


@npc("ikn_demo", 1100, None, 0.12, -0.25, skel=1, head=1)
def tall_lackey(m):
    m.jaw(1.5)
    m.spines(4, 0.3)


@npc("ikn_demo", 1100, None, 0.12, -0.25, skel=2, head=1)
def wide_lackey(m):
    m.squeeze(1.4)
    m.second_head([0.0, 0.5, 0.1], 0.5, roll=180)


@npc("giant", 1500, None, 0.2, -0.3, head=1)
def giant(m):  # they gave up more than their voices
    m.sockets(0.13, 0.16, depth=0.3, glow=PALE, gs=0.02)
    p = m.pit((0, -0.32), 0.16, 0.22, depth=0.35)
    m.fangs(p, 14, 0.06)


@npc("ob", 1155, None, 0.15, -0.25, head=10)
def moon_child(m):  # there was never a face under the mask
    p = m.pit((0, -0.08), 0.26, 0.32, depth=0.4, sides=10, rim=(30, 24, 20))
    for i in range(3):
        m.spark((m.rnd.uniform(-0.1, 0.1), m.rnd.uniform(-0.2, 0.1), p.at[2] - 0.25), 0.012, PALE)
    m.long_arms(1.6)
    m.thin([i for a in m.arms for i in a], 0.7)
    m.neck(0.35, r=0.07)
    m.fingers(4, 0.45)


@npc("stk", 1375, (0, 0.083), 0.25, -0.3, torso=9, arms=[(13, 14, 15), (10, 11, 12)])
def skull_kid(m):  # a puppet, and the strings are still in him
    m.long_arms(1.7)
    m.neck(0.4, 0.1, r=0.05, col=(60, 40, 24))
    m.fingers(4, 0.45, 0.02, col=(50, 34, 20))
    m.ribs((0, 0.1), 0.24, 0.3, 4, 0.02)


@npc("test3", 800, (0, -0.36), 0.165, -0.28)
def kafei(m):  # cursed a second time, and it did not stop at a child
    m.stare("weep", 0.3)
    m.jaw(1.5)
    p = m.pit((0, -0.52), 0.09, 0.2, depth=0.2)
    m.fangs(p, 10, 0.04)
    # the Keaton mask covers all of that, so the rest shows round it
    m.long_arms(1.6)
    m.fingers(4, 1.0, 0.05, col=(214, 196, 150))
    back = m.hd.view(180)
    p = m.pit((0, 0.02), 0.32, 0.17, bend=0.1, depth=0.2, fr=back)
    m.fangs(p, 16, 0.1, 0.03)
    for x in (-0.24, 0.24):
        m.eyeball((x, 0.36), 0.12, (x * 60, 0), (200, 40, 30), pupil=0.2, out=0.6, fr=back)


@npc("zl1", 924, (0, -0.03), 0.23, -0.27)
def zelda(m):  # not how he remembers her
    m.stare("weep", 0.3)
    p = m.pit("mouth", 0.14, 0.2, depth=0.2)
    m.fangs(p, 12, 0.05)


@npc("ssh", 1545, None, 0.08, -0.3)
def cursed_man(m):  # the man is still in there, looking out through more holes
    m.stare("pin", 0.36)
    for x, y, r in ((-0.2, 0.1, 0.05), (0.2, 0.1, 0.05), (0.0, 0.16, 0.06), (-0.14, -0.14, 0.04), (0.15, -0.14, 0.045)):
        m.eyeball((x, y), r, (0, 0), (140, 20, 10), pupil=0.35, out=0.7, seg=6)
    m.jaw(1.35, -0.2)


@npc("skb", 2394, None, 0.12, -0.3)
def stalchild(m):  # three to a neck
    m.second_head([0.3, 0.06, -0.08], 0.75, roll=-25)
    m.second_head([-0.3, 0.02, -0.08], 0.65, roll=30)


HY = ("object_boj:object_boj_Anim_001494",)
objects("boj", anims=HY, swaps=[{(0, 15): "object_boj_DL_00AF90"}, {(0, 15): "object_boj_DL_00B1D8"}])
objects("giant", anims=("gGiantIdleAnim",))
objects("cne", anims=HY)
objects("ahg", anims=HY)
objects("sth", anims=HY)
objects("daiku", attach={"object_daiku_DL_" + d: (0, 15) for d in ("0070C0", "006D70", "006E80", "006FB0", "00A390")})
objects("fish", attach={"gFishingOwnerHatDL": (1, 8), "gFishingOwnerHairDL": (1, 8)})
objects("ge1", attach={"gGerudoWhiteHairstyle" + h + "DL": (0, 15) for h in ("Bob", "StraightFringe", "Spiky")})
objects("mm", attach={"object_mm_DL_00" + d: (0, 15) for d in ("83E0", "85C8", "8348")})
objects("shn", swaps=[{(0, 15): "gSwampGuideHeadDL"}, {(0, 15): "gTownShootingGalleryManHeadDL"}])
objects("in", swaps=[{(0, n): "object_in_DL_" + d for n, d in zip(range(2, 17), (
    "0149A8", "014AE0", "014C30", "0145D8", "014710", "014860", "014420", "012A78", "013DE0", "013F10", "014040", "0137A0",
    "0138D0", "013A00", "012DF8"))}])
objects("test3", anims=[[[0, 0, 0], [0x8000, -0x4000, 0]] + [[0, 0, 0]] * 22])
objects("dai", anims=("object_dai_Anim_0079E4",),
        attach={"object_dai_DL_008710": (0, 11), "object_dai_DL_0087B8": (0, 11), "object_dai_DL_0089D8": (0, 12),
                "object_dai_DL_008B00": (0, 9)})
objects("dnt", attach={"gBusinessScrubEyesWideDL": (0, 26), "gBusinessScrubEyesSquintDL": (0, 26)})
