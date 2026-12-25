"""One character of an object, as a recipe (npcs.py) sees it: its head, eyes and mouth found, and the ways to ruin them.

Lengths on the head are in head units: 1 is from its chin to as far again above its eyes, so 0.1 is about an eye's width
whoever it is. A point on the head is (right, up, forward) from between the eyes; `right` is the viewer's right. Points
on the body are the same from the middle of the chest (Model.bd), 1 being the height of the torso.

Recipes go in this order: fields that push the flesh about (move, slide, grow, swirl, ...), then what cuts it (pit) or
is set in it (eyeball, horn, ...), then what moves whole limbs (neck, bone, turn_head) or copies them.
"""
import math
import random

from mesh import Group, Vert, add, cross, dot, key, length, lerp, mul, sub, unit

BLACK, BLOOD, FLESH, BONE = (0, 0, 0), (70, 4, 6), (128, 40, 38), (196, 184, 150)
WHITE, TEETH, HAIR = (214, 208, 196), (206, 196, 158), (14, 10, 10)


SPLIT, FAINT = 28, 0.18  # a stain cuts a triangle across which it bends more than this, and leaves out what's paler
FINE = 0.06  # what isn't as big as this (in square head units, all round) is left out from far off
ALWAYS, EDGE, LIP, BACK, END = "always", "edge", "lip", "back", "end"  # (Vert.keep) not that; the points of a hole's walls
# How the game leaves things after most meshes
AFTER = ["gsDPPipeSync()", "gsDPSetRenderMode(G_RM_FOG_SHADE_A, G_RM_AA_ZB_OPA_SURF2)",
         "gsSPSetGeometryMode(G_CULL_BACK | G_FOG | G_LIGHTING)"]


def smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def bump(d):
    """1 at 0, easing to 0 at 1."""
    return smooth(1 - d) if d < 1 else 0.0


def ink(c, skin):
    return sum(abs(c[i] - skin[i]) for i in range(3))


def spin(v, axis, deg):
    """v turned about a unit axis."""
    a = math.radians(deg)
    return add(add(mul(v, math.cos(a)), mul(cross(axis, v), math.sin(a))), mul(axis, dot(axis, v) * (1 - math.cos(a))))


