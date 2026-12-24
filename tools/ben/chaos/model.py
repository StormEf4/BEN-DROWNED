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

    def hit(self, x, y):
        """The front-most triangle at (right, up): (depth, group, triangle, its weights), or None."""
        best = None
        for m in self.m.meshes(self.limbs):
            for g in m.groups:
                if g.paint:
                    continue
                for t in g.tris:
                    a, b, c = (self.to(v.p) for v in t)
                    d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
                    if d < 1e-7:  # edge on, or facing away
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
    """A hole that was cut: where its rim is, for what goes round or into it."""

    def __init__(self, fr, at, rx, ry, turn, bend, rim):
        self.fr, self.at, self.rx, self.ry, self.bend = fr, at, rx, ry, bend
        self.ct, self.st = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        self.rim = sorted((math.atan2(*reversed(self.norm(fr.to(p)))), fr.to(p)) for p in rim)

    def norm(self, q):
        """(x, y) in the hole, its rim being 1 from the middle."""
        x, y = q[0] - self.at[0], q[1] - self.at[1]
        x, y = x * self.ct + y * self.st, y * self.ct - x * self.st
        return [x / self.rx, (y - self.bend * (x / self.rx) ** 2) / self.ry]

    def edge(self, a):
        """The rim at an angle (degrees, 0 is right and 90 up)."""
        a = math.radians(a)
        a = math.atan2(math.sin(a), math.cos(a))
        rim = self.rim
        for i in range(len(rim)):
            a0, p0 = rim[i - 1]
            a1, p1 = rim[i]
            if i == 0:
                a0 -= 2 * math.pi
            for turn in (0, 2 * math.pi):
                if a0 <= a - turn <= a1 or a0 <= a + turn <= a1:
                    at = a - turn if a0 <= a - turn <= a1 else a + turn
                    return lerp(p0, p1, (at - a0) / max(a1 - a0, 1e-6))
        return list(rim[0][1])

    def inside(self, x, y, back=0.0):
        """A point in the opening: x, y from -1 to 1."""
        up = math.degrees(math.acos(max(-1, min(1, x))))
        q = lerp(self.edge(-up), self.edge(up), (y + 1) / 2)
        return [q[0], q[1], q[2] - back]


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
        self.pits, self.painted = [], {}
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
        if vs:
            lo, hi = min(p[1] for p in vs), max(p[1] for p in vs)
            c = [sum(p[k] for p in vs) / len(vs) for k in range(3)]
            hd = self.hd
            x = dot(sub(c, hd.c), hd.r)
            c = sub(c, mul(hd.r, x)) if abs(x) < 0.15 * (hi - lo) else c
            self.bd = Frame(self, [c[0], (lo + hi) / 2, c[2]], hd.r, hd.u, hd.f, max(hi - lo, 1.0), {self.torso})
        else:
            self.bd = self.hd

    def limb(self, n):
        return self.base + n - 1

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

    def squeeze(self, k, y0=-9, y1=9, soft=0.15, z=1.0):
        """Narrower (or wider) between two heights."""
        def fn(q):
            w = smooth((q[1] - y0) / soft + 1) * smooth((y1 - q[1]) / soft + 1)
            return [q[0] * (1 + (k - 1) * w), q[1], q[2] * (1 + (z - 1) * w)]
        self.move(fn)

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
    def paint(self, limb):
        """The part of a limb's mesh in plain colours: unlit, so as bright at night."""
        mesh = next((m for m in self.meshes({limb})), None)
        if mesh is None:
            mesh = next(self.meshes({self.head}))
        if id(mesh) not in self.painted:
            lit = mesh.groups[0].lit
            g = Group(["gsDPPipeSync()", "gsDPSetCombineLERP(0, 0, 0, SHADE, 0, 0, 0, 1, 0, 0, 0, SHADE, 0, 0, 0, 1)",
                       "gsDPSetRenderMode(G_RM_FOG_SHADE_A, G_RM_AA_ZB_OPA_SURF2)",
                       "gsSPClearGeometryMode(G_CULL_BACK | G_LIGHTING | G_TEXTURE_GEN | G_TEXTURE_GEN_LINEAR)"],
                      (None, (32, 32), ("", ""), False, False))
            g.paint = True
            mesh.groups.insert(0, g)
            mesh.groups[1].cmds = ["gsDPPipeSync()", "gsSPSetGeometryMode(G_CULL_BACK%s)" % (
                " | G_LIGHTING" if lit else "")] + mesh.groups[1].cmds
            self.painted[id(mesh)] = g
        return self.painted[id(mesh)]

    def holds(self, fr, q):
        """The limb whose flesh is at that place, for what is stuck there to move with."""
        hit = fr.hit(q[0], q[1])
        if hit and (len(q) < 3 or abs(hit[0] - q[2]) < 0.3):
            return max(zip(hit[3], hit[2]), key=lambda x: x[0])[1].limb
        return self.head if fr.limbs & self.skull else min(fr.limbs)

    def dot(self, p, c, limb):
        return Vert(limb, list(p), [0, 0], [0, 1, 0], [c[0], c[1], c[2], 255], True)

    def pit(self, at, rx, ry=None, turn=0, bend=0.0, depth=0.2, sides=9, rim=BLOOD, deep=BLACK, fr=None, taper=0.75,
            window=0.45):
        """A hole cut in the flesh, rx by ry, going in `depth`. bend lifts its ends (a smile) or drops them."""
        fr = fr or self.hd
        ry = ry or rx
        at = fr.surface(at)
        limb = self.holds(fr, at[:2])
        if bend:
            self.refine(at, 1.1 * rx, 0.5 * rx, fr, 2)
        hole = Pit(fr, at, rx, ry, turn, bend, [])
        lim = math.cos(math.pi / sides)
        planes = [(math.cos(2 * math.pi * (i + 0.5) / sides), math.sin(2 * math.pi * (i + 0.5) / sides))
                  for i in range(sides)]
        gone = []
        for m in self.meshes(fr.limbs):
            cut = gone if m.main else []
            for g in m.groups:
                if g.paint:
                    continue
                keep = []
                for t in g.tris:
                    qs = [fr.to(v.p) for v in t]
                    ws = [hole.norm(q) for q in qs]
                    face = ((qs[1][0] - qs[0][0]) * (qs[2][1] - qs[0][1]) - (qs[2][0] - qs[0][0]) * (qs[1][1] - qs[0][1]))
                    if face <= 0 and min(q[2] for q in qs) > at[2] - 0.3 and math.hypot(
                            *(sum(w[i] for w in ws) / 3 for i in (0, 1))) < 0.9:  # the underside of what goes: a nose's, say
                        continue
                    if face <= 0 or max(q[2] for q in qs) < at[2] - window or any(
                            all(w[0] * a + w[1] * b > lim for w in ws) for a, b in planes) or not reaches(ws):
                        keep.append(t)
                        continue
                    poly, left = list(zip(t, ws)), []
                    for a, b in planes:
                        side = [w[0] * a + w[1] * b - lim for _, w in poly]
                        side = [0.0 if abs(s) < 0.03 else s for s in side]
                        ins, outs = [], []
                        for i in range(len(poly)):
                            (v0, w0), s0 = poly[i], side[i]
                            (v1, w1), s1 = poly[(i + 1) % len(poly)], side[(i + 1) % len(poly)]
                            if s0 <= 0:
                                ins.append((v0, w0))
                            if s0 >= 0:
                                outs.append((v0, w0))
                            if s0 * s1 < 0:
                                k = s0 / (s0 - s1)
                                x = (mix(v0, v1, k), [w0[0] + (w1[0] - w0[0]) * k, w0[1] + (w1[1] - w0[1]) * k])
                                ins.append(x)
                                outs.append(x)
                        if any(s > 0 for s in side):
                            left += fan([v for v, _ in outs])
                        if not any(s < 0 for s in side):
                            ins = []
                        poly = ins
                        if len(poly) < 3:
                            break
                    zs = [fr.to(v.p)[2] for v, _ in poly]
                    if len(poly) >= 3 and sum(zs) / len(zs) < at[2] - window:  # the far side of the head
                        keep.append(t)
                        continue
                    keep += left
                    if len(poly) >= 3:
                        cut += fan([v for v, _ in poly])
                g.tris = keep
        edges = {}
        for t in gone:
            for i in range(3):
                a, b = t[i], t[(i + 1) % 3]
                k = frozenset((key(a.p), key(b.p)))
                if len(k) == 2:
                    edges.setdefault(k, []).append((a, b))
        edges = [e[0] for e in edges.values() if len(e) == 1]
        if not edges:
            return None
        pts = [a.p for a, _ in edges] + [b.p for _, b in edges]
        c = mul([sum(p[i] for p in pts) for i in range(3)], 1 / len(pts))
        back = mul(fr.f, -depth * fr.h)
        if all(limb != v.limb for e in edges for v in e):
            limb = edges[0][0].limb
        g = self.paint(limb)
        mid = lerp(rim, deep, 0.7)
        for a, b in edges:
            la, lb = a.limb, b.limb
            a1, b1 = (add(lerp(c, add(p.p, mul(fr.f, dot(sub(c, p.p), fr.f))), taper), mul(back, 0.6)) for p in (a, b))
            ra, rb = self.dot(a.p, rim, la), self.dot(b.p, rim, lb)
            ia, ib = self.dot(a1, mid, la), self.dot(b1, mid, lb)
            g.tris += [[ra, rb, ib], [ra, ib, ia], [ia, ib, self.dot(add(c, back), deep, limb)]]
        hole = Pit(fr, at, rx, ry, turn, bend, pts)
        hole.limb, hole.depth = limb, depth
        self.pits.append(hole)
        return hole

    def sockets(self, r=0.13, ry=None, depth=0.22, glow=None, turn=0, gs=0.012, **kw):
        """Its eyes taken out. glow: a point of light left in the dark."""
        out = []
        self.stare("blank")
        for i, e in enumerate(self.eyes):
            p = self.pit(e[:2], r, ry, turn if i else -turn, depth=depth, **kw)
            out.append(p)
            if glow and p:
                self.spark([e[0], e[1], e[2] - depth * 0.45], gs, glow)
        return out

    def spark(self, q, r, c, fr=None, limb=None):
        """A small thing that shines."""
        fr = fr or self.hd
        limb = self.head if limb is None else limb
        ps = [fr.out([q[0] + r * a, q[1] + r * b, q[2]]) for a, b in ((-1, 0), (0, -1), (1, 0), (0, 1))]
        ps = [self.dot(p, c, limb) for p in ps]
        self.paint(limb).tris += [[ps[0], ps[1], ps[2]], [ps[0], ps[2], ps[3]]]

    def fangs(self, hole, n=9, long=0.09, wide=0.022, col=TEETH, rough=0.5, arc=(0, 360), fwd=0.02, tip=None):
        """Needles all round a hole (or only over an arc of it), pointing in."""
        if not hole:
            return
        fr = hole.fr
        g = self.paint(hole.limb)
        for i in range(n):
            a = arc[0] + (arc[1] - arc[0]) * (i + 0.5) / n
            p, q = hole.edge(a - 1), hole.edge(a + 1)
            t = unit(sub(q, p))
            p = lerp(p, q, 0.5)
            mid = hole.inside(0, 0)
            d = unit([mid[0] - p[0], mid[1] - p[1], 0.0])
            k = long * (1 + rough * self.rnd.uniform(-1, 1))
            b0, b1 = add(p, mul(t, -wide)), add(p, mul(t, wide))
            end = add(add(p, mul(d, k)), [0, 0, fwd])
            root = add(p, [0, 0, -2 * wide])
            vs = [self.dot(fr.out(x), c, hole.limb) for x, c in ((b0, lerp(col, FLESH, 0.4)), (b1, col), (end, tip or col),
                                                                (root, lerp(col, BLACK, 0.5)))]
            g.tris += [[vs[0], vs[1], vs[2]], [vs[1], vs[3], vs[2]], [vs[3], vs[0], vs[2]]]

    def grin(self, hole, n=8, back=0.03, gap=0.12, meet=0.0, col=TEETH, rough=0.12, rows=(1, -1), gum=(92, 24, 26)):
        """Two rows of people's teeth in a hole. meet: how far apart they are held."""
        if not hole:
            return
        g = self.paint(hole.limb)
        for s in rows:
            for i in range(n):
                x0, x1 = -0.94 + 1.88 * (i + gap / 2) / n, -0.94 + 1.88 * (i + 1 - gap / 2) / n
                e = meet + rough * self.rnd.random()
                c = lerp(col, (120, 96, 50), self.rnd.random() * 0.45)
                q = [hole.inside(x0, s, back), hole.inside(x1, s, back), hole.inside(x1 * 0.97, s * e, back),
                     hole.inside(x0 * 0.97, s * e, back)]
                v = [self.dot(hole.fr.out(p), k, hole.limb) for p, k in zip(q, (gum, gum, c, c))]
                g.tris += [[v[0], v[1], v[2]], [v[0], v[2], v[3]]]

    def eyeball(self, at, r=0.09, look=(0, 0), iris=(60, 70, 80), pupil=0.35, iris_r=0.45, white=WHITE, vein=(120, 20, 20),
                out=0.35, fr=None, limb=None, seg=7):
        """An eye without its lids, sticking out by `out` of its radius. look: where it is turned, in degrees."""
        fr = fr or self.hd
        q = fr.surface(at)
        limb = limb if limb is not None else self.holds(fr, q)
        g = self.paint(limb)
        c = [q[0], q[1], q[2] + r * (out - 1)]
        f = spin(spin([0, 0, 1.0], [0, 1.0, 0], look[0]), [1.0, 0, 0], -look[1])
        x = unit(cross([0, 1.0, 0], f))
        y = cross(f, x)

        def ring(pol, col, k=1.0):
            s, d = math.sin(math.radians(pol)) * r * k, math.cos(math.radians(pol)) * r * k
            return [self.dot(fr.out(add(add(c, mul(f, d)), add(mul(x, s * math.cos(a)), mul(y, s * math.sin(a))))), col, limb)
                    for a in (2 * math.pi * i / seg for i in range(seg))]
        rings = [ring(105, lerp(vein, BLACK, 0.5)), ring(66, lerp(white, vein, 0.35)), ring(30, white)]
        for a, b in zip(rings, rings[1:]):
            for i in range(seg):
                j = (i + 1) % seg
                g.tris += [[a[i], a[j], b[j]], [a[i], b[j], b[i]]]
        disc = math.degrees(math.asin(min(0.95, iris_r)))
        for pol, col, k in ((disc, iris, 1.03 + 0.14 * iris_r), (disc * pupil, (2, 2, 2), 1.06 + 0.14 * iris_r)):
            if pol > 0:
                e = ring(pol, col, k)
                g.tris += [[e[0], e[i], e[i + 1]] for i in range(1, seg - 1)]
        if disc < 28:
            g.tris += [[rings[2][0], rings[2][i], rings[2][i + 1]] for i in range(1, seg - 1)]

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
        g = next(g for g in m.groups if g.tris)
        return g, g.tris[0][0].copy()

    def horn(self, pts, radii, col=None, skin=None, limbs=None, fr=None, n=4, cols=None, flat=1.0):
        """A tube through points: a finger, a tongue, a neck, a horn. In a colour, or the skin of somewhere on it."""
        fr = fr or self.hd
        limbs = limbs or [self.holds(fr, pts[0])] * len(pts)
        if col or cols:
            g, v0 = self.paint(limbs[0]), None
        else:
            g, v0 = skin or self.skin()
        rings = []
        for i, p in enumerate(pts):
            d = unit(sub(pts[min(i + 1, len(pts) - 1)], pts[max(i - 1, 0)]))
            x = unit(cross(d, [0.0, 0.0, 1.0] if abs(d[2]) < 0.8 else [0.0, 1.0, 0.0]), (1, 0, 0))
            y = cross(d, x)
            ring = []
            for k in range(n if radii[i] > 0 else 1):
                a = 2 * math.pi * (k + 0.5) / n
                nrm = add(mul(x, math.cos(a)), mul(y, math.sin(a)))
                q = fr.out(add(p, add(mul(x, math.cos(a) * radii[i]), mul(y, math.sin(a) * radii[i] * flat))))
                if v0 is None:
                    c = cols[i] if cols else col
                    ring.append(self.dot(q, mul(c, 0.72 + 0.28 * max(-1, nrm[1] * 0.6 + nrm[2] * 0.6)), limbs[i]))
                else:
                    ring.append(Vert(limbs[i], q, list(v0.uv), unit(fr.dir(nrm)), list(v0.c), True))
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

    def tongue(self, hole, long=0.35, wide=0.05, col=(120, 30, 40), curl=0.0, fwd=0.12):
        """Out of a mouth and down."""
        if hole:
            a = hole.inside(0, -0.3, hole.depth * 0.5)
            b = hole.inside(0, -0.6)
            pts = [a, add(b, [0, 0, fwd * 0.5]), add(b, [curl * 0.4, -long * 0.5, fwd]), add(b, [curl, -long, fwd * 0.8])]
            self.horn(pts, [wide, wide, wide * 0.9, 0], cols=[mul(col, 0.4), col, col, mul(col, 0.7)], fr=hole.fr, n=4,
                      flat=0.45, limbs=[hole.limb] * 4)

    def thread(self, pts, wide=0.008, col=(18, 6, 6), fr=None, lift=0.012, limb=None):
        """A line laid on the skin: a stitch, a crack, a strand."""
        fr = fr or self.hd
        limb = limb if limb is not None else self.holds(fr, pts[0])
        ps = []
        for p in pts:
            if len(p) < 3 and not fr.hit(p[0], p[1]):
                break  # it's run off the edge
            ps.append(add(fr.surface(p), [0, 0, lift]))
        g = self.paint(limb)
        for a, b in zip(ps, ps[1:]):
            d = unit([b[0] - a[0], b[1] - a[1], 0.0])
            s = [-d[1] * wide, d[0] * wide, 0.0]
            v = [self.dot(fr.out(p), col, limb) for p in (add(a, s), sub(a, s), sub(b, s), add(b, s))]
            g.tris += [[v[0], v[1], v[2]], [v[0], v[2], v[3]]]

    def stitch(self, a, b, n=6, tall=0.05, wide=0.008, col=(18, 6, 6), fr=None):
        """A seam from a to b, sewn across."""
        self.thread([[a[0] + (b[0] - a[0]) * i / 4, a[1] + (b[1] - a[1]) * i / 4] for i in range(5)], wide, col, fr)
        d = unit([b[0] - a[0], b[1] - a[1], 0.0])
        for i in range(n):
            p = lerp([*a[:2], 0], [*b[:2], 0], (i + 0.5) / n)
            s = [-d[1] * tall + d[0] * 0.01, d[0] * tall + d[1] * 0.01]
            self.thread([[p[0] - s[0], p[1] - s[1]], [p[0] + s[0], p[1] + s[1]]], wide, col, fr, 0.018)

    # ---- whole limbs -------------------------------------------------------------------------------------------------
    def shift(self, limbs, fn):
        """Those limbs, joints and all, by a function of a point in the game's space."""
        limbs = set(limbs)
        for v in self.o.verts(limbs):
            v.p = fn(v.p)
        for i in limbs:
            self.o.limbs[i].j = fn(self.o.limbs[i].j)

    def bone(self, i, k):
        """The bone from limb i to the next, k times as long, and all that hangs from it further away."""
        lb = self.o.limbs[i]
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

    def fingers(self, n=4, long=0.5, r=0.028, col=None, spread=0.9, hook=0.25, which=(0, 1), joints=True):
        """Fingers as long as you like, from the ends of its hands. Of its own skin, or a colour (claws)."""
        hd = self.hd
        for a in which:
            if a >= len(self.hands):
                continue
            i = self.hands[a]
            j = self.o.limbs[i].j
            tris = self.flesh(i)
            vs = [v.p for t in tris for v in t]
            if not vs:
                continue
            c = mul([sum(p[k] for p in vs) for k in range(3)], 1 / len(vs))
            ax = unit(sub(c, j), (0, -1, 0))
            far = max(dot(sub(p, j), ax) for p in vs)
            s0 = unit(cross(ax, [0.0, 0.0, 1.0]), (1, 0, 0))
            side = max((spin(s0, ax, t) for t in range(0, 180, 30)),
                       key=lambda s: sum(abs(dot(sub(p, c), s)) for p in vs))
            w = max(abs(dot(sub(p, c), side)) for p in vs) * 0.75
            palm = cross(ax, side)
            palm = palm if dot(palm, sub([0, 0, 0], sub(c, self.bd.c))) > 0 else mul(palm, -1)
            root = add(j, mul(ax, 0.72 * far))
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
                b = min((p for t in tris for p in dots(t)), key=lambda p: length(sub(p, b)))
                b = lerp(b, c, 0.12)  # its root just under the skin
                d = unit(add(ax, mul(side, s * spread * 0.4)))
                m = add(b, add(mul(d, ln * 0.55), mul(palm, -hook * 0.3 * ln)))
                e = add(b, add(mul(d, ln), mul(palm, hook * ln)))
                pts = [hd.to(p) for p in ((b, m, e) if joints else (b, e))]
                self.horn(pts, [r, r * 0.85, 0] if joints else [r, 0], col, skin, [i] * len(pts), n=3)

    def neck(self, d=0.4, fwd=0.0, side=0.0, r=0.1, bow=0.0, rings=3, skin=None, col=None):
        """The head carried off on a longer neck: up by d, forward, aside. bow bends the neck on the way."""
        hd = self.hd
        skin = skin or self.skin()
        jo = hd.to(self.o.limbs[self.head].j)
        by = hd.dir([side * hd.h, d * hd.h, fwd * hd.h])
        lim = self.o.limbs[self.torso]
        self.shift(self.skull, lambda p: add(p, by))
        hd.c = add(hd.c, by)
        jo = [jo[0] - side, jo[1] - d, jo[2] - fwd]
        a, b = add(jo, [0, -0.12, -0.02]), add(jo, [side, d + 0.12, fwd])
        pts = [add(lerp(a, b, i / rings), [0, 0, -bow * math.sin(math.pi * i / rings)]) for i in range(rings + 1)]
        flex = skin[0] in [g for m in self.meshes({self.head}) if m.flex for g in m.groups]
        limbs = [self.torso if flex and lim.dl and i < rings - 1 else self.head for i in range(rings + 1)]
        self.horn(pts, [r * 1.15] + [r * (0.85 if i % 2 else 1.0) for i in range(rings - 1)] + [r], col, skin, limbs, n=6)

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
                        v.p, v.n, v.keep, v.limb = to(v.p, False), to(v.n, True), True, bind
                    new.append(u)
                if not new:
                    continue
                if m.flex or m.limb == bind:
                    g.tris += new
                elif home:  # another limb's display list: drawn with that one's, and its materials
                    h = Group(list(sofar), (g.tex, g.size, g.wrap, g.lit, g.xlu))
                    h.tris, h.paint = new, g.paint
                    home.groups.append(h)

    def second_head(self, at, k=0.6, yaw=0, pitch=0, roll=0, front=None, stalk=None):
        """Its head again, somewhere else (in head units from the first), smaller or not. front: only what is before
        that depth, a face without a head. stalk: the thickness of a neck between the two."""
        hd = self.hd
        c = hd.out([0, -0.05, 0])

        def to(p, nrm):
            v = p if nrm else mul(sub(p, c), k)
            v = spin(spin(spin(v, hd.f, roll), hd.r, pitch), hd.u, yaw)
            return v if nrm else add(add(c, v), hd.dir(mul(at, hd.h)))
        if stalk:
            self.horn([[at[0], at[1] - 0.05, at[2]], [at[0] * 0.6, at[1] - 0.35, at[2] * 0.6 - 0.1],
                       [0, -0.55, -0.2]], [stalk * 0.8, stalk, stalk * 1.1], n=5)
        self.copy(self.skull, to, self.head, (lambda p: hd.to(p)[2] > front) if front is not None else None)

    def extra_arms(self, d=(0, -0.3, 0), which=(0, 1), k=1.0, roll=0):
        """Its arms again, d (chest units) from the first: dead, held by the chest. Call it after long_arms."""
        bd = self.bd
        for a in which:
            if a >= len(self.arms):
                continue
            j = self.o.limbs[self.arms[a][0]].j
            s = 1 if bd.to(j)[0] > 0 else -1

            def to(p, nrm):
                v = p if nrm else mul(sub(p, j), k)
                v = spin(v, bd.f, roll * s)
                return v if nrm else add(add(j, v), bd.dir(mul([d[0] * s, d[1], d[2]], bd.h)))
            self.copy(self.arms[a], to, self.torso)

    def ribs(self, at=(0, 0.05), rx=0.24, ry=0.3, n=4, r=0.018, col=BONE, depth=0.2, fr=None):
        """The chest open, and what holds it."""
        fr = fr or self.bd
        p = self.pit(at, rx, ry, depth=depth, fr=fr, sides=8)
        if not p:
            return None
        for i in range(n):
            y = 0.75 - 1.5 * (i + 0.5) / n
            x = math.sqrt(1 - y * y)
            a, b = p.inside(x, y / max(x, 0.3) * 0.6), p.inside(-x, y / max(x, 0.3) * 0.6)
            m = lerp(a, b, 0.5)
            for s, e in ((a, 1), (b, -1)):
                self.horn([s, [m[0] + e * rx * 0.5, m[1] + 0.02, m[2] + 0.02], [m[0] + e * 0.02, m[1] - 0.03, m[2] - 0.01]],
                          [r, r, r * 0.6], col, fr=fr, n=3, limbs=[self.torso] * 3)
        self.horn([[at[0], at[1] + ry * 0.8, p.at[2] - 0.02], [at[0], at[1] - ry * 0.5, p.at[2] - 0.02]], [r * 1.3, r * 0.8], col,
                  fr=fr, n=3, limbs=[self.torso] * 2)
        return p

    def spines(self, n=6, long=0.22, r=0.035, col=BONE, fr=None, y=(0.45, -0.4), lean=0.4):
        """Its backbone through its back."""
        fr = fr or self.bd
        v = fr.view(180)
        for i in range(n):
            h = y[0] + (y[1] - y[0]) * i / max(1, n - 1)
            hit = v.hit(0.001, h)
            if not hit:
                continue
            p = [0, h, hit[0]]
            ln = long * (0.6 + 0.8 * math.sin(math.pi * (i + 0.7) / (n + 0.4)))
            self.horn([add(p, [0, 0, -0.1]), add(p, [0, lean * ln, ln])], [r, 0], col, fr=v, n=3,
                      limbs=[min(fr.limbs) if not fr.limbs & self.skull else self.head] * 2)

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
            self.thread(pts, wide, col, fr)

    def drips(self, at, n=3, long=0.3, col=BLOOD, wide=0.014, spread=0.1, fr=None):
        """What has run out of a place and down the skin."""
        c = (self.mouth if at == "mouth" else at)[:2]
        for i in range(n):
            x = c[0] + spread * ((i + 0.5) / n * 2 - 1)
            k = long * self.rnd.uniform(0.5, 1.1)
            self.thread([[x, c[1]], [x * 1.03, c[1] - k * 0.5], [x * 1.05, c[1] - k]], wide, col, fr)

    def crack(self, a, b, n=5, wide=0.011, col=(12, 6, 6), fr=None):
        """A crack in it from a to b, as if it were china."""
        pts = []
        for i in range(n + 1):
            j = 0 if i in (0, n) else self.rnd.uniform(-0.05, 0.05)
            pts.append([a[0] + (b[0] - a[0]) * i / n + j, a[1] + (b[1] - a[1]) * i / n + j * 0.6])
        self.thread(pts, wide, col, fr)

    def strands(self, n=7, wide=0.34, top=0.3, long=0.9, col=HAIR, r=0.022, fr=None, out=0.06):
        """Wet hair, hanging in front of it."""
        fr = fr or self.hd
        for i in range(n):
            x = wide * ((i + 0.5) / n * 2 - 1) + self.rnd.uniform(-0.03, 0.03)
            k = long * self.rnd.uniform(0.7, 1.15)
            y = next((top - 0.04 * j for j in range(12) if fr.hit(x * 0.8, top + 0.04 - 0.04 * j)), top - 0.4)
            z = fr.surface((x * 0.8, y))[2]
            self.horn([[x * 0.8, y + 0.02, z - 0.05], [x, y - k * 0.45, z + out], [x * 1.08, y - k, z + out * 0.4]],
                      [r, r, 0], col, fr=fr, n=3)

    def legs(self, n=2, long=1.0, r=0.045, col=(24, 16, 18), y=0.25, fr=None, step=0.22):
        """A spider's legs, out of its back, n to each side."""
        v = (fr or self.bd).view(180)
        limb = self.torso
        for i in range(n):
            h = y - step * i
            z = v.surface((0.0, h))[2]
            up = 0.55 - 0.45 * i
            for s in (-1, 1):
                self.horn([[s * 0.06, h, z - 0.08], [s * 0.75 * long, h + up * long, z + 0.35 * long],
                           [s * 1.25 * long, h - 0.15 * long, z + 0.1], [s * 1.45 * long, h - 0.95 * long, z - 0.25 * long]],
                          [r, r * 0.8, r * 0.6, 0], col, fr=v, n=3, limbs=[limb] * 4)

    def palm_eyes(self, r=0.09, iris=(150, 20, 10), **kw):
        """An eye in each hand."""
        for h in self.hands:
            ps = [self.hd.to(v.p) for v in self.o.verts({h}) if not v.keep]
            if ps:
                c = [sum(p[k] for p in ps) / len(ps) for k in range(3)]
                self.eyeball([c[0], c[1], max(p[2] for p in ps)], r, (0, 0), iris, limb=h, out=0.7, seg=6, **kw)

    def nails(self, pts, long=0.16, r=0.018, col=(150, 150, 160), fr=None):
        """Things driven into it."""
        fr = fr or self.hd
        for x, y in pts:
            if not fr.hit(x, y):
                continue
            z = fr.surface((x, y))[2]
            self.horn([[x, y, z - 0.05], [x * 1.15, y + 0.03, z + long]], [r, r], col, fr=fr, n=3)
            self.spark((x * 1.15, y + 0.03, z + long), r * 2.4, col, fr=fr, limb=self.holds(fr, (x, y)))

    def back_face(self, y=0.0, r=0.1, iris=(150, 20, 10), wide=0.2, n=8, bend=0.1):
        """Another face, on the back of its head."""
        v = self.hd.view(180)
        for x in (-1, 1):
            self.eyeball((x * wide * 0.8, y + 0.14), r, (0, 0), iris, pupil=0.25, out=0.6, fr=v, seg=6)
        self.grin(self.pit((0, y - 0.12), wide, wide * 0.4, bend=bend, depth=0.12, fr=v), n)

    def strings(self, long=2.4, r=0.012, col=(170, 160, 140)):
        """What it's worked by: from its head and hands, straight up."""
        top = [(self.head, [0, 0.45, 0], 0.3)]  # (from inside the head: a hat can flop out from under it)
        for h in self.hands:
            top.append((h, self.hd.to(self.o.limbs[h].j), 0.05))
        for limb, p, down in top:
            self.horn([add(p, [0, -down, 0]), add(p, [0, long, 0])], [r, r], col, n=3, limbs=[limb] * 2)

    def finish(self):
        for m in self.meshes():
            for g in m.groups:
                g.tris = [t for t in g.tris if t]
        self.o.renormal(self.touched)


