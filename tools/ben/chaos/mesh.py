#!/usr/bin/env python3
"""Reads one of the game's extracted objects (skeleton, meshes, textures), lets a recipe resculpt it, writes it back.

Used at build time by sculpt.py, on whatever was extracted from the player's own ROM: nothing of the game's is kept in
the repository. Plain Python, as the build's environment has no numpy.

Everything is sculpted in the pose of the object's idle animation, in the object's own units (+Y up, +Z the way it
faces): each vertex is taken out of its limb's space into that pose, moved, and put back on writing. So one field moves
a neck the same way whether the vertex belongs to the head or to the chest, and nothing comes apart.
"""
import math
import os
import re
import struct
import zlib

ASSETS = "assets/objects"
OVERLAYS = "assets/overlays"
NEXT = "\n/* next file */\n"


# ---- vectors ---------------------------------------------------------------------------------------------------------
def add(a, b):
    return [a[0] + b[0], a[1] + b[1], a[2] + b[2]]


def sub(a, b):
    return [a[0] - b[0], a[1] - b[1], a[2] - b[2]]


def mul(a, k):
    return [a[0] * k, a[1] * k, a[2] * k]


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def length(a):
    return math.sqrt(dot(a, a))


def unit(a, default=(0.0, 0.0, 1.0)):
    n = length(a)
    return [a[0] / n, a[1] / n, a[2] / n] if n > 1e-9 else list(default)


def lerp(a, b, t):
    return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t]


def mat_vec(m, v):
    return [dot(m[0], v), dot(m[1], v), dot(m[2], v)]


def mat_tvec(m, v):  # by the transpose: the inverse of a rotation
    return [m[0][i] * v[0] + m[1][i] * v[1] + m[2][i] * v[2] for i in range(3)]


def mat_mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def rot_zyx(x, y, z):
    """Matrix_TranslateRotateZYX's rotation, from binary angles."""
    x, y, z = (a * math.pi / 32768.0 for a in (x, y, z))
    cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    return mat_mul(mat_mul([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]], [[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]),
                   [[1, 0, 0], [0, cx, -sx], [0, sx, cx]])


