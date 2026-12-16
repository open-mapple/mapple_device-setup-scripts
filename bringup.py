#!/usr/bin/env python3
"""mapple-bringup: a MediaTek phone's open Android trees -> a device repo skeleton, a match report and a porting brief.

Facts only: nothing of the trees' files is copied, every fact says where it was read. See README.md.
"""
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render  # noqa: E402
from areas import AREAS  # noqa: E402
from ctx import Ctx  # noqa: E402


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("name", help="the device's codename (spaced)")
    p.add_argument("--android-device", required=True, help="the phone's Android device tree SOURCE, the repository android_device_<brand>_<codename> (it has BoardConfig.mk and "
                   "device.mk), with the inherited android_device_<brand>_<soc>-common trees beside it. Source trees, not a firmware dump")
    p.add_argument("--android-kernel", required=True, help="the vendor's Android kernel SOURCE for the phone (it has arch/arm64/boot/dts and arch/arm64/configs). "
                   "A source tree, not a firmware dump")
    p.add_argument("--soc", help="the MediaTek SoC (mt6768); without it the trees must name it, and the run stops if they do not")
    p.add_argument("--project", help="the vendor's project name or number in the dts overlay's file name")
    p.add_argument("--overlay", action="append", default=[], help="the board's dts overlay file in the kernel's mediatek dts directory (repeatable)")
    p.add_argument("--fdt", help="the phone's own device tree (/sys/firmware/fdt), identifiers masked")
    p.add_argument("--gpt", help="the phone's GPT (first 34 blocks of the disk), identifiers masked")
    p.add_argument("--ours", action="append", default=[], help="Open Mapple's driver sources, for the match report (optional, repeatable): folders of a repo sync of our manifest, "
                   "such as kernel/mediatek/mt6781 and mapple/loader")
    p.add_argument("--line", choices=("sydney", "crystal"), default="sydney",
                   help="the release line's device.conf: sydney (iOS 16, with adt.py, the default) or crystal (iPadOS 18, adt flags, a 25 GiB root)")
    p.add_argument("--board", help="crystal: the board the root answers to (J172), when it is not the iPhone XS's D321")
    p.add_argument("--xs-parts", choices=("0", "1"), default="1", help="crystal: 0 to take nothing from the iPhone XS image")
    p.add_argument("--slow-boot", action="store_true", help="crystal: seed LastSystemVersion, for a core slow enough that DataMigration holds SpringBoard back")
    p.add_argument("--title")
    p.add_argument("--maintainer", default="unmaintained")
    p.add_argument("--out", default="out")
    a = p.parse_args(argv)
    for opt, val in (("--board", a.board), ("--xs-parts", a.xs_parts != "1"), ("--slow-boot", a.slow_boot)):
        if val and a.line != "crystal":
            sys.exit("mapple-bringup: %s is for --line crystal" % opt)
    if a.board and not re.fullmatch(r"\w+", a.board):
        sys.exit("mapple-bringup: --board is a board name such as J172, not %r" % a.board)
    c = Ctx(a.name, a.android_device, a.android_kernel, a.project, a.fdt, a.gpt, a.ours, None, a.title, a.maintainer, soc=a.soc, overlays=a.overlay)
    c.line, c.root_board, c.xs_parts, c.slow_boot = a.line, a.board, a.xs_parts, a.slow_boot
    for area in AREAS:
        area.run(c)
    render.write(c, a.out)
    n = sum(len(v) for v in c.facts.values())
    empty = render.empty_values(c, a.out)
    if empty:
        print("Empty, for you to fill (each has a comment; mka stops on an empty required one): " +
              "; ".join("%s: %s" % (f, ", ".join(k for g, k in empty if g == f)) for f in dict.fromkeys(f for f, _ in empty)))
    print("%s: %d facts, %d gaps, %d probes -> %s" % (a.name, n, len(c.gaps), len(c.probes), a.out))


if __name__ == "__main__":
    main()
