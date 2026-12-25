#!/usr/bin/env python3
"""Report connection conflicts and floating/dangling connections in KiCad schematics.

扩展版（支持引脚 -> stub 导线 -> global_label 拓扑，同时兼容原版“标签直接贴脚”页面）：

连通模型：
- 引脚端点、global_label 锚点、no_connect 标记在坐标相同（或落在导线线段上）时导通；
- (wire (pts (xy ...) (xy ...))) 的各线段本身导电，线段上的引脚/标签/其它线端点并入同一连通分量。

0 冲突（conflicts）判定：
1. 同一坐标点聚集超过一个不同器件 ref 的引脚，或超过一个不同名的 global_label（原版规则）；
2. 同一连通分量内出现两个及以上不同名称的 global_label（不同网络被导线或重合点短接）；
3. 含导线的连通分量内出现两个及以上不同 (ref, pin) 引脚（导线直接把两个器件脚连在一起）；
4. no_connect 所在连通分量还带有导线或网络标签（no_connect 被接到网络上）。

0 悬空（dangling）判定：
1. 每个器件引脚都必须有电气归属：要么经网络连到恰好一个 global_label，要么直接挂 no_connect；
2. 每个 global_label 所在的连通分量必须连到至少一个器件引脚（标签不能孤立悬空）；
3. 每根导线线段的每个端点都必须落在引脚端点、标签锚点或另一根导线上（无悬空线头）；
4. 若引脚通过导线连到标签（stub 模式），导线长度须在 1.27–2.54 mm 内且沿该引脚朝向出线，
   挂在导线末端的 global_label 旋转角须为 0（文字水平正向，不旋转倒置）。

保留原 API：check(path) -> (connection_points, conflicts)。
main() 在总冲突或总悬空非零时返回非零退出码。

Usage:
    python tools/kicad_sch_geomcheck.py dist/kicad/PSDR_2.6.1.kicad_sch
"""
import argparse
import glob
import math
import os
import sys


def tokenize(text):
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if c in "()":
            yield c
            i += 1
        elif c == '"':
            j = i + 1
            buf = []
            while j < n:
                if text[j] == "\\" and j + 1 < n:
                    buf.append(text[j + 1])
                    j += 2
                    continue
                if text[j] == '"':
                    break
                buf.append(text[j])
                j += 1
            yield ("str", "".join(buf))
            i = j + 1
        elif c.isspace():
            i += 1
        else:
            j = i
            while j < n and not text[j].isspace() and text[j] not in '()"':
                j += 1
            yield ("atom", text[i:j])
            i = j


def parse(text):
    stack = [[]]
    for tok in tokenize(text):
        if tok == "(":
            stack.append([])
        elif tok == ")":
            node = stack.pop()
            stack[-1].append(node)
        else:
            stack[-1].append(tok[1])
    return stack[0][0]


def kids(node, name):
    return [c for c in node if isinstance(c, list) and c and c[0] == name]


def kid(node, name):
    found = kids(node, name)
    return found[0] if found else None


def at_xy(node):
    a = kid(node, "at")
    return (round(float(a[1]), 3), round(float(a[2]), 3))


def lib_pins(root):
    out = {}
    libs = kid(root, "lib_symbols")
    if not libs:
        return out
    for sym in kids(libs, "symbol"):
        name = sym[1]
        pins = {}
        for unit in kids(sym, "symbol"):
            for pin in kids(unit, "pin"):
                num = kid(pin, "number")[1]
                x, y = at_xy(pin)
                pins[num] = (x, y)
        out[name] = pins
    return out


def lib_pin_angles(root):
    """返回 {lib_id: {pin_num: angle_deg}}，用于核对 stub 出线方向。"""
    out = {}
    libs = kid(root, "lib_symbols")
    if not libs:
        return out
    for sym in kids(libs, "symbol"):
        d = {}
        for unit in kids(sym, "symbol"):
            for pin in kids(unit, "pin"):
                num = kid(pin, "number")[1]
                a = kid(pin, "at")
                d[num] = float(a[3]) if len(a) > 3 else 0.0
        out[sym[1]] = d
    return out


def point_key(x, y):
    return (round(x, 3), round(y, 3))


def wire_segments(root):
    """提取所有顶层 (wire ...) 的线段（支持多拐点 polyline）。"""
    segs = []
    for w in kids(root, "wire"):
        pts_n = kid(w, "pts")
        if not pts_n:
            continue
        pts = []
        for xy in kids(pts_n, "xy"):
            x, y = round(float(xy[1]), 3), round(float(xy[2]), 3)
            if not pts or pts[-1] != (x, y):
                pts.append((x, y))
        for a, b in zip(pts, pts[1:]):
            if a != b:
                segs.append((a, b))
    return segs