# ---- textures --------------------------------------------------------------------------------------------------------
def read_png(path):
    """(width, height, colour type, bit depth, palette, rows of samples)."""
    data = open(path, "rb").read()
    pos, idat, plte, trns = 8, b"", None, None
    while pos < len(data):
        n, kind = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + n]
        if kind == b"IHDR":
            w, h, depth, ctype = struct.unpack(">IIBB", body[:10])
        elif kind == b"PLTE":
            plte = body
        elif kind == b"tRNS":
            trns = body
        elif kind == b"IDAT":
            idat += body
        pos += 12 + n
    chans = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[ctype]
    raw = zlib.decompress(idat)
    stride = (w * chans * depth + 7) // 8
    bpp = max(1, chans * depth // 8)
    rows, prev, p = [], bytearray(stride), 0
    for _ in range(h):
        f = raw[p]
        line = bytearray(raw[p + 1:p + 1 + stride])
        p += 1 + stride
        for i in range(stride):
            a = line[i - bpp] if i >= bpp else 0
            b = prev[i]
            c = prev[i - bpp] if i >= bpp else 0
            if f == 1:
                line[i] = (line[i] + a) & 255
            elif f == 2:
                line[i] = (line[i] + b) & 255
            elif f == 3:
                line[i] = (line[i] + (a + b) // 2) & 255
            elif f == 4:
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                line[i] = (line[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        prev = line
        if depth < 8:
            line = [(line[i * depth // 8] >> (8 - depth - (i * depth) % 8)) & ((1 << depth) - 1) for i in range(w)]
        rows.append(list(line))
    pal = None
    if plte:
        pal = [[plte[i * 3], plte[i * 3 + 1], plte[i * 3 + 2], 255] for i in range(len(plte) // 3)]
        for i, a in enumerate(trns or b""):
            if i < len(pal):
                pal[i][3] = a
    return w, h, ctype, depth, pal, rows


class Texture:
    """A texture as rows of [r, g, b, a], and (for a palette format) the entries it was read as."""

    def __init__(self, sym, inc, path):
        self.sym, self.inc = sym, inc
        self.fmt = inc.rsplit(".", 1)[1]
        w, h, ctype, _, pal, rows = read_png(path)
        self.w, self.h, self.pal, self.idx = w, h, pal, None
        if ctype == 3:
            self.idx = rows
            self.px = [[list(pal[i]) if i < len(pal) else [0, 0, 0, 255] for i in r] for r in rows]
        elif ctype == 6:
            self.px = [[r[i * 4:i * 4 + 4] for i in range(w)] for r in rows]
        elif ctype == 2:
            self.px = [[r[i * 3:i * 3 + 3] + [255] for i in range(w)] for r in rows]
        elif ctype == 4:
            self.px = [[[r[i * 2]] * 3 + [r[i * 2 + 1]] for i in range(w)] for r in rows]
        else:
            self.px = [[[v, v, v, 255] for v in r] for r in rows]
        self.dirty = False

    def encode(self):
        """Its bytes in its own format. A palette texture gets the nearest colour its palette has."""
        out = bytearray()
        if self.fmt == "rgba16":
            for r in self.px:
                for c in r:
                    v = (int(c[0]) >> 3) << 11 | (int(c[1]) >> 3) << 6 | (int(c[2]) >> 3) << 1 | (c[3] >= 128)
                    out += struct.pack(">H", v)
        elif self.fmt in ("ci8", "ci4"):
            cache = {}
            for y, r in enumerate(self.px):
                line = []
                for x, c in enumerate(r):
                    old = self.idx[y][x]
                    if old < len(self.pal) and self.pal[old] == c:
                        line.append(old)
                        continue
                    key = tuple(int(v) for v in c)
                    if key not in cache:
                        cache[key] = min(range(len(self.pal)), key=lambda i: sum(
                            (self.pal[i][k] - key[k]) ** 2 for k in range(3)) + 4 * abs(self.pal[i][3] - key[3]))
                    line.append(cache[key])
                if self.fmt == "ci4":
                    line = [line[i] << 4 | line[i + 1] for i in range(0, len(line), 2)]
                out += bytes(line)
        else:
            raise ValueError("can't write " + self.fmt)
        return bytes(out)

    def palette_used(self):
        return {i for r in self.idx for i in r}


# ---- the object ------------------------------------------------------------------------------------------------------
class Vert:
    __slots__ = ("limb", "p", "uv", "n", "c", "keep")

    def __init__(self, limb, p, uv, n, c, keep=False):
        self.limb, self.p, self.uv, self.n, self.c = limb, p, uv, n, c
        self.keep = keep  # its normal stays as it is

    def copy(self):
        return Vert(self.limb, list(self.p), list(self.uv), list(self.n), list(self.c), self.keep)


class Group:
    """Some of a display list: commands (materials), then the triangles drawn with them."""

    def __init__(self, cmds, state):
        self.cmds, self.tris = cmds, []
        self.tex, self.size, self.wrap, self.lit, self.xlu, self.holes = (*state, False)[:6]
        self.paint = False  # plain colours, on the vertices
        self.fine = self.far = False  # only drawn from near, or only from further off (see emit())


class Mesh:
    def __init__(self, name, limb, flex):
        self.name, self.limb, self.flex, self.main = name, limb, flex, True
        self.groups, self.tail = [], []


class Limb:
    def __init__(self, sym, joint, child, sib, dl, skel):
        self.sym, self.joint, self.child, self.sib, self.dl, self.skel = sym, joint, child, sib, dl, skel
        self.parent, self.j, self.r = -1, [0.0] * 3, None


VTX = re.compile(r"VTX\((-?\d+), (-?\d+), (-?\d+), (-?\d+), (-?\d+), (\d+), (\d+), (\d+), (\d+)\)")
CMD = re.compile(r"gs\w+\((?:[^()]|\((?:[^()]|\([^()]*\))*\))*\)")


def signed(v):
    return v - 256 if v > 127 else v


class Obj:
    def __init__(self, extracted, name, anims=(), attach=None, swap=None, overlays=()):
        """overlays: the actors' own files that some of it is drawn from, read as if they were the object's."""
        self.name, self.extracted = name, extracted
        self.dir = os.path.join(extracted, ASSETS, name)
        self.text = NEXT.join(open(os.path.join(d, d.rsplit("/", 1)[1] + ".c")).read() for d in [self.dir] + [
            "/".join((extracted, OVERLAYS, o)) for o in overlays])
        self.header = open(os.path.join(self.dir, name + ".h")).read()
        self.enums = {m[1]: int(m[0], 16) for m in re.findall(r"/\* 0x([0-9A-Fa-f]+) \*/ (\w+)", self.header)}
        self.vtx = {}
        for m in re.finditer(r"Vtx (\w+)\[\w*\] = \{(.*?)\};", self.text, re.S):
            inc = re.search(r'#include "([^"]+)"', m[2])
            body = open(os.path.join(extracted, inc[1])).read() if inc else m[2]
            self.vtx[m[1]] = [[int(x) for x in v] for v in VTX.findall(body)]
        self.tex, self.texsrc = {}, {}
        for m in re.finditer(r'u(?:64|32|16|8) (\w+)\[\w*\] = \{\s*#include "([^"]+)\.inc\.c"', self.text):
            self.texsrc[m[1]] = m[2]
        self.dls = {m[1]: m[2] for m in re.finditer(r"Gfx (\w+)\[\w*\] = \{(.*?)\};", self.text, re.S)}
        self.skels = re.findall(r"void\* (\w+Limbs)\[\w*\] = \{(.*?)\};", self.text, re.S)
        self.meshes = {}
        self.limbs, self.roots, self.order, self.flex = [], [], [], []
        self.swap = swap or {}  # (skeleton, limb from 1): display list
        for i in range(len(self.skels)):
            self.load_skeleton(i, anims[i] if i < len(anims) else None)
        for dl, (skel, i, *on) in (attach or {}).items():  # drawn over a limb by the actor, on that limb's matrix alone
            if on and on[0] not in self.swap.values():
                continue
            i += self.roots[skel] - 1
            self.meshes[dl] = self.load_mesh(dl, i)
            if self.meshes[dl]:
                self.meshes[dl].flex, self.meshes[dl].main = False, False

    def texture(self, sym):
        if sym not in self.tex:
            if sym not in self.texsrc:
                return None
            inc = self.texsrc[sym]
            self.tex[sym] = Texture(sym, inc, os.path.join(self.extracted, inc + ".png"))
        return self.tex[sym]

    # -- skeleton
    def load_skeleton(self, skel, anim):
        arr, body = self.skels[skel]
        base = len(self.limbs)
        self.roots.append(base)
        self.flex.append(bool(re.search(r"FlexSkeletonHeader \w+ = \{\s*\{ " + arr + r"\b", self.text)))
        for sym in re.findall(r"&(\w+)", body):
            m = re.search(r"(Standard|Lod)Limb " + sym + r" = \{\s*\{ (-?\d+), (-?\d+), (-?\d+) \}, ([^,]+), ([^,]+),"
                          r"\s*(?:\{ )?(\w+)", self.text)
            link = [None if e.strip() in ("LIMB_DONE", "0xFF", "255") else
                    base + (self.enums[e.split("-")[0].strip()] - 1 if "-" in e else int(e, 0)) for e in (m[5], m[6])]
            self.limbs.append(Limb(sym, [int(m[2]), int(m[3]), int(m[4])], link[0], link[1],
                                   None if m[7] in ("NULL", "0") else m[7], skel))
        joints = anim if isinstance(anim, list) else self.load_anim(anim, len(self.limbs) - base + 1)
        order = []  # the limbs with a mesh, in the order the game makes their matrices
        self.order.append(order)

        def walk(i, parent, r, j):
            limb = self.limbs[i]
            limb.parent = parent
            limb.j = add(j, mat_vec(r, joints[0] if i == base else limb.joint))
            limb.r = mat_mul(r, rot_zyx(*joints[i - base + 1]))
            if limb.dl:
                order.append(i)
            if limb.child is not None:
                walk(limb.child, i, limb.r, limb.j)
            if limb.sib is not None:
                walk(limb.sib, parent, r, j)

        walk(base, -1, [[1.0, 0, 0], [0, 1.0, 0], [0, 0, 1.0]], [0.0, 0.0, 0.0])
        swap = [(base + i - 1, dl) for (k, i), dl in self.swap.items() if k == skel]
        for i, dl in swap:  # the actor draws this in the place of the limb's own
            self.limbs[i].dl = dl
        for i in order + [i for i, _ in swap if i not in order]:
            if self.limbs[i].dl not in self.meshes:
                self.meshes[self.limbs[i].dl] = self.load_mesh(self.limbs[i].dl, i)

    def load_anim(self, want, n):
        """An idle pose: `want` ("Anim", "object:Anim", or "link:Anim" for one who moves as Link does), or the first of the
        object's own that sounds like one."""
        text = self.text
        if want and want.startswith("link:"):
            text = open(os.path.join(self.extracted, "assets/misc/link_animetion/link_animetion.c")).read()
            i = text.index("s16 " + want[5:] + "_Data[")
            data = [int(x, 0) for x in re.findall(r"-?0x[0-9A-Fa-f]+|-?\d+", text[text.index("{", i):text.index("};", i)][:9 * 4 * n])]
            return [data[k:k + 3] for k in range(0, 3 * n, 3)]
        if want and ":" in want:
            other, want = want.split(":")
            text = open(os.path.join(self.extracted, ASSETS, other, other + ".c")).read()
        found = {}
        for m in re.finditer(r"AnimationHeader (\w+) = \{\s*\{ (\d+) \}, (\w+),\s*(\w+), (\d+)", text):
            ji = re.search(r"JointIndex " + m[4] + r"\[\w*\] = \{(.*?)\};", text, re.S)
            idx = [[int(x, 0) for x in t] for t in re.findall(r"\{ (\w+), (\w+), (\w+),? \}", ji[1])] if ji else []
            if len(idx) == n or (want == m[1]):
                found[m[1]] = (m[3], idx, int(m[5]))
        if not found:
            return [[0, 0, 0]] * n
        name = want if want in found else None
        for key in ("idle", "wait", "stand"):
            name = name or next((a for a in found if key in a.lower()), None)
        name = name or next(iter(found))
        self.anim = name
        data = re.search(r"s16 " + found[name][0] + r"\[\w*\] = \{(.*?)\};", text, re.S)[1]
        data = [int(x, 0) for x in re.findall(r"-?0x[0-9A-Fa-f]+|-?\d+", data)]
        data = [x - 0x10000 if x > 0x7FFF else x for x in data]
        joints = [[data[i] for i in t] for t in found[name][1]]
        return joints + [[0, 0, 0]] * (n - len(joints))

    def under(self, i):
        """That limb and everything hanging from it."""
        out, todo = [], [i]
        while todo:
            k = todo.pop()
            out.append(k)
            c = self.limbs[k].child
            while c is not None:
                todo.append(c)
                c = self.limbs[c].sib
        return out

    # -- meshes
    def load_mesh(self, name, limb):
        skel = self.limbs[limb].skel
        mesh = Mesh(name, limb, self.flex[skel] and limb in self.order[skel])
        state = dict(limb=limb, tex=None, size=(32, 32), wrap=("", ""), lit=True, xlu=False, holes=False)
        buf, cmds = {}, []

        def group():
            nonlocal cmds
            if cmds or not mesh.groups:
                mesh.groups.append(Group(cmds, [state[k] for k in ("tex", "size", "wrap", "lit", "xlu", "holes")]))
                cmds = []
            return mesh.groups[-1]

        def run(dl):
            nonlocal cmds
            for c in CMD.findall(re.sub(r"\s+", " ", self.dls[dl])):
                op, args = c.split("(", 1)
                args = args[:-1]
                a = [x.strip() for x in args.split(",")]
                if op == "gsSPEndDisplayList":
                    return
                if op == "gsSPMatrix" and a[0].startswith("0x0D"):
                    k = (int(a[0], 16) & 0xFFFFFF) // 0x40
                    state["limb"] = self.order[skel][k]
                elif op == "gsSPVertex":
                    m = re.match(r"&?(\w+)(?:\[(\d+)\])?$", a[0])
                    first, n, at = int(m[2] or 0), int(a[1]), int(a[2])
                    lb = self.limbs[state["limb"]]
                    for i in range(n):
                        v = self.vtx[m[1]][first + i]
                        nrm = unit(mat_vec(lb.r, [signed(x) for x in v[5:8]]))
                        buf[at + i] = Vert(state["limb"], add(lb.j, mat_vec(lb.r, v[:3])), v[3:5], nrm, v[5:9])
                elif op in ("gsSP1Triangle", "gsSP2Triangles"):
                    g = group()
                    for t in ([a[0:3], a[4:7]] if op == "gsSP2Triangles" else [a[0:3]]):
                        g.tris.append([buf[int(i)].copy() for i in t])
                elif op in ("gsSPDisplayList", "gsSPBranchList") and a[0] in self.dls:
                    run(a[0])
                elif op in ("gsSPModifyVertex", "gsSPCullDisplayList"):
                    pass
                else:
                    if op.startswith("gsDPLoadTextureBlock"):
                        four = op.endswith("_4b")
                        state["tex"] = a[0]
                        k = 2 if four else 3
                        state["size"] = (int(a[k]), int(a[k + 1]))
                        state["wrap"] = (a[k + 3], a[k + 4])
                    elif op.startswith("gsDPLoadMultiBlock") and a[2] == "0":
                        four = op.endswith("_4b")
                        state["tex"] = a[0]
                        k = 4 if four else 5
                        state["size"] = (int(a[k]), int(a[k + 1]))
                        state["wrap"] = (a[k + 3], a[k + 4])
                    elif op == "gsSPTexture":
                        if a[4] == "G_OFF":
                            state["tex"] = None
                    elif op == "gsSPLoadGeometryMode":
                        state["lit"] = "G_LIGHTING" in args
                    elif op == "gsSPSetGeometryMode" and "G_LIGHTING" in args:
                        state["lit"] = True
                    elif op == "gsSPClearGeometryMode" and "G_LIGHTING" in args:
                        state["lit"] = False
                    elif op == "gsDPSetRenderMode":
                        state["xlu"], state["holes"] = "XLU" in args, "TEX_EDGE" in args
                    cmds.append(c)

        try:
            run(name)
        except KeyError:  # drawn with something of another object's: left alone
            return None
        mesh.tail = cmds
        return mesh

    def all_meshes(self):
        return [(k, m) for k, m in self.meshes.items() if m]

    def verts(self, limbs=None):
        seen = set()  # triangles may share one
        for _, mesh in self.all_meshes():
            for g in mesh.groups:
                for t in g.tris:
                    for v in t:
                        if (limbs is None or v.limb in limbs) and id(v) not in seen:
                            seen.add(id(v))
                            yield v

    # -- writing
    def renormal(self, touched):
        """New normals for the lit triangles at the positions in `touched`: smooth where the old ones were."""
        faces = {}
        for _, mesh in self.all_meshes():
            for g in mesh.groups:
                for t in g.tris if not g.paint else []:
                    n = cross(sub(t[1].p, t[0].p), sub(t[2].p, t[0].p))
                    for v in t:
                        faces.setdefault(key(v.p), []).append(n)
        for _, mesh in self.all_meshes():
            for g in mesh.groups:
                if not g.lit or g.paint:
                    continue
                for t in g.tris:
                    own = unit(cross(sub(t[1].p, t[0].p), sub(t[2].p, t[0].p)), t[0].n)
                    for v in t:
                        k = key(v.p)
                        if v.keep or k not in touched:
                            continue
                        total = [0.0, 0.0, 0.0]
                        for n in faces[k]:
                            if dot(unit(n), own) > 0.25:
                                total = add(total, n)
                        v.n = unit(total, own)

    def emit(self, mesh):
        """(its vertices, its display list) as C. If some of it is only for near, there's a plainer list too: the first
        command of the usual one does nothing but say where that is, for Ben_ChaosMesh (src/ben/ben_chaos.c)."""
        arr, text = [], []

        def write(end, cmds):
            text.append("Gfx %s[] = {\n    %s,\n};" % (mesh.name + end, ",\n    ".join(cmds)))
        fine = [g for g in mesh.groups if g.fine] if mesh.main else []
        if fine:
            rest = [g for g in mesh.groups if not (g.fine or g.far)]
            glow = [g for g in rest if g.paint and g.xlu]  # over everything
            write("Skin", self.run(mesh, [g for g in rest if g not in glow], arr) + ["gsSPEndDisplayList()"])
            write("Glow", self.run(mesh, glow, arr) + mesh.tail + ["gsSPEndDisplayList()"])
            write("Far", ["gsSPDisplayList(%sSkin)" % mesh.name] + self.run(mesh, [g for g in mesh.groups if g.far], arr) +
                  ["gsSPBranchList(%sGlow)" % mesh.name])
            write("", ["gsDma1p(G_NOOP, %sFar, 0, 0xBE)" % mesh.name, "gsSPDisplayList(%sSkin)" % mesh.name] +
                  self.run(mesh, sorted(fine, key=lambda g: g.xlu), arr) + ["gsSPBranchList(%sGlow)" % mesh.name])
        else:
            write("", self.run(mesh, mesh.groups, arr) + mesh.tail + ["gsSPEndDisplayList()"])
        self.count = getattr(self, "count", 0) + len(arr)
        vt = "Vtx %sChaosVtx[] = {\n%s\n};\n\n" % (mesh.name, "\n".join("    VTX(%d, %d, %d, %d, %d, %d, %d, %d, %d)," % v
                                                                       for v in arr)) if arr else ""
        return vt + "\n\n".join(text)

    def run(self, mesh, groups, arr):
        """The commands that draw some of a mesh, putting its vertices in `arr`."""
        out = []
        now = mesh.limb  # whose matrix is loaded: it starts with its own, and is left with it
        load = "gsSPMatrix(0x%08X, G_MTX_NOPUSH | G_MTX_LOAD | G_MTX_MODELVIEW)"
        mtx = {lb: 0x0D000000 + 0x40 * i for i, lb in enumerate(self.order[self.limbs[mesh.limb].skel])} if mesh.flex else {}
        for g in groups:
            out += g.cmds
            todo = list(g.tris)
            while todo:
                slots, batch = {}, []
                rest = []
                for t in todo:
                    ks = [self.pack(v, g.lit) for v in t]
                    new = {k for k in ks if k not in slots}
                    if len(slots) + len(new) > 32:
                        rest.append(t)
                        continue
                    for k in ks:
                        slots.setdefault(k, None)
                    batch.append(ks)
                todo = rest
                byl = sorted(slots, key=lambda k: (k[0] != now, k[0]))
                at = 0
                for limb in dict.fromkeys(k[0] for k in byl):
                    ks = [k for k in byl if k[0] == limb]
                    if mesh.flex and limb != now:
                        out.append(load % mtx[limb])
                        now = limb
                    out.append("gsSPVertex(&%sChaosVtx[%d], %d, %d)" % (mesh.name, len(arr), len(ks), at))
                    for k in ks:
                        slots[k] = at
                        at += 1
                        arr.append(k[1:])
                idx = [[slots[k] for k in ks] for ks in batch]
                for a in range(0, len(idx) - 1, 2):
                    out.append("gsSP2Triangles(%d, %d, %d, 0, %d, %d, %d, 0)" % (*idx[a], *idx[a + 1]))
                if len(idx) % 2:
                    out.append("gsSP1Triangle(%d, %d, %d, 0)" % tuple(idx[-1]))
        if now != mesh.limb:
            out.append(load % mtx[mesh.limb])
        return out

    def pack(self, v, lit):
        lb = self.limbs[v.limb]
        p = mat_tvec(lb.r, sub(v.p, lb.j))
        if lit:
            n = [int(round(max(-127, min(127, x * 120)))) & 255 for x in mat_tvec(lb.r, v.n)]
            c = (n[0], n[1], n[2], int(v.c[3]))
        else:
            c = tuple(max(0, min(255, int(round(x)))) for x in v.c)
        return (v.limb, *(max(-32768, min(32767, int(round(x)))) for x in p),
                *(max(-32768, min(32767, int(round(x)))) for x in v.uv), *c)

    def source(self):
        """The whole object's C, resculpted, then that of each overlay it was read with."""
        text = self.text
        for name, mesh in self.all_meshes():
            c = self.emit(mesh)
            text = re.sub(r"Gfx " + name + r"\[\w*\] = \{.*?\};", lambda m: c, text, count=1, flags=re.S)
        for i, lb in enumerate(self.limbs):
            if lb.parent < 0:
                continue
            up = self.limbs[lb.parent]
            j = [int(round(x)) for x in mat_tvec(up.r, sub(lb.j, up.j))]
            if j != lb.joint:
                text = re.sub(r"(Limb " + lb.sym + r" = \{\s*\{) -?\d+, -?\d+, -?\d+ \}",
                              lambda m: "%s %d, %d, %d }" % (m[1], *j), text, count=1)
        # Of the old vertices, only those something else still draws
        for v, old in self.vtx.items():
            used = set()
            for m in re.finditer(r"gsSPVertex\(&?" + v + r"(?:\[(\d+)\])?, (\d+),", text):
                used.update(range(int(m[1] or 0), int(m[1] or 0) + int(m[2])))
            at = {i: k for k, i in enumerate(sorted(used))}  # a run stays a run
            arr = [old[i] for i in sorted(used)]
            new = "Vtx %s[] = {\n%s\n};\n" % (v, "\n".join("    VTX(%d, %d, %d, %d, %d, %d, %d, %d, %d)," % tuple(o)
                                                          for o in arr)) if arr else ""
            text = re.sub(r"Vtx " + v + r"\[\w*\] = \{.*?\};\n", lambda m: new, text, count=1, flags=re.S)
            text = re.sub(r"gsSPVertex\(&?" + v + r"(?:\[(\d+)\])?,", lambda m: "gsSPVertex(&%s[%d]," % (
                v, at[int(m[1] or 0)]), text)
            self.count += len(arr)
        return text.split(NEXT)


def key(p):
    return (round(p[0] / 2), round(p[1] / 2), round(p[2] / 2))
