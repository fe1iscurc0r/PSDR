#!/usr/bin/env python3
"""用扩展 geomcheck 比较两个 p09 版本每个 (ref, pin) 的网络与 no_connect 归属是否完全一致。

用法：
    python3 verify_pin_nets.py 旧版.kicad_sch 新版.kicad_sch [kicad_sch_geomcheck.py所在目录]
"""
import os
import sys


def main():
    a, b = sys.argv[1], sys.argv[2]
    gdir = sys.argv[3] if len(sys.argv) > 3 else os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, gdir)
    import kicad_sch_geomcheck as g
    ma = g.check_full(a)["net_of_pin"]
    mb = g.check_full(b)["net_of_pin"]
    if set(ma) != set(mb):
        only_a = sorted(set(ma) - set(mb))
        only_b = sorted(set(mb) - set(ma))
        print("引脚集合不同:", only_a[:5], only_b[:5])
        return 1
    diff = [k for k in sorted(ma) if ma[k] != mb[k]]
    print(f"pins={len(ma)}, diffs={len(diff)}")
    for k in diff[:10]:
        print(" ", k, ma[k], "!=", mb[k])
    return 1 if diff else 0


if __name__ == "__main__":
    sys.exit(main())