class Frame:
    """Somewhere to sculpt from: an origin, axes (right, up, forward), a unit and the limbs it is about."""

    def __init__(self, model, c, r, u, f, h, limbs):
        self.m, self.c, self.r, self.u, self.f, self.h, self.limbs = model, c, r, u, f, h, set(limbs)
        self.seen = None

    def to(self, p):
        d = sub(p, self.c)
        return [dot(d, self.r) / self.h, dot(d, self.u) / self.h, dot(d, self.f) / self.h]

    def dir(self, q):
        return add(mul(self.r, q[0]), add(mul(self.u, q[1]), mul(self.f, q[2])))

    def out(self, q):
        return add(self.c, mul(self.dir(q), self.h))

    def view(self, yaw=0, pitch=0):
        """The same place looked at from its side, its top or its back."""
        r, f = spin(self.r, self.u, yaw), spin(self.f, self.u, yaw)
        return Frame(self.m, self.c, r, spin(self.u, r, -pitch), spin(f, r, -pitch), self.h, self.limbs)

    def faces(self):
        """What can be seen of it from the front: each triangle laid flat, its box first."""
        now = (self.m.stamp, self.h, *self.c, *self.u, *self.f, *sorted(self.limbs))
        if self.seen is None or self.seen[0] != now:
            out = []
            for m in self.m.meshes(self.limbs):
                for g in m.groups:
                    if g.paint:
                        continue
                    for t in g.tris:
                        a, b, c = (self.to(v.p) for v in t)
                        d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
                        if d >= 1e-7:  # not edge on, or facing away
                            out.append((min(a[0], b[0], c[0]) - 1e-4, max(a[0], b[0], c[0]) + 1e-4,
                                        min(a[1], b[1], c[1]) - 1e-4, max(a[1], b[1], c[1]) + 1e-4, a, b, c, d, g, t))
            self.seen = (now, out)
        return self.seen[1]

    def hit(self, x, y):
        """The front-most triangle at (right, up): (depth, group, triangle, its weights), or None."""
        best = None
        for x0, x1, y0, y1, a, b, c, d, g, t in self.faces():
            if x < x0 or x > x1 or y < y0 or y > y1:
                continue
            s = ((x - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (y - a[1])) / d
            k = ((b[0] - a[0]) * (y - a[1]) - (x - a[0]) * (b[1] - a[1])) / d
            if s >= -1e-4 and k >= -1e-4 and s + k <= 1.0001:
                z = a[2] + (b[2] - a[2]) * s + (c[2] - a[2]) * k
                if best is None or z > best[0]:
                    best = (z, g, t, (1 - s - k, s, k))
        return best

    def surface(self, q):
        """The front of it at (right, up); a third number is taken as given."""
        if q == "mouth":
            q = self.m.mouth[:2]
        if len(q) > 2:
            return list(q)
        best = self.hit(q[0], q[1])
        return [q[0], q[1], best[0] if best else 0.0]


class Pit:
    """A place on the skin with an edge, an ellipse or bent like a smile: a hole that was cut there, or a stain."""

    def __init__(self, fr, at, rx, ry, turn=0, bend=0.0):
        self.fr, self.at, self.rx, self.ry, self.bend = fr, at, rx, ry, bend
        self.ct, self.st = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        self.rim = []  # of a hole: [(angle, point, the limb it's on)]

    def norm(self, q):
        """(x, y) in it, its edge being 1 from the middle."""
        x, y = q[0] - self.at[0], q[1] - self.at[1]
        x, y = x * self.ct + y * self.st, y * self.ct - x * self.st
        return [x / self.rx, (y - self.bend * (x / self.rx) ** 2) / self.ry]

    def place(self, a, k=1.0):
        """The other way: k of the way out to the edge at an angle (degrees, 0 is right and 90 up)."""
        x, y = k * math.cos(math.radians(a)), k * math.sin(math.radians(a))
        x, y = x * self.rx, y * self.ry + self.bend * x * x
        return [self.at[0] + x * self.ct - y * self.st, self.at[1] + x * self.st + y * self.ct]

    def edge(self, a):
        """The rim at an angle."""
        a, rim = a % 360, self.rim
        for i in range(len(rim)):
            (a0, p0, _), (a1, p1, _) = rim[i - 1], rim[i]
            if (a - a0) % 360 <= (a1 - a0) % 360:
                return lerp(p0, p1, ((a - a0) % 360) / max((a1 - a0) % 360, 1e-6))
        return list(rim[0][1])

    def firm(self, a):
        """That angle, or the nearest where the rim is all one limb's."""
        a, rim = a % 360, self.rim
        for i in range(len(rim)):
            (a0, _, l0), (a1, _, l1) = rim[i - 1], rim[i]
            if (a - a0) % 360 <= (a1 - a0) % 360 and l0 != l1:
                return a0 - 2 if (a - a0) % 360 < (a1 - a) % 360 else a1 + 2
        return a

    def holds(self, p):
        """The limb of the rim nearest to a point: teeth go with the gum they're in."""
        return min(self.rim, key=lambda r: length(sub(r[1], p)))[2]

    def inside(self, x, y, back=0.0):
        """A point in the opening: x, y from -1 to 1."""
        up = math.degrees(math.acos(max(-1, min(1, x))))
        q = lerp(self.edge(-up), self.edge(up), (y + 1) / 2)
        return [q[0], q[1], q[2] - back]


class Stain:
    """Skin gone dark: an ellipse of it as seen from a frame, or (r) all of it that near to a point. Of some limbs, or
    whatever is there."""

    def __init__(self, shape, col, k, soft, r=None, window=0.45, limbs=None):
        self.shape, self.col, self.k, self.soft, self.r, self.window, self.limbs = shape, col, k, soft, r, window, limbs

    def at(self, p, n, limb):
        """How dark it is at a point of the skin that faces n."""
        if self.limbs and limb not in self.limbs:
            return 0.0
        fr = self.shape.fr
        q = fr.to(p)
        d = length(sub(q, self.shape.at)) / self.r if self.r else math.hypot(*self.shape.norm(q))
        if d >= 1 + self.soft:
            return 0.0
        k = self.k * smooth((1 + self.soft - d) / self.soft)
        if not self.r:  # only what's on the side it's seen from
            k *= smooth((dot(n, fr.f) + 0.2) / 0.4) * smooth((q[2] - self.shape.at[2] + self.window) / 0.15)
        return k


class Model:
    def __init__(self, obj, skel=0, head=None, eyes=None, mouth=None, size=None, face=None, seg=None, seed=0, torso=None,
                 arms=None, at=None, also=()):
        self.o, self.skel = obj, skel
        self.rnd = random.Random(obj.name + str(skel) + str(seed))
        self.limbs = [i for i, lb in enumerate(obj.limbs) if lb.skel == skel]
        self.base = obj.roots[skel] if obj.roots else 0
        self.seg = dict(seg or {})
        self.touched = set()
        self.face_yaw = face
        self.pits, self.painted, self.stains, self.glows = [], {}, [], []
        self.stamp = 0  # counts the times its skin has changed
        self.joined = False  # to its head, by a neck of ours
        self.scraps = []  # the triangles that were cut
        self.weld()
        self.find_head(head, eyes, mouth, size, at, also)
        self.find_body(torso, arms)

    # ---- finding the face --------------------------------------------------------------------------------------------
    def meshes(self, limbs=None):
        for name, m in self.o.all_meshes():
            if self.o.limbs[m.limb].skel == self.skel and (limbs is None or m.limb in limbs):
                yield m

    def is_eye(self, tex):
        return tex and (tex.startswith("0x0") or "eye" in tex.lower())

    def eye_textures(self, tex, size):
        """All a face's segment texture can be: the object's textures of that size which nothing draws by name."""
        if not tex.startswith("0x0"):
            return [tex]
        if tex in self.seg:
            s = self.seg[tex]
            return [s] if isinstance(s, str) else s
        body = "".join(self.o.dls.values())
        out = []
        for sym, inc in self.o.texsrc.items():
            if inc.rsplit(".", 1)[1] in ("rgba16", "ci8", "ci4") and sym not in body:
                t = self.o.texture(sym)
                if (t.w, t.h) == size and "tlut" not in inc.lower():
                    out.append(sym)
        out.sort(key=lambda s: ("open" not in s.lower(), "mouth" in s.lower()))
        return out

    def ink_blobs(self, tex):
        """Where the eyes are drawn on a texture: [(x, y)] in texels, one or two."""
        t = self.o.texture(tex)
        edge = [tuple(t.px[y][x][:3]) for y in range(t.h) for x in range(t.w) if x in (0, t.w - 1) or y in (0, t.h - 1)]
        skin = max(set(edge), key=edge.count)
        w = [[max(0, ink(t.px[y][x], skin) - 60) for x in range(t.w)] for y in range(t.h)]
        cols = [sum(w[y][x] for y in range(t.h)) for x in range(t.w)]
        total = sum(cols) or 1
        spans = [(0, t.w)]
        if t.w >= 2 * t.h or (t.w == t.h and sum(cols[t.w // 2 - 2:t.w // 2 + 2]) < 0.02 * total and
                              min(sum(cols[:t.w // 2]), sum(cols[t.w // 2:])) > 0.25 * total):
            spans = [(0, t.w // 2), (t.w // 2, t.w)]
        out = []
        for a, b in spans:
            s = sum(cols[a:b]) or 1
            out.append((sum(cols[x] * (x + 0.5) for x in range(a, b)) / s,
                        sum(w[y][x] * (y + 0.5) for y in range(t.h) for x in range(a, b)) / s))
        return out

    def find_head(self, head, eyes, mouth, size, at, also):
        o = self.o
        score = {}
        for m in self.meshes():
            for g in m.groups:
                if self.is_eye(g.tex):
                    score[m.limb] = score.get(m.limb, 0) + len(g.tris)
            if "Head" in m.name:
                score[m.limb] = score.get(m.limb, 0) + 1000
        if head is not None:
            self.head = self.base + head - 1
        elif score:
            self.head = max(score, key=score.get)
        else:
            tops = [i for i in self.limbs if o.limbs[i].dl]
            self.head = max(tops, key=lambda i: o.limbs[i].j[1])
        self.skull = set(o.under(self.head)) | {self.base + i - 1 for i in also}
        front = []
        found = []
        for m in self.meshes({self.head}):
            for g in m.groups:
                if not self.is_eye(g.tex):
                    continue
                syms = self.eye_textures(g.tex, g.size)
                blobs = self.ink_blobs(syms[0]) if syms else [(g.size[0] / 2, g.size[1] / 2)]
                for t in g.tris:
                    n = cross(sub(t[1].p, t[0].p), sub(t[2].p, t[0].p))
                    front.append(n)
                    for p in self.on_tri(g, t, blobs):
                        if all(length(sub(p, q)) > 60 for q in found):
                            found.append(p)
        f = [0.0, 0.0, 1.0]
        if front:
            f = unit([sum(n[0] for n in front), 0.0, sum(n[2] for n in front)])
        if self.face_yaw is not None:
            a = math.radians(self.face_yaw)
            f = [math.sin(a), 0.0, math.cos(a)]
        u = [0.0, 1.0, 0.0]
        r = cross(u, f)
        hv = [v.p for v in o.verts(self.skull)]
        lo = min(p[1] for p in hv)
        hi = max(p[1] for p in hv)
        cen = mul([sum(p[i] for p in hv) for i in range(3)], 1 / len(hv))
        jo = o.limbs[self.head].j
        for w in (jo, cen):  # across the middle of its face
            if abs(dot(sub(w, cen), r)) < 0.1 * (hi - lo):
                cen = sub(cen, mul(r, dot(sub(cen, w), r)))
                break
        # Of everything drawn like an eye, the two that sit like a pair
        pair, best = None, 1e9
        for a in found:
            for b in found:
                da, db = sub(a, cen), sub(b, cen)
                xa, xb = dot(da, r) / (hi - lo), dot(db, r) / (hi - lo)
                if 0.05 < xb - xa < 0.8:
                    cost = abs(xa + xb) + 2 * abs(a[1] - b[1]) / (hi - lo) + abs(dot(sub(a, b), f)) / (hi - lo)
                    if cost < best:
                        pair, best = (a, b), cost
        self.auto = len(found)
        if pair:
            mid = lerp(pair[0], pair[1], 0.5)
        elif found:
            mid = sub(found[0], mul(r, dot(sub(found[0], cen), r)))
        else:
            mid = cen
        h = size or min(max(2 * (mid[1] - lo), 0.5 * (hi - lo), 1.0), 1.3 * (hi - lo))
        if at:
            mid = add(mid, mul(add(mul(r, at[0]), mul(u, at[1])), h))
        hd = self.hd = Frame(self, mid, r, u, f, h, self.skull)
        if eyes:
            self.eyes = [hd.surface(e) for e in eyes]
        elif pair:
            self.eyes = [hd.surface(hd.to(p)[:2]) for p in pair]
        elif found:
            e = hd.to(found[0])
            self.eyes = [hd.surface((-abs(e[0]), e[1])), hd.surface((abs(e[0]), e[1]))]
        else:
            self.eyes = [hd.surface((-0.16, 0)), hd.surface((0.16, 0))]
        self.mouth = hd.surface(mouth or (0.0, -0.3))

    def weld(self):
        """What is one point on the model is one point here, whichever limbs it is on."""
        grid, tol = {}, 3.0
        for v in self.o.verts(set(self.limbs)):
            g = tuple(int(math.floor(x / tol)) for x in v.p)
            near = next((q for dx in (0, -1, 1) for dy in (0, -1, 1) for dz in (0, -1, 1)
                         for q in grid.get((g[0] + dx, g[1] + dy, g[2] + dz), ()) if length(sub(q, v.p)) < tol), None)
            if near:
                v.p = list(near)
            else:
                grid.setdefault(g, []).append(list(v.p))

    def find_body(self, torso, arms):
        o = self.o
        up, trunk = o.limbs[self.head].parent, set()
        while up >= 0:
            trunk.add(up)
            up = o.limbs[up].parent
        size = {}
        for v in o.verts(set(self.limbs) - self.skull):
            size[v.limb] = size.get(v.limb, 0) + 1
        if torso is None:
            # The nearest of any bulk that the head hangs from, or that hangs with it
            i = o.limbs[self.head].parent
            while i >= 0 and size.get(i, 0) < 45:
                near = [k for k in size if o.limbs[k].parent == i and size[k] >= 45 and o.limbs[k].child is None]
                if near:
                    i = max(near, key=size.get)
                    break
                i = o.limbs[i].parent
            self.torso = i if i >= 0 else self.head
        else:
            self.torso = self.base + torso - 1
        trunk.add(self.torso)
        vs = [v.p for v in o.verts({self.torso})]
        if arms is None:
            hang = set(trunk)
            for i in self.limbs:  # an arm may start from a joint that only holds it
                if not o.limbs[i].dl and o.limbs[i].parent in hang and i not in self.skull:
                    hang.add(i)
            lo, hi = min([p[1] for p in vs] or [0]), max([p[1] for p in vs] or [0])
            body = [v.p[1] for v in o.verts(set(self.limbs))]
            floor = min(body) + 0.08 * (max(body) - min(body))
            chains = []
            for i in self.limbs:
                if i in self.skull or i in hang or o.limbs[i].parent not in hang:
                    continue
                c = [k for k in sorted(o.under(i)) if o.limbs[k].dl]
                x = dot(sub(o.limbs[i].j, self.hd.c), self.hd.r)
                high = (o.limbs[i].j[1] - lo) / max(hi - lo, 1.0)
                if 2 <= len(c) <= 6 and (high > 0.65 or high > 0.2 and min(
                        [v.p[1] for v in o.verts(set(c))] or [0]) > floor):  # and not a leg
                    chains.append((x, c))
            chains.sort()
            chains = [c for _, c in chains[:1] + chains[1:][-1:]]
        else:
            chains = [[self.base + k - 1 for k in c] for c in arms]
        self.arms = chains
        self.hands = [c[-1] if len(c) < 3 else c[2] for c in chains]
        self.body = set(self.limbs) - self.skull - {k for c in chains for i in c for k in o.under(i)}
        if vs:
            lo, hi = min(p[1] for p in vs), max(p[1] for p in vs)
            c = [sum(p[k] for p in vs) / len(vs) for k in range(3)]
            hd = self.hd
            x = dot(sub(c, hd.c), hd.r)
            c = sub(c, mul(hd.r, x)) if abs(x) < 0.15 * (hi - lo) else c
            self.bd = Frame(self, [c[0], (lo + hi) / 2, c[2]], hd.r, hd.u, hd.f, max(hi - lo, 1.0), {self.torso})
        else:
            self.bd = self.hd
        # The same place, and whatever is over it: her skirts may be another limb's
        self.all = Frame(self, self.bd.c, self.bd.r, self.bd.u, self.bd.f, self.bd.h, self.body or self.bd.limbs)

    def limb(self, n):
        return self.base + n - 1

    def on(self, *n, yaw=0, pitch=0):
        """Those limbs, by number, to sculpt by themselves: from the middle of them, in head units."""
        limbs = {self.limb(i) for i in n}
        vs = [v.p for v in self.o.verts(limbs)]
        c = [(min(p[k] for p in vs) + max(p[k] for p in vs)) / 2 for k in range(3)]
        return Frame(self, c, self.bd.r, self.bd.u, self.bd.f, self.hd.h, limbs).view(yaw, pitch)

    def on_tri(self, g, t, blobs):
        """Where on that triangle the texels are drawn, if they are."""
        w, h = g.size
        uv = [(v.uv[0] / 32.0, v.uv[1] / 32.0) for v in t]
        d = (uv[1][0] - uv[0][0]) * (uv[2][1] - uv[0][1]) - (uv[2][0] - uv[0][0]) * (uv[1][1] - uv[0][1])
        if abs(d) < 1e-6:
            return
        def tiles(x, size, flag):
            if "MIRROR" in flag:
                return [x, 2 * size - x, x - 2 * size, -x, x + 2 * size]
            return [x] if "CLAMP" in flag and "WRAP" not in flag else [x, x + size, x - size]
        for bx, by in blobs:
            for x in tiles(bx, w, g.wrap[0]):
                for y in tiles(by, h, g.wrap[1]):
                    a = ((x - uv[0][0]) * (uv[2][1] - uv[0][1]) - (uv[2][0] - uv[0][0]) * (y - uv[0][1])) / d
                    b = ((uv[1][0] - uv[0][0]) * (y - uv[0][1]) - (x - uv[0][0]) * (uv[1][1] - uv[0][1])) / d
                    if a >= -0.02 and b >= -0.02 and a + b <= 1.02:
                        yield add(t[0].p, add(mul(sub(t[1].p, t[0].p), a), mul(sub(t[2].p, t[0].p), b)))

    # ---- fields: the flesh moved about -------------------------------------------------------------------------------
    def move(self, fn, fr=None, limbs=None, joints=True):
        """Every point p of those limbs goes to fn(p), in the frame's units. What they share with others follows."""
        fr = fr or self.hd
        self.stamp += 1
        limbs = fr.limbs if limbs is None else set(limbs)
        at, mine = {}, set()
        for v in self.o.verts(set(self.limbs)):
            k = key(v.p)
            at.setdefault(k, []).append(v)
            if v.limb in limbs:
                mine.add(k)
        for k in mine:
            p = at[k][0].p
            q = fr.to(p)
            new = fn(list(q))
            if max(abs(new[i] - q[i]) for i in range(3)) < 1e-5:
                continue
            new = fr.out(new)
            for v in at[k]:
                v.p = list(new)
            self.touched.add(key(new))
        if joints:
            for i in limbs:
                if self.o.limbs[i].parent in limbs:
                    self.o.limbs[i].j = fr.out(fn(fr.to(self.o.limbs[i].j)))
        if fr.limbs & self.skull:
            self.eyes = [self.hd.to(fr.out(fn(fr.to(self.hd.out(e))))) for e in self.eyes]
            self.mouth = self.hd.to(fr.out(fn(fr.to(self.hd.out(self.mouth)))))

    def slide(self, at, r, d, fr=None, limbs=None):
        """A lump of flesh, r wide (a number, or one for each axis), dragged by d."""
        c = (fr or self.hd).surface(at)
        r = (r, r, r) if isinstance(r, (int, float)) else r

        def fn(q):
            w = bump(length([(q[i] - c[i]) / r[i] for i in range(3)]))
            return [q[i] + d[i] * w for i in range(3)]
        self.move(fn, fr, limbs)

    def grow(self, at, r, k, fr=None, limbs=None):
        """Swells (or below 1, shrivels) around a point; k may be one for each axis."""
        c = (fr or self.hd).surface(at)
        k = (k, k, k) if isinstance(k, (int, float)) else k

        def fn(q):
            w = bump(length(sub(q, c)) / r)
            return [c[i] + (q[i] - c[i]) * (1 + (k[i] - 1) * w) for i in range(3)]
        self.move(fn, fr, limbs)

    def crown(self, k, y0=0.08, fr=None):
        """The skull above y0, k times as tall."""
        self.move(lambda q: [q[0], y0 + (q[1] - y0) * k if q[1] > y0 else q[1], q[2]], fr)

    def jaw(self, k, y0=-0.12, fwd=0.0):
        """The face below y0, k times as long; only the front, so the neck stays under it."""
        def fn(q):
            if q[1] >= y0:
                return q
            w = smooth((q[2] + 0.25) / 0.25)
            return [q[0], y0 + (q[1] - y0) * (1 + (k - 1) * w), q[2] + fwd * w * (y0 - q[1])]
        self.move(fn)

    def squeeze(self, k, y0=-9, y1=9, soft=0.15, z=1.0, fr=None):
        """Narrower (or wider) between two heights."""
        def fn(q):
            w = smooth((q[1] - y0) / soft + 1) * smooth((y1 - q[1]) / soft + 1)
            return [q[0] * (1 + (k - 1) * w), q[1], q[2] * (1 + (z - 1) * w)]
        self.move(fn, fr)

    def waste(self, k=0.7, y=-0.2, tall=0.45, z=None):
        """Its middle starved to k of what it was (or, above 1, bloated)."""
        def fn(q):
            w = bump(abs(q[1] - y) / tall)
            return [q[0] * (1 + (k - 1) * w), q[1], q[2] * (1 + ((z or k) - 1) * w)]
        self.move(fn, self.all)

    def hunch(self, k=0.25, y=0.35, wide=0.6):
        """Its back humped."""
        self.slide((0, y), (wide, 0.5, 0.8), (0, 0.4 * k, k), self.all.view(180))

    def belly(self, k=0.25, y=-0.3, wide=0.5, tall=0.45):
        """Its belly out in front of it."""
        self.slide((0, y), (wide, tall, 0.6), (0, -0.2 * k, k), self.all)

    def gaunt(self, k=0.07, y=-0.18, dark=0.4):
        """The flesh gone from under its cheekbones."""
        for s in (-1, 1):
            far = next((x / 50 for x in range(30, 4, -1) if self.hd.hit(s * x / 50, y)), 0.3)
            self.slide((s * 0.72 * far, y), (0.55 * far, 0.17, 0.3), (-s * k, 0.0, -k))
            if dark:
                self.stain((s * 0.66 * far, y), 0.3 * far, 0.1, (26, 12, 16), dark, soft=1.0)

    def swirl(self, at, r, deg):
        """The face turned like water going down a drain."""
        c = self.hd.surface(at)

        def fn(q):
            a = math.radians(deg) * bump(math.hypot(q[0] - c[0], q[1] - c[1]) / r) * smooth((q[2] - c[2] + 0.5) / 0.3)
            x, y = q[0] - c[0], q[1] - c[1]
            return [c[0] + x * math.cos(a) - y * math.sin(a), c[1] + x * math.sin(a) + y * math.cos(a), q[2]]
        self.move(fn)

    def twist(self, deg, y0=-0.5, y1=0.5):
        """The head wrung about its own length: the top turns, the bottom does not."""
        def fn(q):
            a = math.radians(deg) * smooth((q[1] - y0) / (y1 - y0))
            return [q[0] * math.cos(a) + q[2] * math.sin(a), q[1], q[2] * math.cos(a) - q[0] * math.sin(a)]
        self.move(fn)

    def shear(self, dx, dz=0.0, y0=-0.3):
        """Leaning, more the higher (or the lower) it is."""
        self.move(lambda q: [q[0] + dx * (q[1] - y0), q[1], q[2] + dz * (q[1] - y0)])

    def lumps(self, n, r, k, y=(-0.4, 0.5), fr=None):
        """Swellings under the skin, wherever they fall."""
        for _ in range(n):
            a = self.rnd.uniform(-2.4, 2.4)
            c = [0.4 * math.sin(a), self.rnd.uniform(*y), 0.35 * math.cos(a) - 0.05]
            d = unit([c[0], 0.0, c[2]])
            self.slide(c, r, mul(d, k * self.rnd.uniform(0.6, 1.2)), fr)

    def refine(self, at, r, edge, fr=None, passes=3):
        """More triangles about a point, so that it can be bent finely."""
        fr = fr or self.hd
        c = fr.out(fr.surface(at))
        r, edge = r * fr.h, edge * fr.h
        for _ in range(passes):
            cut = set()
            tris = [(g, t) for m in self.meshes(fr.limbs) for g in m.groups if not g.paint for t in g.tris]
            for _, t in tris:
                for i in range(3):
                    a, b = t[i].p, t[(i + 1) % 3].p
                    if length(sub(a, b)) > edge:
                        d = sub(b, a)  # the nearest of that edge to the point
                        s = max(0.0, min(1.0, dot(sub(c, a), d) / dot(d, d)))
                        if length(sub(add(a, mul(d, s)), c)) < r:
                            cut.add(frozenset((key(a), key(b))))
            if not cut:
                return
            new = {}
            for g, t in tris:
                mids = [mix(t[i], t[(i + 1) % 3], 0.5) if frozenset((key(t[i].p), key(t[(i + 1) % 3].p))) in cut else None
                        for i in range(3)]
                new.setdefault(id(g), (g, []))[1].extend(split(t, mids))
            for g, ts in new.values():
                g.tris = ts
            self.stamp += 1

    # ---- painting ----------------------------------------------------------------------------------------------------
    def eye_frames(self):
        out = {}
        for m in self.meshes({self.head}):
            for g in m.groups:
                if self.is_eye(g.tex):
                    for s in self.eye_textures(g.tex, g.size):
                        if "mouth" not in s.lower() and s in self.o.texsrc:
                            out[s] = self.o.texture(s)
        return out

    def stare(self, how="pin", r=0.3, tint=(214, 208, 196), pupil=(8, 4, 4), only=None):
        """Every frame of its eyes painted the same, so that it never blinks. r is of the eye's width on the texture.

        pin: wide open round a pinprick. void: nothing but black. white: rolled back. shut: sewn. blank: no eyes.
        weep: black, running down. slit: a goat's pupil. ring: a pupil within a pupil.
        """
        for sym, t in self.eye_frames().items():
            if t.fmt not in ("rgba16", "ci8", "ci4") or (only and only not in sym):
                continue
            blobs = self.ink_blobs(sym)
            first = next(iter(self.eye_frames()))
            blobs = self.ink_blobs(first) if self.o.texture(first).w == t.w else blobs
            if sym == first:
                self.blobs = blobs
            blobs = self.blobs
            edge = [tuple(t.px[y][x]) for y in range(t.h) for x in range(t.w) if y in (0, t.h - 1) or x in (0, t.w - 1)]
            skin = max(set(edge), key=edge.count)
            cell = t.w / len(blobs)
            for y in range(t.h):
                for x in range(t.w):
                    bx, by = min(blobs, key=lambda b: abs(b[0] - x - 0.5))
                    dx, dy = (x + 0.5 - bx) / cell, (y + 0.5 - by) / cell
                    d = math.hypot(dx, dy) / r
                    c = skin
                    if how == "shut":
                        if abs(dy) < 0.05 and abs(dx) < 0.36 or (int(abs(dx) * cell) % 5 == 1 and abs(dy) < 0.14 and
                                                                 abs(dx) < 0.36):
                            c = (20, 4, 4)
                    elif how != "blank" and d < 1:
                        c = tint if how not in ("void", "weep") else (4, 0, 0)
                        if how == "slit" and abs(dy) < 0.06 and abs(dx) < 0.2:
                            c = pupil
                        elif how == "pin" and d < 0.22 or how == "ring" and (d < 0.2 or 0.42 < d < 0.62):
                            c = pupil
                        elif d > 0.8:
                            c = (70, 8, 8)
                    elif how == "weep" and dy > 0 and abs(dx) < r * 0.5 and int((dx + 1) * cell) % 3:
                        c = (30, 0, 2)
                    t.px[y][x] = [c[0], c[1], c[2], 255 if len(c) < 4 else c[3]]
            t.dirty = True

    # ---- cutting and setting in --------------------------------------------------------------------------------------
    def paint(self, limb, lit=None, far=False):
        """The part of a limb's mesh in plain colours, on its points: unlit, so as bright at night. Or lit, in one. far:
        only drawn from far off."""
        mesh = next((m for m in self.meshes({limb}) if m.main), None) or next(self.meshes({self.head}))
        lit = tuple(int(x) for x in lit) if lit else None
        mine = self.painted.setdefault(id(mesh), {})
        if (lit, far) not in mine:
            first = mesh.groups[0]
            how = ["gsDPSetCombineLERP(PRIMITIVE, 0, SHADE, 0, 0, 0, 0, 1, 0, 0, 0, COMBINED, 0, 0, 0, 1)",
                   "gsDPSetPrimColor(0, 0, %d, %d, %d, 255)" % lit, "gsSPSetGeometryMode(G_LIGHTING)"] if lit else [
                   "gsDPSetCombineLERP(0, 0, 0, SHADE, 0, 0, 0, 1, 0, 0, 0, SHADE, 0, 0, 0, 1)",
                   "gsSPClearGeometryMode(G_LIGHTING)"]
            g = Group(["gsDPPipeSync()"] + how + [
                "gsDPSetRenderMode(G_RM_FOG_SHADE_A, G_RM_AA_ZB_OPA_SURF2)",
                "gsSPClearGeometryMode(G_CULL_BACK | G_TEXTURE_GEN | G_TEXTURE_GEN_LINEAR)"],
                (None, (32, 32), ("", ""), bool(lit), False))
            g.paint, g.far = True, far
            if not mine:
                first.cmds = ["gsDPPipeSync()", "gsSPSetGeometryMode(G_CULL_BACK%s)" % (
                    " | G_LIGHTING" if first.lit else "")] + first.cmds
            mesh.groups.insert(0, g)
            mine[lit, far] = g
        return mine[lit, far]

    def most(self, hit, of=()):
        """The limb that has the most of a place; one of those, if any of them has a part in it."""
        w = {}
        for k, v in zip(hit[3], hit[2]):
            w[v.limb] = w.get(v.limb, 0) + k + (9 if v.limb in of and k > 0.02 else 0)
        return max(w, key=w.get)

    def peg(self, hit):
        """The limb for something to hold to at a place on the skin. Where the skin only stretches from one limb to
        another it gets a point of its own there, on the same limb, so that the two can't part."""
        _, g, t, w = hit
        limb = self.most(hit)
        if any(v.limb != limb for v in t):
            w = [max(0.06, x) for x in w]
            v = blend(t, [x / sum(w) for x in w])
            v.limb = limb
            i = next(i for i, x in enumerate(g.tris) if x is t)
            g.tris[i:i + 1] = [[t[k].copy(), t[(k + 1) % 3].copy(), v.copy()] for k in range(3)]
            self.stamp += 1
        return limb

    def holds(self, fr, q):
        """The limb whose flesh is at that place, for what is stuck there to move with."""
        hit = fr.hit(q[0], q[1])
        if hit and (len(q) < 3 or abs(hit[0] - q[2]) < 0.3):
            return self.peg(hit)
        if fr.limbs & self.skull:
            return self.head
        p = fr.out(q if len(q) > 2 else [*q, 0.0])
        return min(((length(sub(v.p, p)), v.limb) for v in self.o.verts(fr.limbs)), default=(0, min(fr.limbs)))[1]

    def dot(self, p, c, limb, keep=True):
        """A corner of something in plain colours. keep=ALWAYS: finer() leaves it alone."""
        return Vert(limb, list(p), [0, 0], [0, 1, 0], [c[0], c[1], c[2], 255], keep)

    def pit(self, at, rx, ry=None, turn=0, bend=0.0, depth=0.2, sides=9, rim=BLOOD, deep=BLACK, fr=None, taper=0.75,
            window=0.45, lip=1.0, sore=0.8):
        """A hole cut in the flesh, rx by ry, going in `depth`. bend lifts its ends (a smile) or drops them. lip: how
        far its edge is swollen; sore: how dark the skin is round it."""
        fr = fr or self.hd
        ry = ry or rx
        at = fr.surface(at)
        hole = Pit(fr, at, rx, ry, turn, bend)
        sides += 2 * (abs(bend) > 0.4 * ry)
        level = sorted(hit[0] for hit in (fr.hit(*hole.place(45 * i, 0.55)) for i in range(8)) if hit)
        floor = min([at[2], *level[len(level) // 2:][:1]]) - window  # (its middle can be on the tip of a nose)
        swell = lip * max(0.008, min(0.026, 0.2 * min(rx, ry)))
        mine = fr.limbs if fr.limbs & self.skull else ()  # a mouth goes with its head, not the neck under it
        rings = []
        for i in range(sides):  # where its edge lies on the skin, and what holds it there
            a = 360 * (i + 0.5) / sides
            for k in (1, 0.93, 0.86, 0.78, 0.68, 0.55, 0.4, 0.25):
                x, y = hole.place(a, k)
                hit = fr.hit(x, y)
                if hit and hit[0] > floor:
                    break
            else:
                continue
            o = unit(sub([*hole.place(a, k + 0.1), 0], [x, y, 0]))
            p, limb = [x, y, hit[0]], self.most(hit, mine)
            out = fr.hit(x + o[0] * swell, y + o[1] * swell)
            foot = [x + o[0] * swell, y + o[1] * swell, out[0] if out and abs(out[0] - hit[0]) < 0.1 else hit[0] - swell]
            rings.append((a, p, limb, o, foot))
        if len(rings) < 3:
            return None
        mid = fr.hit(at[0], at[1])
        limb = self.most(mid, mine) if mid else rings[0][2]
        held = [r[2] for r in rings]
        hole.limb, hole.depth = limb if limb in held else max(set(held), key=held.count), depth
        shape = [hole.place(360 * (i + 0.503) / sides, 1.0001) for i in range(sides)]
        for m in self.meshes(fr.limbs):
            for g in m.groups:
                if g.paint:
                    continue
                keep = []
                for t in g.tris:
                    qs = [fr.to(v.p) for v in t]
                    if max(q[2] for q in qs) < floor:
                        keep.append(t)
                        continue
                    if (qs[1][0] - qs[0][0]) * (qs[2][1] - qs[0][1]) <= (qs[2][0] - qs[0][0]) * (qs[1][1] - qs[0][1]):
                        # facing away: it stays, but for the underside of what goes (a nose's, say)
                        if min(q[2] for q in qs) <= at[2] - 0.3 or math.hypot(*(sum(
                                hole.norm(q)[i] for q in qs) / 3 for i in (0, 1))) >= 0.9:
                            keep.append(t)
                        continue
                    left = bore(qs, shape)
                    if left is None or sum(q[2] for q in left[1]) / len(left[1]) < floor:
                        keep.append(t)  # (missed, or on the far side of the head)
                        continue
                    for loop in left[0]:
                        vs = [blend(t, weights(qs, q)) for q in loop]
                        new = [[vs[i].copy() for i in e] for e in ears(loop) if length(cross(
                            sub(vs[e[1]].p, vs[e[0]].p), sub(vs[e[2]].p, vs[e[0]].p))) > 1.0]
                        keep += new
                        self.scraps += new
                g.tris = keep
        self.stamp += 1
        # Its edge turned out like a lip, then in, and what's at the bottom
        g = self.paint(hole.limb)
        c = mul([sum(r[1][i] for r in rings) for i in range(3)], 1 / len(rings))
        end = self.dot(fr.out([c[0], c[1], c[2] - depth]), deep, hole.limb, END)
        raw = (142, 44, 40) if rim == BLOOD else mul(rim, 1.25)
        walls = []
        for a, p, limb, o, foot in rings:
            k = self.rnd.uniform(0.75, 1.15)
            inner = [p[0] - o[0] * 0.7 * swell, p[1] - o[1] * 0.7 * swell, p[2] - 0.6 * swell]
            back = lerp([c[0], c[1], p[2]], p, taper)
            wall = [([foot[0], foot[1], foot[2] - 0.3 * swell], lerp(rim, BLACK, 0.45)),
                    ([p[0], p[1], p[2] + 0.75 * swell], mul(raw, k))] if lip else []
            wall += [(inner if lip else [p[0], p[1], p[2] + 0.004], rim), ([*back[:2], p[2] - 0.6 * depth], lerp(rim, deep, 0.7))]
            walls.append([self.dot(fr.out(q), x, limb, LIP) for q, x in wall])
            walls[-1][0].keep, walls[-1][-1].keep = EDGE, BACK
            hole.rim.append((a, inner if lip else p, limb))
        for u, w in zip(walls, walls[1:] + walls[:1]):
            for i in range(len(u) - 1):
                g.tris += [[u[i], w[i], w[i + 1]], [u[i], w[i + 1], u[i + 1]]]
            g.tris.append([u[-1], w[-1], end])
        if sore:
            self.stains.append(Stain(Pit(fr, at, rx, ry, turn, bend), mul(rim, 0.45), sore, 0.75, window=window))
        self.pits.append(hole)
        return hole

    def stain(self, at, rx, ry=None, col=(44, 4, 8), k=0.75, fr=None, turn=0, bend=0.0, soft=0.8, window=0.45):
        """Skin gone dark: blood, a bruise, rot, the shadow of a sunken eye. Done last, on the skin's own points."""
        fr = fr or self.hd
        self.stains.append(Stain(Pit(fr, fr.surface(at), rx, ry or rx, turn, bend), col, k, soft, window=window,
                                 limbs=None if fr.limbs & self.skull else fr.limbs))  # its clothes, not its chin

    def root(self, q, r, fr, col=(40, 6, 8), k=0.8):
        """The skin sore where something comes out of it."""
        self.stains.append(Stain(Pit(fr, q, r, r), col, k, 1.2, r))

    def sockets(self, r=0.13, ry=None, depth=0.22, glow=None, turn=0, gs=0.012, **kw):
        """Its eyes taken out. glow: a point of light left in the dark."""
        out = []
        self.stare("blank")
        for i, e in enumerate(self.eyes):
            p = self.pit(e[:2], r, ry, turn if i else -turn, depth=depth, **{"sore": 0.6, **kw})
            out.append(p)
            self.stain(e[:2], r * 1.25, (ry or r) * 1.3, (14, 4, 8), 0.5, soft=0.6)
            if glow and p:
                self.spark([e[0], e[1], e[2] - depth * 0.45], gs, glow, limb=p.limb)
        return out

    def spark(self, q, r, c, fr=None, limb=None, halo=3.6, corners=((-1, 0), (0, -1), (1, 0), (0, 1))):
        """A small thing that shines."""
        fr = fr or self.hd
        limb = self.head if limb is None else limb
        ps = [fr.out([q[0] + r * a, q[1] + r * b, q[2]]) for a, b in corners]
        ps = [self.dot(p, c, limb, ALWAYS) for p in ps]
        self.paint(limb).tris += [[ps[0], ps[1], ps[2]], [ps[0], ps[2], ps[3]]]
        if halo:  # and the air round it
            self.glows.append((fr, q, r * halo, c, limb))

    def fangs(self, hole, n=9, long=0.09, wide=0.022, col=TEETH, rough=0.5, arc=(0, 360), fwd=0.02, tip=None):
        """Needles all round a hole (or only over an arc of it), pointing in."""
        if not hole:
            return
        fr = hole.fr
        for i in range(n):
            a = hole.firm(arc[0] + (arc[1] - arc[0]) * (i + 0.5) / n)
            p, q = hole.edge(a - 1), hole.edge(a + 1)
            t = unit(sub(q, p))
            p = lerp(p, q, 0.5)
            limb = hole.holds(p)
            mid = hole.inside(0, 0)
            d = unit([mid[0] - p[0], mid[1] - p[1], 0.0])
            k = long * (1 + rough * self.rnd.uniform(-1, 1))
            b0, b1 = add(p, mul(t, -wide)), add(p, mul(t, wide))
            end = add(add(p, mul(d, k)), [0, 0, fwd])
            root = add(p, [0, 0, -2 * wide])
            vs = [self.dot(fr.out(x), c, limb) for x, c in ((b0, lerp(col, FLESH, 0.4)), (b1, col), (end, tip or col),
                                                           (root, lerp(col, BLACK, 0.5)))]
            self.paint(limb).tris += [[vs[0], vs[1], vs[2]], [vs[1], vs[3], vs[2]], [vs[3], vs[0], vs[2]]]

    def grin(self, hole, n=8, back=0.03, gap=0.12, meet=0.0, col=TEETH, rough=0.12, rows=(1, -1), gum=(92, 24, 26)):
        """Two rows of people's teeth in a hole. meet: how far apart they are held."""
        if not hole:
            return
        for s in rows:
            for i in range(n):
                x0, x1 = -0.94 + 1.88 * (i + gap / 2) / n, -0.94 + 1.88 * (i + 1 - gap / 2) / n
                e = meet + rough * self.rnd.random()
                c = lerp(col, (120, 96, 50), self.rnd.random() * 0.45)
                a, b = hole.inside(x0, s, back), hole.inside(x1, s, back)
                limb = hole.holds(lerp(a, b, 0.5))
                k = 0.22 * length(sub(a, b))  # how round its front is
                v = [[self.dot(hole.fr.out([p[0], p[1], p[2] + z]), x, limb) for p in ps] for ps, x, z in (
                    ((a, b), gum, 0), ((hole.inside(x0, s * (e + 0.72 * (1 - e)), back), hole.inside(
                        x1, s * (e + 0.72 * (1 - e)), back)), c, k),
                    ((hole.inside(x0 * 0.97, s * e, back), hole.inside(x1 * 0.97, s * e, back)), mul(c, 0.72), 0.3 * k))]
                self.paint(limb).tris += [[v[j][0], v[j + x][1 - x], v[j + 1][1]] for j in (0, 1) for x in (0, 1)]

    def eyeball(self, at, r=0.09, look=(0, 0), iris=(60, 70, 80), pupil=0.35, iris_r=0.45, white=WHITE, vein=(120, 20, 20),
                out=0.35, fr=None, limb=None, seg=7, sore=0.8, closed=True):
        """An eye without its lids, sticking out by `out` of its radius. look: where it is turned, in degrees. closed:
        whether it gets a back when it needs one."""
        fr = fr or self.hd
        q = fr.surface(at)
        limb = limb if limb is not None else self.holds(fr, q)
        g = self.paint(limb)
        c = [q[0], q[1], q[2] + r * (out - 1)]
        f = spin(spin([0, 0, 1.0], [0, 1.0, 0], look[0]), [1.0, 0, 0], -look[1])
        x = unit(cross([0, 1.0, 0], f))
        y = cross(f, x)

        def ring(pol, cols, k=1.0):
            s, d = math.sin(math.radians(pol)), math.cos(math.radians(pol))
            ps = []
            for i in range(seg):
                a = 2 * math.pi * i / seg
                n = add(mul(f, d), add(mul(x, s * math.cos(a)), mul(y, s * math.sin(a))))
                ps.append(self.dot(fr.out(add(c, mul(n, r * k))), mul(cols[i % len(cols)], 0.82 + 0.18 * n[1]), limb,
                                   ALWAYS if r > 0.09 else True))
            return ps

        def band(a, b):
            for i in range(seg):
                j = (i + 1) % seg
                g.tris.extend([[a[i], a[j], b[j]], [a[i], b[j], b[i]]])
        disc = math.degrees(math.asin(min(0.95, iris_r)))
        far = max(min(105, 24 + math.degrees(math.acos(max(-1, 1 - out)))), disc + 25)
        rings = [ring(far, [lerp(vein, BLACK, 0.5)])]
        if r > 0.065:  # bloodshot
            rings.append(ring((far + disc) / 2, [lerp(white, vein, 0.12), lerp(white, vein, 0.55)]))
        rings.append(ring(disc, [white]))
        for a, b in zip(rings, rings[1:]):
            band(a, b)
        skin = fr.hit(q[0], q[1])
        if closed and skin and abs(skin[0] - q[2]) < 0.1:  # on it, and not in a hole
            edge = [(p[2], fr.hit(p[0], p[1])) for p in (fr.to(v.p) for v in rings[0])]
            if any(not hit or z > hit[0] + 0.045 for z, hit in edge):  # and not all of its edge is in it: it has a back
                end = self.dot(fr.out(add(c, mul(f, -0.8 * r))), lerp(vein, BLACK, 0.6), limb, rings[0][0].keep)
                g.tris += [[end, rings[0][(i + 1) % seg], rings[0][i]] for i in range(seg)]
        # The iris darkest at its edge, with the light on it
        e = ring(disc, [mul(iris, 0.4)], 1.02)
        i = ring(disc * max(pupil, 0.12), [lerp(iris, WHITE, 0.18) if pupil else iris], 1.05 + 0.12 * iris_r)
        band(e, i)
        e = ring(disc * max(pupil, 0.12), [(2, 2, 2) if pupil else iris], 1.06 + 0.12 * iris_r)
        g.tris += [[e[0], e[k], e[k + 1]] for k in range(1, seg - 1)]
        if pupil:
            n = unit(add(f, add(mul(x, -0.3 * iris_r - 0.1), mul(y, 0.45 * iris_r + 0.1))))
            n = add(c, mul(n, r * (1.1 + 0.12 * iris_r)))
            k = r * (0.09 + 0.12 * iris_r)
            glint = [add(n, add(mul(x, k * u), mul(y, k * w))) for u, w in ((-1, 0.2), (0.5, -0.9), (0.7, 0.9))]
            if r > 0.3:  # on one that big it would hang in the air: it follows the slope of the iris
                a, b = math.radians(disc * max(pupil, 0.12)), math.radians(disc)
                ka, kb = 1.05 + 0.12 * iris_r, 1.02
                for i, p in enumerate(glint):
                    fwd = dot(sub(p, c), f)
                    side = math.sqrt(max(0.0, length(sub(p, c)) ** 2 - fwd * fwd)) / r
                    t = (side - ka * math.sin(a)) / (kb * math.sin(b) - ka * math.sin(a))
                    level = ka * math.cos(a) + max(0.0, t) * (kb * math.cos(b) - ka * math.cos(a))
                    glint[i] = add(p, mul(f, min(0.0, r * level + 0.02 - fwd)))
            g.tris.append([self.dot(fr.out(p), (255, 255, 255), limb) for p in glint])
        if sore and q[2] == fr.surface(at[:2])[2]:
            self.stains.append(Stain(Pit(fr, q, r * 0.95, r * 0.95), lerp(vein, BLACK, 0.72), sore, 0.9))

    def skin(self, at=(0.2, -0.18), fr=None):
        """What its flesh is drawn with there."""
        fr = fr or self.hd
        for x, y in (at, (-at[0], at[1]), (0.1, -0.1), (0, -0.05), (0, 0.1), (0.05, 0.0)):
            hit = fr.hit(x, y)
            if hit and not hit[1].xlu:
                _, g, t, w = hit
                v = t[0].copy()
                v.uv = [sum(t[i].uv[k] * w[i] for i in range(3)) for k in (0, 1)]
                return g, v
        m = next(self.meshes(fr.limbs))
        g = next(g for g in m.groups if g.tris and not g.paint)
        return g, g.tris[0][0].copy()

    def horn(self, pts, radii, col=None, skin=None, limbs=None, fr=None, n=4, cols=None, flat=1.0, sore=0.8):
        """A tube through points: a finger, a tongue, a neck, a horn. In a colour, or the skin of somewhere on it."""
        fr = fr or self.hd
        limbs = limbs or [self.holds(fr, pts[0])] * len(pts)
        lit, v0 = None, None
        if cols or col and max(col) < 90:
            g = self.paint(limbs[0])
        elif col:  # bone and the like takes the light it's in
            lit, g = col, self.paint(limbs[0], col)
        else:
            g, v0 = skin or self.skin()
            self.stamp += 1
        rings = []
        for i, p in enumerate(pts):
            d = unit(sub(pts[min(i + 1, len(pts) - 1)], pts[max(i - 1, 0)]))
            x = unit(cross(d, [0.0, 0.0, 1.0] if abs(d[2]) < 0.8 else [0.0, 1.0, 0.0]), (1, 0, 0))
            y = cross(d, x)
            ring = []
            for k in range(n if radii[i] > 0 else 1):
                a = 2 * math.pi * (k + 0.5) / n
                nrm = add(mul(x, math.cos(a)), mul(y, math.sin(a))) if radii[i] > 0 else d
                q = fr.out(add(p, add(mul(x, math.cos(a) * radii[i]), mul(y, math.sin(a) * radii[i] * flat))))
                if v0 is None and not lit:
                    c = cols[i] if cols else col
                    ring.append(self.dot(q, mul(c, 0.72 + 0.28 * max(-1, nrm[1] * 0.6 + nrm[2] * 0.6)), limbs[i]))
                else:
                    ring.append(Vert(limbs[i], q, list(v0.uv) if v0 else [0, 0], unit(fr.dir(nrm)),
                                     list(v0.c) if v0 else [0, 0, 0, 255], True))
            rings.append(ring)
        for a, b in zip(rings, rings[1:]):
            for k in range(n):
                j = (k + 1) % n
                if len(b) == 1:
                    g.tris.append([a[k], a[j], b[0]] if len(a) > 1 else [])
                elif len(a) == 1:
                    g.tris.append([a[0], b[j], b[k]])
                else:
                    g.tris += [[a[k], a[j], b[j]], [a[k], b[j], b[k]]]
        for t in g.tris[-2 * n * len(pts):]:  # facing out
            if t and v0 is not None and all(v.keep for v in t):
                nn = cross(sub(t[1].p, t[0].p), sub(t[2].p, t[0].p))
                if dot(nn, add(add(t[0].n, t[1].n), t[2].n)) < 0:
                    t[1], t[2] = t[2], t[1]
        if sore:
            self.root(pts[0], 1.4 * radii[0] + 0.03, fr, k=sore)

    def tongue(self, hole, long=0.35, wide=0.05, col=(120, 30, 40), curl=0.0, fwd=0.12):
        """Out of a mouth and down."""
        if hole:
            a = hole.inside(0, -0.3, hole.depth * 0.5)
            b = hole.inside(0, -0.6)
            pts = [a, add(b, [0, 0, fwd * 0.5]), add(b, [curl * 0.4, -long * 0.5, fwd]), add(b, [curl, -long, fwd * 0.8])]
            self.horn(pts, [wide, wide, wide * 0.9, 0], cols=[mul(col, 0.4), col, col, mul(col, 0.7)], fr=hole.fr, n=4,
                      flat=0.45, limbs=[hole.holds(b)] * 4, sore=0)

    def thread(self, pts, wide=0.008, col=(18, 6, 6), fr=None, lift=0.01, ends=(1.0, 1.0)):
        """A line on the skin: a stitch, a crack, a vein. It goes where the skin goes, each bit of it held by what it's
        lying on. Where that steps back or forward (a lip and the chin under it, hair and a brow) it's left unjoined and
        goes on from there. It stops where the skin does, unless it's a ring. ends: how wide it is there."""
        fr = fr or self.hd
        ring = len(pts) > 2 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < 0.001
        way = []
        for a, b in zip(pts, pts[1:]):
            n = max(1, math.ceil(math.hypot(b[0] - a[0], b[1] - a[1]) / 0.055))
            way += [[a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n] for i in range(n)]
        way.append(pts[-1][:2])

        def same(hit, was):  # the same bit of skin?
            return hit and abs(hit[0] - was[0]) < 0.1 and {v.limb for v in hit[2]} & {v.limb for v in was[2]}

        def upto(i, was, p, q):  # as far as that bit goes, from p on it to q off it
            at = None
            for _ in range(4):
                mid = [0.5 * (p[0] + q[0]), 0.5 * (p[1] + q[1])]
                hit = fr.hit(*mid)
                if same(hit, was):
                    p, at = mid, (mid, i, hit)
                else:
                    q = mid
            return [at] if at else []

        runs, last = [[]], None  # last: what it was on before a gap
        for i, p in enumerate(way):
            hit = fr.hit(*p)
            was = runs[-1][-1] if runs[-1] else None
            if was and not same(hit, was[2]):
                runs[-1] += upto(i, was[2], was[0], p)
                last = was[2]
                runs.append([])
                if not hit and not ring:
                    break  # it's run off the edge
            if hit and last and not runs[-1]:
                if abs(hit[0] - last[0]) > 0.45 and not ring:
                    break  # that's something else, in front of it or behind
                if i:
                    runs[-1] += upto(i, hit, p, way[i - 1])
            if hit:
                runs[-1].append((p, i, hit))
        for run in runs:
            if len(run) > 1:
                self.lay([([*p, hit[0]], i / (len(way) - 1), hit) for p, i, hit in run], wide, col, fr, lift, ends)

    def lay(self, line, wide, col, fr, lift, ends):
        """One unbroken piece of a line, as (where, how far along, what it's on)."""
        keep = [0, len(line) - 1]  # only the points it can't do without
        todo = [(0, len(line) - 1)]
        while todo:
            i, j = todo.pop()
            p, d = line[i][0], sub(line[j][0], line[i][0])
            limb = self.most(line[i][2])
            off = [(length(sub(sub(line[k][0], p), mul(d, dot(sub(line[k][0], p), d) / max(dot(d, d), 1e-9)))) +
                    (self.most(line[k][2]) != limb), k) for k in range(i + 1, j)]
            if off and max(off)[0] > 0.006:
                k = max(off)[1]
                keep.append(k)
                todo += [(i, k), (k, j)]
        line = [line[k] for k in sorted(set(keep))]
        rows = []
        for i, (p, along, hit) in enumerate(line):
            limb = self.peg(fr.hit(*p[:2]) or hit)
            a, b, c = (fr.to(v.p) for v in hit[2])
            n = unit(cross(sub(b, a), sub(c, a)))
            d = unit(sub(line[min(i + 1, len(line) - 1)][0], line[max(i - 1, 0)][0]))
            s = mul(unit(cross(n, d)), wide * (ends[0] + (ends[1] - ends[0]) * along))
            p = add(p, mul(n, lift))
            rows.append([self.dot(fr.out(q), col, limb) for q in (add(p, s), sub(p, s))])
        for a, b in zip(rows, rows[1:]):
            self.paint(a[0].limb).tris += [[a[0], a[1], b[1]], [a[0], b[1], b[0]]]

    def stitch(self, a, b, n=6, tall=0.05, wide=0.008, col=(18, 6, 6), fr=None):
        """A seam from a to b, sewn across."""
        self.thread([a, b], wide, col, fr)
        d = unit([b[0] - a[0], b[1] - a[1], 0.0])
        for i in range(n):
            p = lerp([*a[:2], 0], [*b[:2], 0], (i + 0.5) / n)
            s = [-d[1] * tall + d[0] * 0.01, d[0] * tall + d[1] * 0.01]
            self.thread([[p[0] - s[0], p[1] - s[1]], [p[0] + s[0], p[1] + s[1]]], wide, col, fr, 0.016)
        c = lerp([*a[:2], 0], [*b[:2], 0], 0.5)  # and sore
        self.stain(c[:2], 0.5 * math.hypot(b[0] - a[0], b[1] - a[1]) + 0.3 * tall, 1.1 * tall, (70, 8, 14), 0.6, fr,
                   math.degrees(math.atan2(d[1], d[0])), soft=0.6)

    # ---- whole limbs -------------------------------------------------------------------------------------------------
    def shift(self, limbs, fn):
        """Those limbs, joints and all, by a function of a point in the game's space."""
        self.stamp += 1
        limbs = set(limbs)
        for v in self.o.verts(limbs):
            v.p = fn(v.p)
        for i in limbs:
            self.o.limbs[i].j = fn(self.o.limbs[i].j)

    def bone(self, i, k):
        """The bone from limb i to the next, k times as long, and all that hangs from it further away."""
        lb = self.o.limbs[i]
        self.stamp += 1
        kids = []
        c = lb.child
        while c is not None:
            kids.append(c)
            c = self.o.limbs[c].sib
        if kids:
            end = self.o.limbs[kids[0]].j
        else:
            vs = [v.p for v in self.o.verts({i})]
            end = max(vs, key=lambda p: length(sub(p, lb.j))) if vs else lb.j
        d = sub(end, lb.j)
        n = length(d)
        if n < 1:
            return
        ax = unit(d)
        far = mul(d, k - 1)
        seam = {key(v.p) for v in self.o.verts({i})}
        for v in self.o.verts({i}):
            s = max(0.0, min(1.0 if kids else 9.0, dot(sub(v.p, lb.j), ax) / n))
            v.p = add(v.p, mul(far, s))
            self.touched.add(key(v.p))
        for c in kids:
            self.shift(self.o.under(c), lambda p: add(p, far))
        return seam

    def long_arms(self, k=1.4, fore=None, hand=1.0, which=(0, 1)):
        for a in which:
            if a < len(self.arms):
                c = self.arms[a]
                self.bone(c[0], k)
                self.bone(c[1], fore or k)
                if hand != 1.0 and len(c) > 2:
                    self.bone(c[-1], hand)

    def flesh(self, i):
        """The triangles of a limb that hold together with what is at its joint: a hand without its spear."""
        tris = [t for m in self.meshes() for g in m.groups if not g.paint
                for t in g.tris if all(v.limb == i for v in t)]
        left, best = [(t, {key(v.p) for v in t}) for t in tris], None
        while left:
            part, ks = [left[0][0]], set(left[0][1])
            left, grew = left[1:], True
            while grew:
                more = [x for x in left if x[1] & ks]
                grew = bool(more)
                left = [x for x in left if not x[1] & ks]
                for t, k in more:
                    part.append(t)
                    ks |= k
            near = min(length(sub(v.p, self.o.limbs[i].j)) for t in part for v in t)
            if len(part) >= 4 and (best is None or near < best[0]):
                best = (near, part)
        return best[1] if best else tris

    def thin(self, limbs, k):
        """Wasted to k of their thickness, about their own bones."""
        self.stamp += 1
        goal = {}
        for v in self.o.verts(set(self.limbs)):
            goal.setdefault(key(v.p), []).append((v, v.p))
        for i in limbs:
            lb = self.o.limbs[i]
            vs = list(self.o.verts({i}))
            if not vs:
                continue
            c = mul([sum(v.p[a] for v in vs) for a in range(3)], 1 / len(vs))
            end = self.o.limbs[lb.child].j if lb.child is not None else c
            ax = unit(sub(end, lb.j) if length(sub(end, lb.j)) > 1 else sub(c, lb.j))
            for v in vs:
                d = sub(v.p, lb.j)
                on = mul(ax, dot(d, ax))
                at = goal[key(v.p)]
                at[next(n for n, x in enumerate(at) if x[0] is v)] = (v, add(lb.j, add(on, mul(sub(d, on), k))))
        for at in goal.values():  # where two limbs meet, halfway
            p = mul([sum(q[a] for _, q in at) for a in range(3)], 1 / len(at))
            if length(sub(p, at[0][0].p)) > 0.01:
                for v, _ in at:
                    v.p = list(p)
                self.touched.add(key(p))

    def fingers(self, n=4, long=0.5, r=0.028, col=None, spread=0.9, hook=0.25, which=(0, 1), joints=True,
                claw=(34, 24, 22), up=0.72, on=None):
        """Fingers as long as you like, from the ends of its hands. Of its own skin and clawed, or all in a colour.
        up: how far along the hand they start. on: a joint and what the picture on its hand is called, where the hand
        is one piece with more than itself."""
        hd = self.hd
        for a in which if on is None else (0,):
            if on is None and a >= len(self.hands):
                continue
            i = self.hands[a] if on is None else self.limb(on[0])
            j = self.o.limbs[i].j
            tris = self.flesh(i) if on is None else [t for m in self.meshes({i}) for g in m.groups if on[1] in str(g.tex)
                                                     for t in g.tris if all(v.limb == i for v in t)]
            vs = [v.p for t in tris for v in t]
            if not vs:
                continue
            if on:  # its wrist: where the hand meets the rest
                rest = {key(v.p) for m in self.meshes({i}) for g in m.groups if on[1] not in str(g.tex)
                        for t in g.tris for v in t}
                edge = [p for p in vs if key(p) in rest] or [j]
                j = mul([sum(p[k] for p in edge) for k in range(3)], 1 / len(edge))
            c = mul([sum(p[k] for p in vs) for k in range(3)], 1 / len(vs))
            ax = unit(sub(c, j), (0, -1, 0))
            far = max(dot(sub(p, j), ax) for p in vs)
            s0 = unit(cross(ax, [0.0, 0.0, 1.0]), (1, 0, 0))
            side = max((spin(s0, ax, t) for t in range(0, 180, 30)),
                       key=lambda s: sum(abs(dot(sub(p, c), s)) for p in vs))
            w = max(abs(dot(sub(p, c), side)) for p in vs) * 0.75
            palm = cross(ax, side)
            palm = palm if dot(palm, sub([0, 0, 0], sub(c, self.bd.c))) > 0 else mul(palm, -1)
            root = add(j, mul(ax, up * far))
            skin = None
            if not col:
                mine = {id(t) for t in tris}
                g = max((g for m in self.meshes({i}) for g in m.groups if not g.paint and not g.xlu),
                        key=lambda g: sum(id(t) in mine for t in g.tris), default=None)
                if g is None or not g.tris:
                    continue
                t = max([t for t in g.tris if id(t) in mine] or g.tris,
                        key=lambda t: sum(dot(sub(v.p, j), ax) for v in t))
                v = t[0].copy()
                v.uv = [sum(x.uv[k] for x in t) / 3 for k in (0, 1)]
                skin = (g, v)
            for k in range(n):
                s = (2 * k / (n - 1) - 1) if n > 1 else 0
                ln = long * hd.h * self.rnd.uniform(0.8, 1.15)
                b = add(root, mul(side, s * w))
                b, t = min(((p, t) for t in tris for _, p in dots(t)), key=lambda x: length(sub(x[0], b)))
                b = snug(b, lerp(b, c, 0.12), t, tris, r * hd.h)  # its root just under the skin
                d = unit(add(ax, mul(side, s * spread * 0.4)))
                m = add(b, add(mul(d, ln * 0.6), mul(palm, -hook * 0.3 * ln)))
                e = add(b, add(mul(d, ln), mul(palm, hook * ln)))
                b, m, e = (hd.to(p) for p in (b, m, e))
                if not joints:
                    self.horn([b, e], [r, 0], col, skin, [i] * 2, n=3)
                elif col:
                    self.horn([b, m, e], [r, r * 0.9, 0], col, skin, [i] * 3, n=3)
                else:
                    self.horn([b, m], [r, r * 0.9], None, skin, [i] * 2, n=3)
                    self.horn([lerp(b, m, 0.94), e], [r * 1.05, 0], claw, None, [i] * 2, n=3, sore=0)

    def neck(self, d=0.4, fwd=0.0, side=0.0, r=0.1, bow=0.0, rings=3, skin=None, col=None, stub=0.0, collar=0.0):
        """The head carried off on a longer neck: up by d, forward, aside. bow bends the neck on the way. What it stood
        on, from that far under its joint: the stub of the old neck ends inside the new one, or a collar goes round it.
        If the game made its head and body one skin that's its neck, just longer: another would only stick out of it."""
        hd = self.hd
        own = self.joins(True) and not col
        skin = skin or self.skin()
        # Upright, whichever way up its head is
        fr = Frame(self, hd.c, self.bd.r, self.bd.u, self.bd.f, hd.h, hd.limbs)
        jo = fr.to(self.o.limbs[self.head].j)
        top = Frame(self, fr.c, fr.r, fr.u, fr.f, fr.h, self.body).view(0, 90).hit(jo[0], -jo[2])
        low = min(-0.12, top[0] - jo[1] - 0.06) if top and top[0] > jo[1] - 0.5 else -0.2  # into the shoulders
        by = fr.dir([side * hd.h, d * hd.h, fwd * hd.h])
        self.shift(self.skull, lambda p: add(p, by))
        for x in {id(x): x for x in [s.shape.fr for s in self.stains] + [p.fr for p in self.pits]}.values():
            if x is not hd and x.limbs & self.skull:
                x.c = add(x.c, by)
        hd.c = add(hd.c, by)
        fr.c = hd.c
        jo = [jo[0] - side, jo[1] - d, jo[2] - fwd]
        a, b = add(jo, [0, low, -0.02]), add(jo, [side, d + 0.12, fwd])
        rim = [(v, q) for v in self.o.verts({self.trunk}) for q in [fr.to(v.p)] if q[1] > jo[1] - (stub or collar)
               and math.hypot(q[0] - jo[0], q[2] - jo[2]) < 0.35] if stub or collar else []
        if collar:
            a = [(min(q[k] for _, q in rim) + max(q[k] for _, q in rim)) / 2 if k != 1 else a[1] for k in range(3)]
        pts = [add(lerp(a, b, i / rings), [0, 0, -bow * math.sin(math.pi * i / rings)]) for i in range(rings + 1)]
        for v, q in rim if stub else ():
            k = max(0.0, min(0.999, (q[1] - a[1]) / (b[1] - a[1]))) * rings
            c = lerp(pts[int(k)], pts[int(k) + 1], k % 1)
            x, z = q[0] - c[0], q[2] - c[2]
            k = min(1.0, 0.75 * r / (math.hypot(x, z) or 1))
            v.p = fr.out([c[0] + x * k, q[1], c[2] + z * k])
        flex = skin[0] in [g for m in self.meshes({self.head}) if m.flex for g in m.groups]
        limbs = [self.trunk if flex and i < rings - 1 else self.head for i in range(rings + 1)]
        if not own:
            self.horn(pts, [r * 1.15] + [r * (0.85 if i % 2 else 1.0) for i in range(rings - 1)] + [r], col, skin, limbs, fr,
                      6, sore=0)
        for p, k in ((add(jo, [0, 0.02, 0]), 1.5), (add(jo, [side, d, fwd]), 1.3)):
            self.root(p, r * k, fr, k=0.6)
        self.joined = True

    def turn_head(self, yaw=0, pitch=0, roll=0, about=None):
        """The whole head turned where it sits. roll 180 is upside down, yaw 180 back to front."""
        hd = self.hd
        c = hd.out(about) if about else hd.out([0, -0.05, self.center_z()])

        def turn(v):
            return spin(spin(spin(v, hd.f, roll), hd.r, pitch), hd.u, yaw)
        for v in self.o.verts(self.skull):
            v.p = add(c, turn(sub(v.p, c)))
            v.n = turn(v.n)
        for i in self.skull - {self.head}:
            self.o.limbs[i].j = add(c, turn(sub(self.o.limbs[i].j, c)))
        for fr in {id(x): x for x in [s.shape.fr for s in self.stains] + [p.fr for p in self.pits]}.values():
            if fr is not hd and fr.limbs & self.skull:
                fr.c, fr.r, fr.u, fr.f = add(c, turn(sub(fr.c, c))), turn(fr.r), turn(fr.u), turn(fr.f)
        self.stamp += 1
        hd.c = add(c, turn(sub(hd.c, c)))
        hd.r, hd.u, hd.f = turn(hd.r), turn(hd.u), turn(hd.f)

    def center_z(self):
        zs = [self.hd.to(v.p)[2] for v in self.o.verts({self.head})]
        return (min(zs) + max(zs)) / 2

    def scale_head(self, k, about=(0, -0.4, -0.2)):
        c = self.hd.out(about)
        k = (k, k, k) if isinstance(k, (int, float)) else k
        self.move(lambda q: [about[i] + (q[i] - about[i]) * k[i] for i in range(3)])
        if k[0] == k[1] == k[2]:
            self.hd.c = add(c, mul(sub(self.hd.c, c), k[0]))
            self.hd.h *= k[0]
            self.eyes, self.mouth = [[x / k[0] for x in self.hd.to(self.hd.out(e))] for e in self.eyes], self.mouth

    def copy(self, limbs, to, bind, keep=None):
        """Those limbs' meshes again, each point and normal through to(p, is_normal), all held by the limb `bind`: what
        is copied has no joints of its own to turn on, so it moves as one piece with that."""
        self.stamp += 1
        limbs = set(limbs)
        home = next((m for m in self.meshes({bind}) if m.main), None)
        for m in list(self.meshes(limbs)):
            if not m.main and not m.flex and m.limb != bind:
                continue
            sofar = []
            for g in list(m.groups):
                sofar += g.cmds
                new = []
                for t in g.tris:
                    if any(v.limb not in limbs for v in t) or keep and not keep(
                            mul(add(add(t[0].p, t[1].p), t[2].p), 1 / 3)):
                        continue
                    u = [v.copy() for v in t]
                    for v in u:
                        v.p, v.n, v.keep, v.limb = to(v.p, False), to(v.n, True), v.keep or True, bind
                    new.append(u)
                if not new:
                    continue
                if m.flex or m.limb == bind:
                    g.tris += new
                elif home:  # another limb's display list: drawn with that one's, and its materials
                    h = Group(list(sofar), (g.tex, g.size, g.wrap, g.lit, g.xlu))
                    h.tris, h.paint = new, g.paint
                    home.groups.append(h)

    def second_head(self, at, k=0.6, yaw=0, pitch=0, roll=0, front=None, stalk=None, limb=None):
        """Its head again, somewhere else (in head units from the first), smaller or not. front: only what is before
        that depth, a face without a head. stalk: the thickness of a neck between the two. limb: what it's on, if that
        isn't its first head."""
        hd = self.hd
        c = hd.out([0, -0.05, 0])

        def to(p, nrm):
            v = p if nrm else mul(sub(p, c), k)
            v = spin(spin(spin(v, hd.f, roll), hd.r, pitch), hd.u, yaw)
            return v if nrm else add(add(c, v), hd.dir(mul(at, hd.h)))
        if stalk:
            self.horn([[at[0], at[1] - 0.05, at[2]], [at[0] * 0.6, at[1] - 0.35, at[2] * 0.6 - 0.1],
                       [0, -0.55, -0.2]], [stalk * 0.8, stalk, stalk * 1.1], n=5)
        self.copy(self.skull, to, self.head if limb is None else limb,
                  (lambda p: hd.to(p)[2] > front) if front is not None else None)

    def extra_arms(self, d=(0, -0.3, 0), which=(0, 1), k=1.0, roll=0, deep=0.05):
        """Its arms again, d (chest units) from the first: dead, and held by whatever they come out of there, their
        shoulders that deep under its skin. Call it after long_arms."""
        bd = self.bd
        for a in which:
            if a >= len(self.arms):
                continue
            j = self.o.limbs[self.arms[a][0]].j
            s = 1 if bd.to(j)[0] > 0 else -1
            want = add(j, bd.dir(mul([d[0] * s, d[1], d[2]], bd.h)))
            _, at, hit = min(((length(sub(p, want)), p, (0, g, t, w)) for m in self.meshes(self.body) for g in m.groups
                              if not g.paint for t in g.tris if all(v.limb in self.body for v in t) for w, p in dots(t)),
                             key=lambda x: x[0])
            limb = self.peg(hit)
            mid = [bd.c[0], at[1], bd.c[2]]
            root = add(at, mul(unit(sub(mid, at)), deep * bd.h))

            def to(p, nrm):
                v = p if nrm else mul(sub(p, j), k)
                v = spin(v, bd.f, roll * s)
                return v if nrm else add(root, v)
            self.copy(self.arms[a], to, limb)
            self.root(bd.to(at), 0.13, bd)

    def ribs(self, at=(0, 0.05), rx=0.24, ry=0.3, n=4, r=0.018, col=BONE, depth=0.2, fr=None):
        """The chest open, and what holds it."""
        fr = fr or self.all
        p = self.pit(at, rx, ry, depth=depth, fr=fr, sides=8)
        if not p:
            return None
        spine = []
        for i in range(n):
            y = 0.75 - 1.5 * (i + 0.5) / n
            x = math.sqrt(1 - y * y)
            a, b = p.inside(x, y / max(x, 0.3) * 0.6), p.inside(-x, y / max(x, 0.3) * 0.6)
            m = lerp(a, b, 0.5)
            spine.append([m[0], m[1] - 0.02, m[2] + 0.005])
            for s, e in ((a, 1), (b, -1)):
                self.horn([s, [m[0] + e * rx * 0.5, m[1] + 0.02, m[2] + 0.02], [m[0] + e * 0.02, m[1] - 0.03, m[2] - 0.01]],
                          [r, r, r * 0.6], col, fr=fr, n=3, limbs=[p.holds(s), p.limb, p.limb], sore=0)
        d = sub(spine[0], spine[-1])
        self.horn([add(spine[0], mul(d, 0.12)), add(spine[-1], mul(d, -0.12))], [r * 1.3, r * 0.8], col, fr=fr, n=3,
                  limbs=[p.limb] * 2, sore=0)
        return p

    def spines(self, n=6, long=0.22, r=0.035, col=BONE, fr=None, y=(0.45, -0.4), lean=0.4, deep=0.1):
        """Its backbone through its back, each of them held by the skin it's come through, from that deep under it."""
        v = (fr or self.all).view(180)
        for i in range(n):
            h = y[0] + (y[1] - y[0]) * i / max(1, n - 1)
            hit = v.hit(0.001, h)
            if not hit:
                continue
            p = [0, h, hit[0]]
            ln = long * (0.6 + 0.8 * math.sin(math.pi * (i + 0.7) / (n + 0.4)))
            self.horn([add(p, [0, 0, -deep]), add(p, [0, lean * ln, ln])], [r, 0], col, fr=v, n=3, limbs=[self.peg(hit)] * 2)

    # ---- what the years and whatever did this have added ---------------------------------------------------------------
    def veins(self, at, n=5, long=0.2, col=(46, 8, 26), wide=0.008, fr=None, arc=(0, 360)):
        """Dark veins, spreading from a place."""
        c = (self.mouth if at == "mouth" else at)[:2]
        for i in range(n):
            a = math.radians(arc[0] + (arc[1] - arc[0]) * (i + self.rnd.uniform(0.2, 0.8)) / n)
            pts, k = [], long * self.rnd.uniform(0.7, 1.2)
            for d in (0.35, 0.7, 1.0):
                pts.append([c[0] + math.cos(a) * k * d, c[1] + math.sin(a) * k * d])
                a += self.rnd.uniform(-0.5, 0.5)
            self.thread([list(c)] + pts if n > 6 else pts, wide * 1.2, col, fr, ends=(1.0, 0.3))

    def drips(self, at, n=3, long=0.3, col=BLOOD, wide=0.014, spread=0.1, fr=None):
        """What has run out of a place and down the skin."""
        c = (self.mouth if at == "mouth" else at)[:2]
        for i in range(n):
            x = c[0] + spread * ((i + 0.5) / n * 2 - 1)
            k = long * self.rnd.uniform(0.5, 1.1)
            self.thread([[x, c[1]], [x * 1.03, c[1] - k * 0.5], [x * 1.05, c[1] - k]], wide, col, fr, ends=(0.6, 1.1))
        self.stain((c[0], c[1] - 0.2 * long), spread + 1.5 * wide, 0.35 * long, mul(col, 0.7), 0.55, fr, soft=1.0)

    def bib(self, k=0.85, long=0.7, wide=0.2, col=BLOOD, n=4, top=0.5):
        """Whatever it's been at, all down its front."""
        fr = self.all
        y = next((top - 0.04 * i for i in range(12) if fr.hit(0.001, top - 0.04 * i)), None)
        if y is None:
            return
        self.stain((0, y - 0.35 * long), wide, 0.5 * long, col, k, fr, soft=0.7, window=0.6)
        for i in range(n):
            x = wide * ((i + 0.5) / n * 2 - 1)
            a = y - (0.4 + 0.25 * self.rnd.random()) * long
            self.thread([[x, a], [x * 1.05, a - (0.35 + 0.4 * self.rnd.random()) * long]], 0.02, mul(col, 0.9), fr,
                        ends=(1.0, 0.7))

    def gloves(self, col=BLOOD, k=0.85, up=0.6, which=(0, 1)):
        """Its hands steeped in something, to `up` of the way to the elbow."""
        for a in which:
            if a >= len(self.arms):
                continue
            hand, c = self.hands[a], self.arms[a]
            fore = c[c.index(hand) - 1] if c.index(hand) else hand
            vs = [v.p for v in self.o.verts({hand}) if not v.keep] or [self.o.limbs[hand].j]
            mid = self.hd.to(mul([sum(p[k] for p in vs) for k in range(3)], 1 / len(vs)))
            j, e = self.hd.to(self.o.limbs[hand].j), self.hd.to(self.o.limbs[fore].j)
            r = length(sub(mid, j)) + up * length(sub(e, j))
            self.stains.append(Stain(Pit(self.hd, mid, r, r), col, k, 0.35, r, limbs=set(c[c.index(fore):])))

    def guts(self, hole, n=2, long=0.5, r=0.035, col=(150, 62, 58)):
        """What was in it, hanging out."""
        if not hole:
            return
        fr = hole.fr
        for i in range(n):
            x = 0.7 * ((i + 0.5) / n * 2 - 1)
            k = long * self.rnd.uniform(0.75, 1.15)
            a, b = hole.inside(x * 0.6, -0.2, hole.depth * 0.6), hole.inside(x, -0.95)
            pts, limbs = [a, [b[0], b[1], b[2] + 1.3 * r]], [hole.limb, hole.holds(b)]
            for d, w in ((0.45, 0.9), (0.8, 1.15), (1.0, 0.7)):
                q = [b[0] + (0.1 * math.sin(6 * d + 2 * i)) * w * long, b[1] - k * d]
                hit = fr.hit(*q)
                pts.append([*q, (hit[0] if hit else pts[-1][2] - r) + 1.1 * r])
                limbs.append(self.peg(hit) if hit else limbs[-1])
            self.horn(pts, [r * 0.8, r, r * 1.1, r, 0], cols=[mul(col, 0.4), col, mul(col, 0.8), col, mul(col, 0.6)], fr=fr, n=4,
                      limbs=limbs, sore=0)

    def boils(self, spots, r=0.04, col=(196, 176, 96), base=(96, 24, 26), fr=None):
        """Swellings come to a head, at each of those (right, up) or (right, up, how big)."""
        fr = fr or self.hd
        for s in spots:
            hit = fr.hit(s[0], s[1])
            if not hit:
                continue
            k = r * (s[2] if len(s) > 2 else self.rnd.uniform(0.7, 1.2))
            a, b, c = (fr.to(v.p) for v in hit[2])
            n = unit(cross(sub(b, a), sub(c, a)))
            x = unit(cross(n, [0.0, 1.0, 0.0] if abs(n[1]) < 0.8 else [1.0, 0.0, 0.0]))
            y, limb, at = cross(n, x), self.peg(hit), [s[0], s[1], hit[0]]
            g = self.paint(limb)
            low, high = [], []
            for i in range(5):
                w = 2 * math.pi * (i + self.rnd.random() * 0.4) / 5
                o = add(mul(x, math.cos(w)), mul(y, math.sin(w)))
                lit = 0.8 + 0.2 * o[1]
                low.append(self.dot(fr.out(add(at, add(mul(o, k), mul(n, -0.25 * k)))), mul(base, lit), limb))
                high.append(self.dot(fr.out(add(at, add(mul(o, 0.62 * k), mul(n, 0.5 * k)))), mul(lerp(base, col, 0.75), lit),
                                     limb))
            end = self.dot(fr.out(add(at, mul(n, 0.75 * k))), col, limb)
            for i in range(5):
                g.tris += [[low[i - 1], low[i], high[i]], [low[i - 1], high[i], high[i - 1]], [high[i - 1], high[i], end]]
            self.root(at, 1.2 * k, fr, k=0.6)

    def crack(self, a, b, n=5, wide=0.011, col=(12, 6, 6), fr=None):
        """A crack in it from a to b, as if it were china."""
        pts = []
        for i in range(n + 1):
            j = 0 if i in (0, n) else self.rnd.uniform(-0.05, 0.05)
            pts.append([a[0] + (b[0] - a[0]) * i / n + j, a[1] + (b[1] - a[1]) * i / n + j * 0.6])
        self.thread(pts, wide, col, fr, ends=(1.0, 0.35))

    def strands(self, n=7, wide=0.34, top=0.3, long=0.9, col=HAIR, r=0.022, fr=None, out=0.06):
        """Wet hair, hanging in front of it."""
        fr = fr or self.hd
        for i in range(n):
            x = wide * ((i + 0.5) / n * 2 - 1) + self.rnd.uniform(-0.03, 0.03)
            k = long * self.rnd.uniform(0.7, 1.15)
            y = next((top - 0.04 * j for j in range(12) if fr.hit(x * 0.8, top + 0.04 - 0.04 * j)), top - 0.4)
            z = fr.surface((x * 0.8, y))[2]
            self.horn([[x * 0.8, y + 0.02, z - 0.05], [x, y - k * 0.45, z + out], [x * 1.08, y - k, z + out * 0.4]],
                      [r, r, 0], col, fr=fr, n=3, sore=0)

    def legs(self, n=2, long=1.0, r=0.045, col=(24, 16, 18), y=0.25, fr=None, step=0.22):
        """A spider's legs, out of its back, n to each side."""
        v = (fr or self.all).view(180)
        for i in range(n):
            h = y - step * i
            hit = v.hit(0.001, h)
            z, limb = (hit[0], self.peg(hit)) if hit else (0.0, self.torso)
            up = 0.55 - 0.45 * i
            for s in (-1, 1):
                self.horn([[s * 0.06, h, z - 0.08], [s * 0.75 * long, h + up * long, z + 0.35 * long],
                           [s * 1.25 * long, h - 0.15 * long, z + 0.1], [s * 1.45 * long, h - 0.95 * long, z - 0.25 * long]],
                          [r, r * 0.8, r * 0.6, 0], col, fr=v, n=3, limbs=[limb] * 4)

    def reach(self, pts, r=0.04, col=None, fr=None, limb=None, hand=0.16, n=4, grip=0.5):
        """Somebody else's arm, out of somewhere in it and through those points, its fingers hooked by `grip`."""
        fr = fr or self.all
        limb = self.holds(fr, pts[0]) if limb is None else limb
        self.horn(pts, [r] + [0.8 * r] * (len(pts) - 2) + [r], col, fr=fr, limbs=[limb] * len(pts))
        d = unit(sub(pts[-1], pts[-2]))
        x = unit(cross(d, [0.0, 0.0, 1.0] if abs(d[2]) < 0.8 else [0.0, 1.0, 0.0]))
        y = cross(x, d)
        for i in range(n):
            a = (i + 0.5) / n * 2 - 1
            p = add(pts[-1], mul(x, 0.8 * r * a))
            q = add(p, mul(unit(add(d, mul(x, 0.5 * a))), 0.55 * hand))
            end = add(add(q, mul(add(d, mul(x, 0.5 * a)), 0.35 * hand)), mul(y, -grip * hand))
            self.horn([add(p, mul(d, -0.3 * r)), q, end], [0.34 * r, 0.3 * r, 0], col, fr=fr, n=3, limbs=[limb] * 3, sore=0)

    def palm_eyes(self, r=0.09, iris=(150, 20, 10), **kw):
        """An eye in each hand."""
        for h in self.hands:
            ps = [self.hd.to(v.p) for v in self.o.verts({h}) if not v.keep]
            if ps:
                c = [sum(p[k] for p in ps) / len(ps) for k in range(3)]
                palm = self.hd.view()
                palm.limbs = {h}
                hit = palm.hit(*c[:2])
                if hit:
                    c[2] = hit[0]
                else:  # (it holds something) on what shows of it nearest to there
                    c = min((mul(add(add(f[4], f[5]), f[6]), 1 / 3) for f in palm.faces() if not f[9][0].keep),
                            key=lambda q: math.hypot(q[0] - c[0], q[1] - c[1]), default=c)
                self.eyeball(c[:2] if hit else c, r, (0, 0), iris, fr=palm, limb=h, out=0.7, seg=6, **kw)

    def nails(self, pts, long=0.16, r=0.018, col=(104, 88, 80), fr=None):
        """Things driven into it: rusty, with a round head that's been hammered."""
        fr = fr or self.hd
        for x, y in pts:
            if not fr.hit(x, y):
                continue
            z = fr.surface((x, y))[2]
            a, b = [x, y, z - 0.05], [x * 1.15, y + 0.03, z + long]
            self.horn([a, b], [r, r], mul(col, 0.7), fr=fr, n=3)
            d = unit(sub(b, a))
            limbs = [self.holds(fr, (x, y))] * 3
            self.horn([b, add(b, mul(d, 0.5 * r)), add(b, mul(d, 0.8 * r))], [2.3 * r, 2.0 * r, 0], fr=fr, n=6, limbs=limbs,
                      cols=[mul(col, 0.55), col, mul(col, 1.7)], sore=0)

    def back_face(self, y=0.0, r=0.1, iris=(150, 20, 10), wide=0.2, n=8, bend=0.1):
        """Another face, on the back of its head."""
        v = self.hd.view(180)
        for x in (-1, 1):
            self.eyeball((x * wide * 0.8, y + 0.14), r, (0, 0), iris, pupil=0.25, out=0.6, fr=v, seg=6)
        self.grin(self.pit((0, y - 0.12), wide, wide * 0.4, bend=bend, depth=0.12, fr=v), n)

    def strings(self, long=2.4, r=0.012, col=(170, 160, 140)):
        """What it's worked by: from its head and hands to somewhere over it, which stays where it is as they move."""
        up = self.torso
        while self.o.limbs[up].parent >= 0 and self.o.limbs[self.o.limbs[up].parent].dl:
            up = self.o.limbs[up].parent
        top = [(self.head, [0, 0.45, 0], 0.3)]  # (from inside the head: a hat can flop out from under it)
        for h in self.hands:
            top.append((h, self.hd.to(self.o.limbs[h].j), 0.05))
        for limb, p, down in top:
            self.horn([add(p, [0, -down, 0]), [0.5 * p[0], 0.45 + long, 0.5 * p[2]]], [r, r], col, n=3, limbs=[limb, up],
                      sore=0)

    # ---- putting it together -----------------------------------------------------------------------------------------
    @property
    def trunk(self):
        """What the head hangs from: the nearest limb above it that has anything to it."""
        i = self.o.limbs[self.head].parent
        while i >= 0 and (not self.o.limbs[i].dl or i in self.skull):
            i = self.o.limbs[i].parent
        return i if i >= 0 else self.torso

    def joins(self, own=False):
        """If its head is one piece with its body already. own: by the skin the game gave it."""
        return any(len({v.limb in self.skull for v in t}) > 1 for m in self.meshes() for g in m.groups for t in g.tris
                   if not (own and (g.paint or t[0].keep)))

    def tether(self, r=0.075, down=0.3, up=0.12):
        """What still holds its head on should it leave its neck, for the ones whose head was only ever stood there.
        Inside, and out of sight until then."""
        m = next((m for m in self.meshes({self.head}) if m.main), None)
        if self.joined or not m or not m.flex or self.trunk == self.head or self.trunk not in self.o.order[self.skel]:
            return
        if self.joins():
            return
        jo = self.hd.to(self.o.limbs[self.head].j)
        d = unit(sub(self.hd.to(self.all.c), jo), (0, -1, 0))
        a, b = add(jo, mul(d, down)), add(jo, [0, up, 0])
        pts = [a, lerp(a, jo, 0.5), lerp(a, jo, 0.95), b]
        self.horn(pts, [r, r * 0.8, r, r * 0.7], cols=[(60, 12, 14), (120, 32, 32), (90, 20, 22), (60, 12, 14)],
                  limbs=[self.trunk] * 2 + [self.head] * 2, n=5, sore=0)

    def crumbs(self):
        """What the cutting has left hanging on nothing goes too."""
        cut = {id(t) for t in self.scraps}
        tris = [t for m in self.meshes() for g in m.groups if not g.paint for t in g.tris if not t[0].keep]
        gone = {id(t) for _, p in pieces(tris) if len(p) < 7 and len(p) < 0.1 * len(tris) and any(id(t) in cut for t in p)
                for t in p}
        for m in self.meshes() if gone else ():
            for g in m.groups:
                g.tris = [t for t in g.tris if id(t) not in gone]

    def house(self):
        """In a skeleton whose limbs are each drawn on their own joint and no other, what's bound to another limb goes
        and is drawn with that one."""
        for m in [m for m in self.meshes() if not m.flex]:
            sofar = []
            for g in list(m.groups):
                sofar += g.cmds
                mine, out = [], {}
                for t in g.tris:
                    limb = max((v.limb for v in t), key=[v.limb for v in t].count)
                    if any(v.limb != limb for v in t):
                        t = [v.copy() for v in t]
                        for v in t:
                            v.limb = limb
                    if limb == m.limb:
                        mine.append(t)
                    else:
                        out.setdefault(limb, []).append(t)
                g.tris = mine
                for limb, ts in out.items():
                    if g.paint:
                        prim = next((c for c in g.cmds if c.startswith("gsDPSetPrimColor")), None)
                        self.paint(limb, [int(x) for x in prim[:-1].split(",")[2:5]] if prim else None, g.far).tris += ts
                    else:
                        h = Group(list(sofar), (g.tex, g.size, g.wrap, g.lit, g.xlu))
                        h.tris = ts
                        next(x for x in self.meshes({limb}) if x.main).groups.append(h)

    def tinge(self, v, seen):
        """What the stains come to at a vertex: (r, g, b, how much of it)."""
        k = (key(v.p), round(v.n[0], 1), round(v.n[1], 1), round(v.n[2], 1), v.limb)
        if k not in seen:
            c, a = [0.0, 0.0, 0.0], 0.0
            for s in self.stains:
                x = s.at(v.p, v.n, v.limb)
                if x > 0.01:
                    now = x + a * (1 - x)
                    c = [(s.col[i] * x + c[i] * a * (1 - x)) / now for i in range(3)]
                    a = now
            seen[k] = [*c, 255 * a]
        return seen[k]

    def overlay(self, m, tris, mode):
        """Those triangles drawn last over a mesh, as see-through as their points are."""
        g = Group(["gsDPPipeSync()", "gsDPSetCombineLERP(0, 0, 0, SHADE, 0, 0, 0, SHADE, 0, 0, 0, COMBINED, 0, 0, 0, COMBINED)",
                   "gsDPSetRenderMode(G_RM_PASS, %s)" % mode, "gsSPSetGeometryMode(G_CULL_BACK)",
                   "gsSPClearGeometryMode(G_FOG | G_LIGHTING | G_TEXTURE_GEN | G_TEXTURE_GEN_LINEAR)"],
                  (None, (32, 32), ("", ""), False, True))
        g.paint, g.tris = True, tris
        self.add(m, g)
        return g

    def add(self, m, g):
        """Something more for a mesh to draw, after the rest."""
        m.groups.append(g)
        if m.tail[:len(AFTER)] != AFTER:
            m.tail = AFTER + m.tail

    def wash(self):
        """The stains, over whatever skin is under them: on the same points as it, so they can't come away from it."""
        seen, limbs = {}, set(self.limbs)

        def dye(t, more):
            cs = [self.tinge(v, seen) for v in t]
            mids = [None] * 3
            for i in range(3 if more else 0):
                a, b = t[i], t[(i + 1) % 3]
                far = length(sub(a.p, b.p)) / self.hd.h
                if a.limb == b.limb and far > 0.12:
                    v = mix(a, b, 0.5)
                    if far * abs(self.tinge(v, seen)[3] - (cs[i][3] + cs[(i + 1) % 3][3]) / 2) > SPLIT:
                        mids[i] = v  # it isn't even between those two
            if any(mids):
                return [x for s in split(t, mids) for x in dye(s, more - 1)]
            n = length(cross(sub(t[1].p, t[0].p), sub(t[2].p, t[0].p))) / (2 * self.hd.h ** 2)
            if n * sum(c[3] for c in cs) < FAINT:
                return []
            out = [v.copy() for v in t]
            for v, c in zip(out, cs):
                v.c, v.uv, v.keep = list(c), [0, 0], True
            return [out]
        for m in list(self.meshes(limbs)):
            tris = [x for g in m.groups if not g.paint and not g.xlu and not g.holes for t in g.tris for x in dye(t, 3)]
            if tris:
                self.overlay(m, tris, "G_RM_AA_ZB_XLU_DECAL2").fine = True
        for fr, q, r, c, limb in self.glows:
            m = next((m for m in self.meshes({limb}) if m.main), None) or next(self.meshes({self.head}))
            mid = self.dot(fr.out([q[0], q[1], q[2] + 0.004]), c, limb)
            ring = [self.dot(fr.out([q[0] + r * math.cos(i * math.pi / 3), q[1] + r * math.sin(i * math.pi / 3), q[2] + 0.004]), c,
                             limb) for i in range(6)]
            mid.c[3] = 150
            for v in ring:
                v.c[3] = 0
            self.overlay(m, [[mid, ring[i - 1], ring[i]] for i in range(6)], "G_RM_AA_ZB_XLU_SURF2")

    def plain(self):
        """What's painted on each mesh, but for what's only for near or far off."""
        for m in [m for m in self.meshes() if m.main]:
            for g in [g for g in m.groups if g.paint and not (g.xlu or g.fine or g.far)]:
                yield m, g, [t for t in g.tris if t[0].keep in (EDGE, LIP, BACK, END)], [
                    (n > FINE * self.hd.h ** 2 or ts[0][0].keep == ALWAYS, ts) for n, ts in pieces(
                        [t for t in g.tris if t[0].keep not in (EDGE, LIP, BACK, END)])]

    def lids(self):
        """The holes as they are from far off: straight from the edge to the bottom, unless there's something in there
        that would be lost behind that."""
        inside = [t for _, _, _, bits in self.plain() for big, ts in bits if big for t in ts]
        inside += [t for m in self.meshes() for g in m.groups if not g.paint for t in g.tris if t[0].keep]
        inside = [p for t in inside for p in (*(v.p for v in t), mul(add(add(t[0].p, t[1].p), t[2].p), 1 / 3))]
        for m, g, walls, _ in list(self.plain()):
            holes, a = {}, None
            for t in walls:  # round each in turn, as pit() put them
                if t[0].keep == t[1].keep == EDGE:
                    a = t[:2]
                elif t[2].keep == END and a:
                    holes.setdefault(key(t[2].p), []).append((*a, *t))
                    a = None
            for hole in holes.values():
                mid = mul([sum(b[0].p[i] for b in hole) for i in range(3)], 1 / len(hole))
                down = sub(hole[0][4].p, mid)
                x = unit(cross(down, sub(hole[0][0].p, mid)))
                y = unit(cross(down, x))
                ring = [(dot(sub(b[0].p, mid), x), dot(sub(b[0].p, mid), y)) for b in hole]
                lost = False
                for p in inside:
                    d = sub(p, mid)
                    k, q = 1 - dot(d, down) / dot(down, down), (dot(d, x), dot(d, y))
                    if 0 < k < 0.95 and within(ring, q) and not within(ring, (q[0] / k, q[1] / k)):
                        lost = True
                        break
                far = self.paint(m.limb, far=True)
                for b in hole:
                    a0, a1, b0, b1, end = [v.copy() for v in b]
                    far.tris += [[a0, a1, b1], [a0, b1, b0], [b0, b1, end]] if lost else [[a0, a1, end]]

    def finer(self):
        """Puts what's only drawn from near on its own: the insides of the holes, and the smallest and thinnest of what's
        been added, its teeth and nails and veins."""
        for m, g, few, bits in list(self.plain()):
            few += [t for big, ts in bits if not big for t in ts]
            if few:
                h = Group(list(g.cmds), (g.tex, g.size, g.wrap, g.lit, g.xlu))
                h.paint, h.fine, h.tris = True, True, few
                g.tris = [t for big, ts in bits if big for t in ts]
                self.add(m, h)
        for m in self.meshes():
            m.groups = [g for g in m.groups if g.tris or not g.paint]

    def finish(self):
        self.tether()
        for m in self.meshes():
            for g in m.groups:
                g.tris = [t for t in g.tris if t]
        self.crumbs()
        self.lids()
        self.house()
        self.o.renormal(self.touched)
        self.finer()
        self.wash()


def pieces(tris):
    """Those triangles by what they're joined up into: (how big it is all round, its triangles)."""
    up, out = {}, {}

    def top(k):
        while up.setdefault(k, k) != k:
            up[k] = k = up[up[k]]
        return k
    for t in tris:
        for v in t[1:]:
            up[top(key(v.p))] = top(key(t[0].p))
    for t in tris:
        out.setdefault(top(key(t[0].p)), []).append(t)
    return [(sum(length(cross(sub(t[1].p, t[0].p), sub(t[2].p, t[0].p))) / 2 for t in ts), ts) for ts in out.values()]


def mix(a, b, k):
    """The vertex k of the way from a to b, the same whichever way round they are given."""
    if key(b.p) < key(a.p):
        a, b, k = b, a, 1 - k
    v = (a if k < 0.5 else b).copy()
    v.p, v.n, v.uv = lerp(a.p, b.p, k), unit(lerp(a.n, b.n, k), a.n), [a.uv[i] + (b.uv[i] - a.uv[i]) * k for i in (0, 1)]
    v.c = [a.c[i] + (b.c[i] - a.c[i]) * k for i in range(4)]
    return v


def blend(t, w):
    """The vertex at those weights of a triangle's corners."""
    on = [i for i in range(3) if w[i] > 0.02]
    if len(on) == 1:
        return t[on[0]].copy()
    if len(on) == 2:
        return mix(t[on[0]], t[on[1]], w[on[1]] / (w[on[0]] + w[on[1]]))
    v = t[max(on, key=lambda i: w[i])].copy()
    v.p = [sum(t[i].p[k] * w[i] for i in on) for k in range(3)]
    v.n = unit([sum(t[i].n[k] * w[i] for i in on) for k in range(3)], v.n)
    v.uv = [sum(t[i].uv[k] * w[i] for i in on) for k in (0, 1)]
    v.c = [sum(t[i].c[k] * w[i] for i in on) for k in range(4)]
    return v


def dots(t):
    """Points all over a triangle, and the weights they're at."""
    for i in range(6):
        for j in range(6 - i):
            w = (i / 5, j / 5, (5 - i - j) / 5)
            yield w, [t[0].p[k] * w[0] + t[1].p[k] * w[1] + t[2].p[k] * w[2] for k in range(3)]


def around(p, tris):
    """How far round a point they close: 1 inside something whole, 0 outside it, between the two where it has a hole."""
    s = 0.0
    for t in tris:
        a, b, c = (sub(v.p, p) for v in t)
        x, y, z = length(a), length(b), length(c)
        s += math.atan2(dot(a, cross(b, c)), x * y * z + dot(a, b) * z + dot(b, c) * x + dot(c, a) * y)
    return abs(s) / (2 * math.pi)


def off_skin(p, tris):
    """How far a point is from the nearest of them."""
    best = 1e9
    for t in tris:
        a, b, c = (v.p for v in t)
        n = unit(cross(sub(b, a), sub(c, a)))
        d = dot(sub(p, a), n)
        q = sub(p, mul(n, d))
        if abs(d) < best and all(dot(cross(sub(v, u), sub(q, u)), n) >= 0 for u, v in ((a, b), (b, c), (c, a))):
            best = abs(d)
        for u, v in ((a, b), (b, c), (c, a)):
            e = sub(v, u)
            k = max(0.0, min(1.0, dot(sub(p, u), e) / (dot(e, e) or 1.0)))
            best = min(best, length(sub(p, add(u, mul(e, k)))))
    return best


def snug(at, want, t, tris, r):
    """Where what grows from the skin at `at` (on t, one of tris) is to start, if it's r thick there: at want, if it's
    under the skin there. If not (a thumb has air on both sides), straight into the flesh from where it comes out."""
    if around(want, tris) > 0.5 or off_skin(want, tris) < 0.35 * r:
        return want
    n = unit(cross(sub(t[1].p, t[0].p), sub(t[2].p, t[0].p)))
    ways = [add(at, mul(n, s * r * k)) for k in (0.5, 1.0, 1.5, 2.0) for s in (-1, 1)]
    mid = [sum(v.p[k] for v in t) / 3 for k in range(3)]  # (if it's open, or only a sheet: in from its edge at least)
    return max([(min(off_skin(p, tris), r) - 0.1 * length(sub(p, at)), p) for p in ways if around(p, tris) > 0.5]
               or [(0, lerp(at, mid, 0.4))])[1]


def left_of(p, q, v):
    """How far to the left of p to q a point is (twice the area of the three)."""
    return (q[0] - p[0]) * (v[1] - p[1]) - (q[1] - p[1]) * (v[0] - p[0])


def weights(t, q):
    a, b, c = t
    d = left_of(a, b, c)
    u, v = left_of(b, c, q) / d, left_of(c, a, q) / d
    w = [max(0.0, u), max(0.0, v), max(0.0, 1 - u - v)]
    return [x / sum(w) for x in w]


def bore(t, shape):
    """A flat triangle with a shape cut out of it, both anticlockwise. (the outlines of what's left, points of what's
    gone with how deep they are), or None if it's missed."""
    n, runs, run, whole = len(shape), [], None, 0
    lo, hi = [min(q[k] for q in t) for k in (0, 1)], [max(q[k] for q in t) for k in (0, 1)]
    if any(max(q[k] for q in shape) < lo[k] or min(q[k] for q in shape) > hi[k] for k in (0, 1)):
        return None
    parts = []
    for i in range(n):  # the bits of its edge that are in the triangle
        p, q = shape[i], shape[(i + 1) % n]
        k0, k1, in0, in1 = 0.0, 1.0, None, None
        for e in range(3):
            a, b = left_of(t[e], t[(e + 1) % 3], p), left_of(t[e], t[(e + 1) % 3], q)
            if a < 0 and b < 0:
                k0 = 2
                break
            if a < 0 or b < 0:
                k = a / (a - b)
                if a < 0 and k > k0:
                    k0, in0 = k, e
                elif b < 0 and k < k1:
                    k1, in1 = k, e
        parts.append((k0, k1, in0, in1) if k0 < k1 else None)

    def along(i, k, e):
        """A point where it crosses the triangle's edge e (or the corner, if it's as good as there), and how far round
        the triangle it crosses."""
        p, q = shape[i], shape[(i + 1) % n]
        v = [p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k]
        a, b = t[e], t[(e + 1) % 3]
        s = ((v[0] - a[0]) * (b[0] - a[0]) + (v[1] - a[1]) * (b[1] - a[1])) / ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2)
        c = 0.0 if s < 0.02 else 1.0 if s > 0.98 else s
        return [a[0] + (b[0] - a[0]) * c, a[1] + (b[1] - a[1]) * c], (e + s) % 3
    if all(parts) and all(p[2] is None and p[3] is None for p in parts):  # all of it's in there
        ring = [list(q) for q in reversed(shape)]
        i, j = min(((i, j) for i in range(3) for j in range(n) if not any(
            left_of(t[i], ring[j], ring[k - 1]) * left_of(t[i], ring[j], ring[k]) < 0 and
            left_of(ring[k - 1], ring[k], t[i]) * left_of(ring[k - 1], ring[k], ring[j]) < 0
            for k in range(n) if j not in (k, (k - 1) % n))),
            key=lambda x: math.hypot(t[x[0]][0] - ring[x[1]][0], t[x[0]][1] - ring[x[1]][1]), default=(0, 0))
        out = [[list(t[(i + k) % 3][:2]) for k in (0, 1, 2, 0)] + [ring[(j + k) % n] for k in range(n + 1)]]
        return out, deep(t, shape)
    for i in range(n):  # each run of its edge from where it comes in to where it goes out
        if parts[i] and parts[i][2] is not None:
            p, s = along(i, parts[i][0], parts[i][2])
            run, k = [p], i
            while parts[k % n] and parts[k % n][3] is None and k < i + n:
                run.append(list(shape[(k + 1) % n]))
                k += 1
            if parts[k % n] and parts[k % n][3] is not None:
                q, e = along(k % n, parts[k % n][1], parts[k % n][3])
                runs.append((s, e, run + [q]))
    if not runs:
        c = [sum(q[k] for q in t) / 3 for k in (0, 1)]
        return ([], [c + [sum(q[2] for q in t) / 3]]) if within(shape, c) else None
    out, left = [], set(range(len(runs)))
    while left:
        first = i = min(left)
        loop = []
        while True:
            left.discard(i)
            s, _, run = runs[i]
            loop += run[::-1]
            j = min(range(len(runs)), key=lambda x: (runs[x][1] - s) % 3 or 3)  # round to where the next one goes out
            far = (runs[j][1] - s) % 3 or 3
            loop += [list(t[c % 3][:2]) for c in range(int(s) + 1, int(s) + 4) if 1e-9 < c - s < far - 1e-9]
            if j == first or j not in left:
                break
            i = j
        tidy = [q for k, q in enumerate(loop) if math.hypot(q[0] - loop[k - 1][0], q[1] - loop[k - 1][1]) > 1e-7]
        if len(tidy) > 2:
            out.append(tidy)
    return out, deep(t, [q for _, _, r in runs for q in r])


def deep(t, qs):
    """Those points of a triangle's plane, with how deep they are."""
    d = left_of(*t)
    return [[q[0], q[1], (left_of(t[1], t[2], q) * t[0][2] + left_of(t[2], t[0], q) * t[1][2] +
                          left_of(t[0], t[1], q) * t[2][2]) / d] for q in qs]


def within(shape, q):
    """If a point is in a flat shape."""
    odd = False
    for i in range(len(shape)):
        a, b = shape[i - 1], shape[i]
        if (a[1] > q[1]) != (b[1] > q[1]) and q[0] < (b[0] - a[0]) * (q[1] - a[1]) / (b[1] - a[1]) + a[0]:
            odd = not odd
    return odd


def ears(ps):
    """A flat shape, anticlockwise, as triangles by number: the least thin it can find."""
    left, out = list(range(len(ps))), []

    def far(i, j):
        return (ps[i][0] - ps[j][0]) ** 2 + (ps[i][1] - ps[j][1]) ** 2
    while len(left) > 3:
        best = None
        for n in range(len(left)):
            i, j, k = left[n - 1], left[n], left[(n + 1) % len(left)]
            a = left_of(ps[i], ps[j], ps[k])
            if a <= 1e-10:
                continue
            q = a / max(far(i, j), far(j, k), far(k, i))
            if (best is None or q > best[0]) and not any(
                    min(left_of(ps[i], ps[j], ps[m]), left_of(ps[j], ps[k], ps[m]), left_of(ps[k], ps[i], ps[m])) > -1e-10
                    for m in left if m not in (i, j, k) and ps[m] not in (ps[i], ps[j], ps[k])):
                best = (q, n, (i, j, k))
        if best is None:  # (nothing but a sliver)
            best = (0, min(range(len(left)), key=lambda n: abs(left_of(ps[left[n - 1]], ps[left[n]], ps[left[(
                n + 1) % len(left)]]))), None)
        if best[2]:
            out.append(best[2])
        left.pop(best[1])
    if left_of(ps[left[0]], ps[left[1]], ps[left[2]]) > 1e-10:
        out.append(tuple(left))
    return out


def split(t, mids):
    """A triangle cut at the middles of the edges (01, 12, 20) that have one."""
    n = sum(m is not None for m in mids)
    if n == 0:
        return [t]
    while (n == 1 and mids[0] is None) or (n == 2 and mids[2] is not None):
        t, mids = t[1:] + t[:1], mids[1:] + mids[:1]
    a, b, c = t
    if n == 1:
        out = [[a, mids[0], c], [mids[0], b, c]]
    elif n == 2:
        out = [[mids[0], b, mids[1]], [a, mids[0], mids[1]], [a, mids[1], c]]
    else:
        out = [[a, mids[0], mids[2]], [mids[0], b, mids[1]], [mids[2], mids[1], c], [mids[0], mids[1], mids[2]]]
    return [[v.copy() for v in x] for x in out]