def mix(a, b, k):
    """The vertex k of the way from a to b, the same whichever way round they are given."""
    if key(b.p) < key(a.p):
        a, b, k = b, a, 1 - k
    v = a.copy()
    v.p, v.n, v.uv = lerp(a.p, b.p, k), unit(lerp(a.n, b.n, k), a.n), [a.uv[i] + (b.uv[i] - a.uv[i]) * k for i in (0, 1)]
    v.c = [a.c[i] + (b.c[i] - a.c[i]) * k for i in range(4)]
    return v


def dots(t):
    """Points all over a triangle."""
    return [add(add(mul(t[0].p, i / 5), mul(t[1].p, j / 5)), mul(t[2].p, (5 - i - j) / 5))
            for i in range(6) for j in range(6 - i)]


def fan(poly):
    return [[poly[0].copy(), poly[i].copy(), poly[i + 1].copy()] for i in range(1, len(poly) - 1)
            if length(cross(sub(poly[i].p, poly[0].p), sub(poly[i + 1].p, poly[0].p))) > 1.0]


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


def reaches(ws):
    """If a triangle comes within 1 of the middle."""
    inside = True
    for i in range(3):
        (x0, y0), (x1, y1) = ws[i], ws[(i + 1) % 3]
        dx, dy = x1 - x0, y1 - y0
        s = max(0.0, min(1.0, -(x0 * dx + y0 * dy) / max(dx * dx + dy * dy, 1e-9)))
        if math.hypot(x0 + dx * s, y0 + dy * s) < 1:
            return True
        if dx * -y0 - dy * -x0 < 0:
            inside = False
    return inside
