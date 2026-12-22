#!/usr/bin/env python3
"""Chaos Mode's NPCs: resculpts one of the game's objects as npcs.py says, at build time.

    sculpt.py --list                          the objects that have a recipe
    sculpt.py EXTRACTED OUT object_an1        writes OUT/assets/objects/object_an1/ (its .c, .h and changed textures)

What it reads was extracted from the player's own ROM, and what it writes goes under build/, never in the repository.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import mesh  # noqa: E402
import model  # noqa: E402
import npcs  # noqa: E402


def sculpt(extracted, name):
    """The object, resculpted. What an actor draws in a limb's place gets the same treatment, one at a time."""
    recipes = npcs.NPCS[name]
    opts = npcs.OBJECTS.get(name, {})
    obj = None
    for swap in [{}] + opts.get("swaps", []):
        o = mesh.Obj(extracted, name, opts.get("anims", ()), opts.get("attach"), swap)
        o.models = []
        for fn, marks in recipes:
            want = marks.get("swap")
            if want is not None and want not in swap.values():
                continue
            if want is None and any(w.get("swap") in swap.values() and w.get("skel") == marks.get("skel")
                                    for _, w in recipes):
                continue
            m = model.Model(o, **{k: v for k, v in marks.items() if k != "swap"}, seed=len(swap) and str(swap))
            fn(m)
            m.finish()
            o.models.append(m)
        if obj is None:
            obj = o
        else:
            for dl in swap.values():
                obj.meshes[dl] = o.meshes[dl]
        for s, t in o.tex.items():
            if t.dirty:
                obj.tex[s] = t
    return obj


def write(extracted, out, name):
    obj = sculpt(extracted, name)
    to = os.path.join(out, mesh.ASSETS, name)
    os.makedirs(to, exist_ok=True)
    text = obj.source()
    for t in obj.tex.values():
        if t.dirty:
            data = t.encode()
            data += bytes(-len(data) % 8)
            inc = mesh.ASSETS + "/" + name + "/" + t.sym + ".chaos.inc.c"
            with open(os.path.join(out, inc), "w") as f:
                f.write("".join("0x%s,\n" % data[i:i + 8].hex() for i in range(0, len(data), 8)))
            text = text.replace('"%s.inc.c"' % t.inc, '"%s"' % inc)
    with open(os.path.join(to, name + ".h"), "w") as f:
        f.write(obj.header)
    with open(os.path.join(to, name + ".c"), "w") as f:
        f.write(text)


if __name__ == "__main__":
    if sys.argv[1:] == ["--list"]:
        print(" ".join(sorted(npcs.NPCS)))
    else:
        write(*sys.argv[1:4])
