#!/usr/bin/env python3
"""Chaos Mode's NPCs: resculpts one of the game's objects as npcs.py says, at build time.

    sculpt.py --list                          the objects that have a recipe
    sculpt.py --overlays                      the actors that draw some of theirs from their own files
    sculpt.py EXTRACTED OUT object_an1        writes OUT/assets/objects/object_an1/ (its .c, .h and changed textures)
    sculpt.py EXTRACTED OUT ovl_En_Sth        writes OUT/assets/overlays/ovl_En_Sth/, the same

What it reads was extracted from the player's own ROM, and what it writes goes under build/, never in the repository.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import mesh  # noqa: E402
import model  # noqa: E402
import npcs  # noqa: E402


def load(extracted, name, swap=None):
    """The object as the game has it."""
    opts = npcs.OBJECTS.get(name, {})
    return mesh.Obj(extracted, name, opts.get("anims", ()), opts.get("attach"), swap, opts.get("overlays", ()))


def swaps(name):
    """Each way that it's seen: {(skeleton, limb): display list}, what's drawn in place of its own."""
    opts = npcs.OBJECTS.get(name, {})
    return ([] if opts.get("bare") else [{}]) + opts.get("swaps", [])


def sculpt(extracted, name):
    """The object, resculpted. What an actor draws in a limb's place gets the same treatment, one at a time."""
    recipes = npcs.NPCS[name]
    obj, models = None, []
    for swap in swaps(name):
        o = load(extracted, name, swap)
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
            models.append(m)
        if obj is None:
            obj = o
        else:
            for dl in o.meshes:
                if dl in swap.values() or dl not in obj.meshes:
                    obj.meshes[dl] = o.meshes[dl]
        for s, t in o.tex.items():
            if t.dirty:
                obj.tex[s] = t
    obj.models = models
    return obj


def paint(obj, out, text, to):
    """Writes the textures it changed, of those that this text has, and has the text use them."""
    for t in obj.tex.values():
        if t.dirty and '"%s.inc.c"' % t.inc in text:
            data = t.encode()
            data += bytes(-len(data) % 8)
            inc = to + "/" + obj.name + "_" + t.sym + ".chaos.inc.c"
            with open(os.path.join(out, inc), "w") as f:
                f.write("".join("0x%s,\n" % data[i:i + 8].hex() for i in range(0, len(data), 8)))
            text = text.replace('"%s.inc.c"' % t.inc, '"%s"' % inc)
    return text


def write(extracted, out, name):
    to = mesh.ASSETS + "/" + name
    os.makedirs(os.path.join(out, to), exist_ok=True)
    obj = sculpt(extracted, name)
    text = paint(obj, out, obj.source()[0], to)
    with open(os.path.join(out, to, name + ".h"), "w") as f:
        f.write(obj.header)
    with open(os.path.join(out, to, name + ".c"), "w") as f:
        f.write(text)


def write_overlay(extracted, out, name):
    """What an actor draws from its own file. If it has two bodies to put that on, then the first's (as OBJECTS has them)
    is the one with the game's names, and the other's is after it, under those names with its object's at the end."""
    to = mesh.OVERLAYS + "/" + name
    os.makedirs(os.path.join(out, to), exist_ok=True)
    text = ""
    for o, opts in npcs.OBJECTS.items():
        if name not in opts.get("overlays", ()):
            continue
        obj = sculpt(extracted, o)
        mine = paint(obj, out, obj.source()[1 + opts["overlays"].index(name)], to)
        if not text:
            text = mine
            continue
        parts = re.findall(r"^(?:u64|Vtx|Gfx) \w+\[\w*\] = \{.*?^\};\n", mine, re.S | re.M)
        parts = [p for p in parts if p not in text]
        new = "|".join(re.match(r"\w+ (\w+)", p)[1] for p in parts)
        text += "".join("\n" + re.sub(r"\b(%s)\b" % new, r"\1_" + o[7:], p) for p in parts)
    with open(os.path.join(out, to, name + ".h"), "w") as f:
        f.write(open(os.path.join(extracted, to, name + ".h")).read())
    with open(os.path.join(out, to, name + ".c"), "w") as f:
        f.write(text)


if __name__ == "__main__":
    if sys.argv[1:] == ["--list"]:
        print(" ".join(sorted(npcs.NPCS)))
    elif sys.argv[1:] == ["--overlays"]:
        print(" ".join(sorted({v for o in npcs.OBJECTS.values() for v in o.get("overlays", ())})))
    else:
        (write_overlay if sys.argv[3].startswith("ovl_") else write)(*sys.argv[1:4])