def point_on_seg(pt, a, b, eps=1e-3):
    px, py = pt; ax, ay = a; bx, by = b
    dx, dy = bx - ax, by - ay
    if abs(dx) < 1e-9 and abs(dy) < 1e-9:
        return math.hypot(px - ax, py - ay) <= eps
    cross = (px - ax) * dy - (py - ay) * dx
    if abs(cross) > eps * max(1.0, math.hypot(dx, dy)):
        return False
    dot = (px - ax) * dx + (py - ay) * dy
    return -eps <= dot <= dx * dx + dy * dy + eps


class DSU:
    def __init__(self):
        self.p = {}

    def find(self, x):
        self.p.setdefault(x, x)
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.p[rb] = ra


def check_full(path):
    text = open(path, encoding="utf-8").read()
    root = parse(text)
    pins = lib_pins(root)
    angles = lib_pin_angles(root)
    dsu = DSU()

    pin_items = []       # (pt, ref, num, outward_dx, outward_dy)
    lab_items = []       # (pt, name, angle)
    nc_items = []        # pt
    objects = {}

    for sym in kids(root, "symbol"):
        lib_id = kid(sym, "lib_id")
        if not lib_id:
            continue
        ref = ""
        for prop in kids(sym, "property"):
            if prop[1] == "Reference":
                ref = prop[2]
                break
        ox, oy = at_xy(sym)
        for num, (x, y) in pins[lib_id[1]].items():
            pt = point_key(ox + x, oy - y)
            pa = angles[lib_id[1]].get(num, 0.0)
            rad = math.radians(pa)
            # lib y 向上 -> 屏幕 y 向下：引脚外指方向为 (-cos(pa), sin(pa))
            odx, ody = -math.cos(rad), math.sin(rad)
            pin_items.append((pt, ref, num, odx, ody))
            objects.setdefault(pt, []).append(("pin", ref, num))
            dsu.find(pt)

    for lab in kids(root, "global_label"):
        pt = at_xy(lab)
        a = kid(lab, "at")
        lang = float(a[3]) if len(a) > 3 else 0.0
        lab_items.append((pt, lab[1], lang))
        objects.setdefault(pt, []).append(("label", lab[1]))
        dsu.find(pt)

    for nc in kids(root, "no_connect"):
        pt = at_xy(nc)
        nc_items.append(pt)
        objects.setdefault(pt, []).append(("nc",))
        dsu.find(pt)

    segs = wire_segments(root)
    all_pts = set(objects.keys())
    for a, b in segs:
        dsu.union(a, b)
        all_pts.add(a)
        all_pts.add(b)
        dsu.find(a)
        dsu.find(b)

    # 把落在导线线段上的引脚/标签/NC/其它线端点并入同一连通节点（支持 T 接与线端接触）
    pts_list = sorted(all_pts)
    for a, b in segs:
        for pt in pts_list:
            if point_on_seg(pt, a, b):
                dsu.union(a, pt)

    # 汇总每个连通分量的组成
    comps = {}
    for pt in all_pts:
        r = dsu.find(pt)
        comps.setdefault(r, {"pts": set(), "pins": set(), "labels": [], "ncs": [], "wires": []})
    for pt, ref, num, _, _ in pin_items:
        comps[dsu.find(pt)]["pins"].add((ref, num))
        comps[dsu.find(pt)]["pts"].add(pt)
    for pt, name, _ in lab_items:
        comps[dsu.find(pt)]["labels"].append(name)
        comps[dsu.find(pt)]["pts"].add(pt)
    for pt in nc_items:
        comps[dsu.find(pt)]["ncs"].append(pt)
        comps[dsu.find(pt)]["pts"].add(pt)
    for a, b in segs:
        r = dsu.find(a)
        comps[r]["wires"].append((a, b))
        comps[r]["pts"].update((a, b))

    conflicts = []
    # 1) 原版同点冲突规则
    for pt, items in sorted(objects.items()):
        refs = {i[1] for i in items if i[0] == "pin"}
        labels = {i[1] for i in items if i[0] == "label"}
        if len(refs) > 1 or len(labels) > 1:
            conflicts.append(("point_clash", pt, items))

    # 2)-4) 连通分量级冲突（不同网短接、导线连两引脚、NC 上网络）
    for r, c in comps.items():
        uniq_labels = sorted(set(c["labels"]))
        if len(uniq_labels) > 1:
            conflicts.append(("net_label_short", sorted(c["pts"])[:3], uniq_labels))
        if c["wires"] and len(c["pins"]) > 1:
            conflicts.append(("wire_pin_short", sorted(c["pts"])[:3], sorted(c["pins"])))
        if c["ncs"] and (c["wires"] or c["labels"]):
            conflicts.append(("nc_on_net", sorted(c["pts"])[:3], c["labels"]))

    dangling = []
    stats = {"pins": len(pin_items), "labels": len(lab_items), "nc": len(nc_items),
             "wires": len(segs), "stubs": 0}

    # 引脚悬空检查
    for pt, ref, num, _, _ in pin_items:
        c = comps[dsu.find(pt)]
        ul = set(c["labels"])
        ok_nc = (len(c["ncs"]) >= 1 and not c["wires"] and not ul)
        ok_lbl = (len(ul) == 1 and not c["ncs"])
        if not (ok_nc or ok_lbl):
            dangling.append(("floating_pin", (ref, num), pt))

    # 标签悬空检查（所在连通分量必须含引脚）
    for pt, name, _ in lab_items:
        c = comps[dsu.find(pt)]
        if len(c["pins"]) == 0:
            dangling.append(("floating_label", name, pt))

    # 导线线头悬空检查：端点必须在引脚点、标签点或与其它导线相接
    pin_pt_set = {p[0] for p in pin_items}
    lab_pt_set = {p[0] for p in lab_items}
    wire_ep_count = {}
    for a, b in segs:
        for e in (a, b):
            wire_ep_count[e] = wire_ep_count.get(e, 0) + 1
    for a, b in segs:
        for e in (a, b):
            on_other_wire = False
            for a2, b2 in segs:
                if (a2, b2) == (a, b) or (a2, b2) == (b, a):
                    continue
                if point_on_seg(e, a2, b2):
                    on_other_wire = True
                    break
            if not (e in pin_pt_set or e in lab_pt_set or on_other_wire or wire_ep_count.get(e, 0) >= 2):
                dangling.append(("dangling_wire_end", e, (a, b)))

    # stub 几何检查：凡有导线的连通分量，核验长度 1.27–2.54mm、沿引脚外指方向、标签角度为 0
    pin_lookup = {(ref, num): (pt, odx, ody) for pt, ref, num, odx, ody in pin_items}
    for r, c in comps.items():
        if not c["wires"]:
            continue
        if len(c["wires"]) == 1 and len(c["pins"]) == 1 and len(set(c["labels"])) == 1:
            stats["stubs"] += 1
            a, b = c["wires"][0]
            length = math.hypot(b[0] - a[0], b[1] - a[1])
            pk = next(iter(c["pins"]))
            ppt, odx, ody = pin_lookup[pk]
            # 起点应为引脚端点，另一端为导线末端（标签位置）
            if point_key(*ppt) == a:
                end = b
            elif point_key(*ppt) == b:
                end = a
            else:
                end = None
            if end is None or not (1.27 - 1e-3 <= length <= 2.54 + 1e-3):
                dangling.append(("stub_length_or_origin", pk, (a, b, round(length, 3))))
            else:
                # 出线方向须与外指单位向量同向（点积为正、叉积为 0）
                vx, vy = end[0] - ppt[0], end[1] - ppt[1]
                dot = vx * odx + vy * ody
                cross = abs(vx * ody - vy * odx)
                if dot <= 0 or cross > 1e-3:
                    dangling.append(("stub_direction", pk, (ppt, end)))
            # 导线末端标签须 angle=0（水平正向）
            for lpt, lname, lang in lab_items:
                if point_key(*lpt) in c["pts"] and abs(lang % 360.0) > 1e-3:
                    dangling.append(("stub_label_angle", lname, (lpt, lang)))

    return {
        "points": len(objects),
        "conflicts": conflicts,
        "dangling": dangling,
        "stats": stats,
        "net_of_pin": _net_map(comps, pin_items),
    }


