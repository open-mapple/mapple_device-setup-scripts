#!/usr/bin/env python3
"""Compare a regenerated spaced (--line crystal) with the real Crystal device repo, and print every difference.

A difference is "known" when this table says why it is not a defect; anything else is unexplained and exits 1.
Usage: crystal_check.py OUT_DIR REAL_REPO_DIR
"""
import os
import re
import sys

sys.dont_write_bytecode = True
out, real = sys.argv[1], sys.argv[2]

GEN_ONLY_FILES = {"boot-args.txt": "the first boots' arguments, for the porter; the real repo keeps its line in device.conf"}
REAL_ONLY_FILES = {
    ".gitignore": "repo scaffolding, not generated", "LEGAL.md": "repo scaffolding, not generated",
    "LICENSE": "repo scaffolding, not generated", "LICENSE.APSL": "repo scaffolding, not generated",
    "NOTICE": "repo scaffolding, not generated", "README.md": "repo scaffolding, not generated",
    "pull-firmware.sh": "device.conf names it as `firmware`; the script is the porter's",
    "tools/mkilifw.py": "the ILI7807S touch firmware tool: a device-specific part, not generated"}
KEY_NOTES = {
    "payload_max": "the loader's limit: from the porter's loader build, no tree states it",
    "loader": "loader flags (shim, touch chip): run-proven choices, not facts of the trees",
    "dev_loader": "the development layout's loader flag: a layout choice",
    "single_cmdline": "the single-partition install's boot line: a layout choice",
    "single_loader": "the single-partition install's loader flag: a layout choice",
    "split_loader": "the split install's loader flag: a layout choice",
    "telephonyd_env": "the modem's start-up settings, found on the phone by runs",
    "commcenter_env": "the modem's start-up settings, found on the phone by runs",
    "bluetooth": "generated 0 (off until a run shows it works); the real one is 1 after runs",
    "audio": "generated 0 (off until a run shows it works); the real one is 1 after runs",
    "resize": "absent means off; the real one states 0",
}


def read(p):
    pairs = []
    for line in open(p).read().split("\n"):
        m = re.match(r"^\t(status \w+|\w+)[\t ](.*)$", line)
        if m:
            pairs.append((m[1], m[2]))
    return pairs


g, r = read(os.path.join(out, "spaced", "device.conf")), read(os.path.join(real, "device.conf"))
gd, rd = dict(g), dict(r)
bad = []
rows = []


def row(kind, what, why, ok=True):
    rows.append((kind, what, why))
    if not ok:
        bad.append(what)


for k in rd.keys() | gd.keys():
    a, b = gd.get(k), rd.get(k)
    if k == "cmdline" or k == "adt":
        gw, rw = a.split(), b.split()
        extra = [w for w in rw if w not in gw]
        if set(gw) <= set(rw):
            row("known", k, "generated words all in the real one; the real one adds %d run-proven: %s" % (len(extra), " ".join(extra)))
        else:
            row("DIFFERS", k, "generated words not in the real one: %s" % " ".join(w for w in gw if w not in rw), False)
    elif a == b:
        row("match", k, a if len(a) < 40 else a[:37] + "...")
    elif k.startswith("status ") and a and b and a.startswith("missing") and b.startswith("missing"):
        row("known", k, "both missing; the generated line adds what the trees state")
    elif k.startswith("status "):
        row("known", k, "generated `%s`; the real one `%s`: only a run says works or partial" % ((a or "absent")[:14], (b or "")[:50]))
    elif k in KEY_NOTES:
        row("known", k, "%s (generated %r, real %r)" % (KEY_NOTES[k], a, (b or "")[:40]))
    else:
        row("DIFFERS", k, "generated %r, real %r" % (a, b), False)

gf = {os.path.relpath(os.path.join(d, f), out + "/spaced") for d, _, fs in os.walk(out + "/spaced") for f in fs}
rf = {os.path.relpath(os.path.join(d, f), real) for d, _, fs in os.walk(real) if ".git" not in d.split(os.sep) for f in fs if f != ".git"}
for f in sorted(gf - rf):
    row("known" if f in GEN_ONLY_FILES else "DIFFERS", "file %s (generated only)" % f, GEN_ONLY_FILES.get(f, "not in the real repo"), f in GEN_ONLY_FILES)
for f in sorted(rf - gf):
    row("known" if f in REAL_ONLY_FILES else "DIFFERS", "file %s (real only)" % f, REAL_ONLY_FILES.get(f, "not generated"), f in REAL_ONLY_FILES)
for f in sorted(gf & rf):
    if f != "device.conf" and open(os.path.join(out, "spaced", f)).read() != open(os.path.join(real, f)).read():
        g_, r_ = (open(os.path.join(x, f)).read().split("\n") for x in (out + "/spaced", real))
        gc = [x for x in g_ if x and not x.startswith("#")]
        rc = [x for x in r_ if x and not x.startswith("#")]
        extra = [x for x in rc if x not in gc]
        miss = [x for x in gc if x not in rc]
        if miss:
            row("DIFFERS", "file %s" % f, "generated lines not in the real one: %s" % miss, False)
        else:
            row("known", "file %s" % f, "comments are worded differently%s" % (("; the real one adds a run-proven line: %s" % " / ".join(extra)) if extra else ""))

for kind in ("match", "known", "DIFFERS"):
    for k, w, why in sorted(x for x in rows if x[0] == kind):
        print("%-8s %-34s %s" % (k, w, why))
print("%d matches, %d known differences, %d unexplained" % tuple(sum(1 for x in rows if x[0] == k) for k in ("match", "known", "DIFFERS")))
sys.exit(1 if bad else 0)