def _net_map(comps, pin_items):
    """导出 {(ref, pin): {"nets": tuple(sorted(set(label_names))), "nc": bool}} 便于跨版本对拍。"""
    out = {}
    # 以点查 root 反向索引
    for r, c in comps.items():
        nets = tuple(sorted(set(c["labels"])))
        nc = bool(c["ncs"])
        for ref, num in c["pins"]:
            out[(ref, str(num))] = (nets, nc)
    return out


def check(path):
    """向后兼容原接口，返回 (连接点数, 冲突列表)。"""
    r = check_full(path)
    return r["points"], r["conflicts"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root")
    ap.add_argument("--only", action="store_true", help="只检查指定文件本身，不连带检查同目录 -pXX 分页")
    args = ap.parse_args()
    base = args.root[:-len(".kicad_sch")]
    files = [args.root] if args.only else [args.root] + sorted(glob.glob(base + "-p*.kicad_sch"))
    bad_c = 0
    bad_d = 0
    for path in files:
        r = check_full(path)
        s = r["stats"]
        print(f"{os.path.basename(path)}: connection points {r['points']}, "
              f"conflicts {len(r['conflicts'])}, dangling {len(r['dangling'])}, "
              f"stubs {s['stubs']} (pins {s['pins']}, labels {s['labels']}, wires {s['wires']})")
        for item in (r["conflicts"][:8] + r["dangling"][:8]):
            print("   ", item)
        bad_c += len(r["conflicts"])
        bad_d += len(r["dangling"])
    print(f"total conflicts {bad_c}")
    print(f"total dangling {bad_d}")
    return 1 if (bad_c or bad_d) else 0


if __name__ == "__main__":
    sys.exit(main())
