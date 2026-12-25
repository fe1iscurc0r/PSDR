#!/usr/bin/env python3
"""自包含 KiCad .kicad_sch 预览渲染脚本（支持 stub 导线，无需 KiCad 10、无需第三方 Python 包）。

仅用 Python 3 标准库解析 .kicad_sch（lib_symbols、symbol 实例、wire、global_label、no_connect、text），
生成内联 SVG，再调用本机 Chrome/Chromium headless（或 rsvg-convert / inkscape 兜底）栅格化为 PNG。

用法：
    python3 render_kicad_sch_png.py input.kicad_sch output.png \
        [--px-per-mm 18] [--title "标题"] [--subtitle "副标题"] [--crop x0 y0 w h]

绘制与自检规则：
- wire 用绿色导线画出（引脚端点到标签锚点），global_label 锚点精确位于导线末端；
- 标签文字一律水平正向绘制（angle=0 不旋转），justify right 向左延伸、left 向右、
  center top 在锚点下方居中、center bottom 在锚点上方居中；
- 标签框尺寸与布局求解器一致（LBL_FS=1.1mm、框高 1.85mm）；
- 渲染前自检并打印：标签-标签重叠数、标签-器件本体/位号/型号/DNP 标记重叠数；
- dnp=yes 器件画红色虚线框体，并自动寻找不压任何标签/器件/位号/型号的空位放红色 DNP 徽章；
- 含「端口映射待」的注记自动加浅黄底红框高亮框。
"""
import argparse
import html
import math
import os
import shutil
import struct
import subprocess
import sys
import tempfile


# ---------------- S 表达式解析（纯标准库） ----------------

class Node(list):
    pass


class Atom(str):
    pass


def tokenize(s):
    i, n = 0, len(s)
    while i < n:
        c = s[i]
        if c in "()":
            yield c
            i += 1
        elif c == '"':
            j = i + 1
            buf = []
            while j < n:
                ch = s[j]
                if ch == "\\" and j + 1 < n:
                    nxt = s[j + 1]
                    buf.append("\n" if nxt == "n" else ("\t" if nxt == "t" else nxt))
                    j += 2
                    continue
                if ch == '"':
                    break
                buf.append(ch)
                j += 1
            yield Atom("".join(buf))
            i = j + 1
        elif c.isspace():
            i += 1
        else:
            j = i
            while j < n and not s[j].isspace() and s[j] not in '()"':
                j += 1
            yield Atom(s[i:j])
            i = j


def parse_sch(text):
    root = Node()
    stack = [root]
    for tok in tokenize(text):
        if tok == "(":
            nd = Node()
            stack[-1].append(nd)
            stack.append(nd)
        elif tok == ")":
            stack.pop()
        else:
            stack[-1].append(tok)
    return root[0]


def tag(n):
    if isinstance(n, Node) and len(n) and isinstance(n[0], Atom):
        return str(n[0])
    return None


def kids(n, name):
    return [c for c in n if isinstance(c, Node) and tag(c) == name]


def kid(n, name):
    k = kids(n, name)
    return k[0] if k else None


def at_info(n):
    a = kid(n, "at")
    if not a:
        return (0.0, 0.0, 0.0)
    x, y = float(a[1]), float(a[2])
    ang = float(a[3]) if len(a) > 3 else 0.0
    return (x, y, ang)


def font_size(n, default):
    eff = kid(n, "effects")
    if eff:
        f = kid(eff, "font")
        if f:
            sz = kid(f, "size")
            if sz and len(sz) >= 3:
                return float(sz[1])
    return default


def is_hidden(n):
    for src in (n, kid(n, "effects")):
        if src:
            h = kid(src, "hide")
            if h:
                return len(h) < 2 or str(h[1]) != "no"
    return False


def justify_tokens(n):
    eff = kid(n, "effects")
    j = kid(eff, "justify") if eff else None
    return [str(v) for v in j[1:]] if j else []


def prop_map(inst):
    out = {}
    for p in kids(inst, "property"):
        nm = str(p[1])
        val = str(p[2])
        x, y, ang = at_info(p)
        out[nm] = (val, x, y, is_hidden(p), font_size(p, 1.27))
    return out


# ---------------- 文本宽度与标签几何（与布局求解器一致） ----------------

LBL_FS = 1.1
LBL_BH = 1.85


def char_em(c):
    o = ord(c)
    if o >= 0x2E80:
        return 1.0
    if c in "MW@":
        return 0.92
    if c in "mw":
        return 0.82
    if c.isdigit() or ("A" <= c <= "Z"):
        return 0.68
    if c == "$":
        return 0.62
    if c == "_":
        return 0.62
    if c in "iljt.,:;|!'` ":
        return 0.38
    if c in "+-=()[]/":
        return 0.55
    return 0.58


def text_w(s, fs):
    return sum(char_em(c) for c in s) * fs


def label_geom(name, x, y, ang, just_tokens):
    """返回 (bbox, text_x, text_y, text_anchor)。angle=0 时文字完全水平正向。"""
    fs = LBL_FS
    bw = text_w(name, fs) + 1.6
    bh = LBL_BH
    if abs(ang % 360) < 1e-3:
        hjust = "left"
        vjust = ""
        if "right" in just_tokens:
            hjust = "right"
        elif "center" in just_tokens:
            hjust = "center"
        if "top" in just_tokens:
            vjust = "top"
        elif "bottom" in just_tokens:
            vjust = "bottom"

        if vjust == "top":
            # 顶部对齐于锚点 y：文字在锚点下方
            bb = (x - bw / 2, y, x + bw / 2, y + bh)
            return bb, x, y + bh / 2, "middle"
        if vjust == "bottom":
            # 底部对齐于锚点 y：文字在锚点上方
            bb = (x - bw / 2, y - bh, x + bw / 2, y)
            return bb, x, y - bh / 2, "middle"
        if hjust == "right":
            return (x - bw, y - bh / 2, x, y + bh / 2), x - 0.8, y, "end"
        if hjust == "center":
            return (x - bw / 2, y - bh / 2, x + bw / 2, y + bh / 2), x, y, "middle"
        return (x, y - bh / 2, x + bw, y + bh / 2), x + 0.8, y, "start"
    elif abs(ang % 360 - 180) < 1e-3:
        # 兼容旧文件 angle=180 左标签：仍按水平正向绘制（不旋转倒置）
        return (x - bw, y - bh / 2, x, y + bh / 2), x - 0.8, y, "end"
    else:
        # 其它角度仅作兜底兼容（本页新布局全部为 angle=0）
        bb = (x - 1.0, y, x + 1.0, y + text_w(name, fs))
        return bb, x, y, "middle"


def overlap(b1, b2, tol=0.03):
    return (b1[0] < b2[2] - tol and b2[0] < b1[2] - tol and
            b1[1] < b2[3] - tol and b2[1] < b1[3] - tol)


def wire_segments(root):
    segs = []
    for w in kids(root, "wire"):
        pts_n = kid(w, "pts")
        if not pts_n:
            continue
        pts = [(float(xy[1]), float(xy[2])) for xy in kids(pts_n, "xy")]
        for a, b in zip(pts, pts[1:]):
            if a != b:
                segs.append((a, b))
    return segs


# ---------------- SVG 构建 ----------------

def render_svg(sch_path, px_per_mm=18.0, title="", subtitle="", crop=None, highlight=None):
    root = parse_sch(open(sch_path, encoding="utf-8").read())

    paper = kid(root, "paper")
    paper_w, paper_h = float(paper[2]), float(paper[3])
    tb = kid(root, "title_block")
    sch_title = str(kid(tb, "title")[1]) if (tb and kid(tb, "title")) else ""

    lib_defs = {}
    libs = kid(root, "lib_symbols")
    if libs:
        for s in kids(libs, "symbol"):
            lid = str(s[1])
            rects, pins = [], []
            for u in kids(s, "symbol"):
                for r in kids(u, "rectangle"):
                    st, en = kid(r, "start"), kid(r, "end")
                    rects.append((float(st[1]), float(st[2]), float(en[1]), float(en[2])))
                for p in kids(u, "pin"):
                    px, py, pa = at_info(p)
                    L = float(kid(p, "length")[1]) if kid(p, "length") else 3.81
                    nm_n = kid(p, "name")
                    num_n = kid(p, "number")
                    pname = str(nm_n[1]) if nm_n and len(nm_n) > 1 else ""
                    pnum = str(num_n[1]) if num_n and len(num_n) > 1 else ""
                    pins.append((pnum, pname, px, py, pa, L))
            lib_defs[lid] = (rects, pins)

    symbols = [s for s in kids(root, "symbol") if kid(s, "lib_id")]
    labels = kids(root, "global_label")
    ncs = kids(root, "no_connect")
    texts = kids(root, "text")
    wsegs = wire_segments(root)

    # 标签精确几何列表
    label_items = []
    for lab in labels:
        lx, ly, lang = at_info(lab)
        nm = str(lab[1])
        jt = justify_tokens(lab)
        bb, tx, ty, anc = label_geom(nm, lx, ly, lang, jt)
        label_items.append((nm, lx, ly, lang, bb, tx, ty, anc))

    # 器件本体与位号/型号盒（用于 DNP 徽章避让与标签自检）
    body_boxes = []
    prop_boxes = []
    for s in symbols:
        lid = str(kid(s, "lib_id")[1])
        ox, oy, rot = at_info(s)
        if lid in lib_defs:
            for x0, y0, x1, y1 in lib_defs[lid][0]:
                xs = [ox + x0, ox + x1]; ys = [oy - y0, oy - y1]
                body_boxes.append((min(xs), min(ys), max(xs), max(ys)))
        pm = prop_map(s)
        for key in ("Reference", "Value"):
            if key in pm and not pm[key][3]:
                val, px, py, _, _ = pm[key]
                w = text_w(val, max(1.34, 1.34))
                prop_boxes.append((px - w / 2, py - 0.72, px + w / 2, py + 0.72))

    note_boxes = []
    for t in texts:
        s = str(t[1])
        tx, ty, _ = at_info(t)
        fsz = font_size(t, 1.4)
        is_rev = ("端口映射待" in s or "rev-B" in s or "假设映射" in s or "控制映射" in s)
        rfs = fsz * (1.08 if (is_rev and not s.startswith("端口映射待")) else 1.0)
        mw = max(text_w(ln, rfs) for ln in s.split("\n"))
        note_boxes.append((tx, ty - 0.5, tx + mw, ty + rfs * 1.5))

    # DNP 徽章：先选避开标签/本体/位号/型号/注记的位置；标签本身不与徽章重叠另行复核
    dnp_badges = {}
    for s in symbols:
        dnp_n = kid(s, "dnp")
        if not (dnp_n and str(dnp_n[1]) == "yes"):
            continue
        pm = prop_map(s)
        ox, oy, _ = at_info(s)
        ref = pm.get("Reference", ("", ox, oy - 8))[0]
        ref_y = pm.get("Reference", ("", ox, oy - 8))[2]
        val_y = pm.get("Value", ("", ox, oy + 8))[2]
        bw, bh = 10.5, 3.4
        cands = [
            (ox, ref_y - 3.0), (ox, val_y + 3.0),
            (ox - 14.0, oy - 4.5), (ox + 14.0, oy - 4.5),
            (ox, ref_y - 6.2), (ox + 14.0, oy + 5.0), (ox - 14.0, oy + 5.0),
            (ox, ref_y - 9.0), (ox, val_y + 6.0),
        ]
        fixed_obs = body_boxes + prop_boxes + note_boxes
        label_bbs = [li[4] for li in label_items]
        chosen = None
        for cx, cy in cands:
            bb = (cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2)
            if (all(not overlap(bb, ob, tol=0.0) for ob in fixed_obs)
                    and all(not overlap(bb, lbb, tol=0.0) for lbb in label_bbs)):
                chosen = (cx, cy)
                break
        if chosen is None:
            chosen = (ox, ref_y - 3.0)
        dnp_badges[ref] = chosen
    badge_boxes = [(b[0] - 5.25, b[1] - 1.7, b[0] + 5.25, b[1] + 1.7) for b in dnp_badges.values()]

    # 渲染前自检（基于实际绘制几何）
    lbl_bbs = [li[4] for li in label_items]
    ll_ov = sum(1 for i in range(len(lbl_bbs)) for j in range(i + 1, len(lbl_bbs))
                if overlap(lbl_bbs[i], lbl_bbs[j], tol=0.03))
    lo_ov = 0
    for lb in lbl_bbs:
        for ob in body_boxes + prop_boxes + note_boxes + badge_boxes:
            if overlap(lb, ob, tol=0.03):
                lo_ov += 1
    # 标签是否压住 no_connect 或任意引脚端点
    nc_boxes = []
    for nc in ncs:
        nx, ny, _ = at_info(nc)
        nc_boxes.append((nx - 1.0, ny - 1.0, nx + 1.0, ny + 1.0))
    pin_pts_all = []
    for s in symbols:
        lid = str(kid(s, "lib_id")[1])
        ox, oy, _ = at_info(s)
        if lid in lib_defs:
            for pnum, pname, px, py, pa, L in lib_defs[lid][1]:
                pin_pts_all.append((ox + px, oy - py))
    for lb in lbl_bbs:
        for nx_b in nc_boxes:
            if overlap(lb, nx_b, tol=0.03):
                lo_ov += 1

    # 画布与 viewBox（裁剪图也加顶部横幅便于辨认）
    M, B = 8.0, 26.0
    if crop:
        cx0, cy0, cw, ch = crop
        view_x, view_y = cx0, cy0 - 16.0
        view_w, view_h = cw, ch + 16.0
    else:
        view_x, view_y = -M, -B
        view_w, view_h = paper_w + 2 * M, paper_h + B + M
    W_px = int(round(view_w * px_per_mm))
    H_px = int(round(view_h * px_per_mm))

    out = []
    a = out.append
    a(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W_px}" height="{H_px}" '
      f'viewBox="{view_x:.3f} {view_y:.3f} {view_w:.3f} {view_h:.3f}">')
    a("<defs><style><![CDATA[")
    a('text { font-family: "DejaVu Sans", "Noto Sans CJK SC", "Microsoft YaHei", sans-serif; }')
    a("]]></style></defs>")

    def esc(s):
        return html.escape(s, quote=True)

    a(f'<rect x="{view_x}" y="{view_y}" width="{view_w}" height="{view_h}" fill="#ffffff"/>')
    a(f'<rect x="0" y="0" width="{paper_w:.3f}" height="{paper_h:.3f}" fill="#ffffff" '
      'stroke="#666666" stroke-width="0.3"/>')

    # 注记高亮框与注记文字
    revb_texts = [t for t in texts if ("端口映射待" in str(t[1]) or "rev-B 出图预览" in str(t[1])
                                      or "假设映射（原脚" in str(t[1]) or "控制映射：" in str(t[1]))]
    if revb_texts:
        bxs0, bys0, bxs1, bys1 = [], [], [], []
        for t in revb_texts:
            s = str(t[1]); tx, ty, _ = at_info(t); fsz = font_size(t, 1.6)
            lines = s.split("\n")
            mw = max(text_w(ln, fsz) for ln in lines)
            bxs0.append(tx); bxs1.append(tx + mw); bys0.append(ty - 0.6); bys1.append(ty + len(lines) * fsz * 1.35)
        pad = 3.2
        x0, x1, y0, y1 = min(bxs0) - pad, max(bxs1) + pad, min(bys0) - pad, max(bys1) + pad
        a(f'<rect x="{x0:.3f}" y="{y0:.3f}" width="{x1-x0:.3f}" height="{y1-y0:.3f}" rx="1.5" '
          'fill="#fff8e1" fill-opacity="0.96" stroke="#d32f2f" stroke-width="0.55"/>')

    for t in texts:
        s = str(t[1]); tx, ty, tang = at_info(t); fsz = font_size(t, 1.4)
        just = justify_tokens(t) or ["left"]
        anchor = "middle" if "center" in just else ("end" if "right" in just else "start")
        baseline_shift = fsz * 0.82 if "top" in just else (-fsz * 0.2 if "bottom" in just else 0.0)
        is_rev = t in revb_texts
        is_head = s.startswith("端口映射待")
        col = "#c62828" if is_head else ("#3e2723" if is_rev else "#444444")
        fw = "700" if is_head else ("600" if is_rev else "400")
        render_fs = fsz * (1.08 if is_rev and not is_head else 1.0)
        a(f'<g transform="translate({tx:.3f},{ty:.3f}) rotate({-tang:.1f})">')
        for i, ln in enumerate(s.split("\n")):
            a(f'<text x="0" y="{baseline_shift + i * render_fs * 1.45:.3f}" font-size="{render_fs:.3f}" '
              f'fill="{col}" font-weight="{fw}" text-anchor="{anchor}">{esc(ln)}</text>')
        a("</g>")

    # 器件本体与引脚线
    for s in symbols:
        lid = str(kid(s, "lib_id")[1])
        if lid not in lib_defs:
            continue
        ox, oy, rot = at_info(s)
        pm = prop_map(s)
        ref = pm.get("Reference", ("", ox, oy))[0]
        dnp_n = kid(s, "dnp")
        is_dnp = bool(dnp_n and str(dnp_n[1]) == "yes")
        rects, pins = lib_defs[lid]
        for x0, y0, x1, y1 in rects:
            rx, ry = ox + min(x0, x1), oy - max(y0, y1)
            rw, rh = abs(x1 - x0), abs(y1 - y0)
            if is_dnp:
                a(f'<rect x="{rx:.3f}" y="{ry:.3f}" width="{rw:.3f}" height="{rh:.3f}" '
                  'fill="#fff3f3" stroke="#d32f2f" stroke-width="0.3" stroke-dasharray="1.0 0.55"/>')
            else:
                a(f'<rect x="{rx:.3f}" y="{ry:.3f}" width="{rw:.3f}" height="{rh:.3f}" '
                  'fill="#ffffff" stroke="#212121" stroke-width="0.24"/>')
        for pnum, pname, px, py, pa, L in pins:
            ex, ey = ox + px, oy - py
            rad = math.radians(pa)
            ix, iy = ex + L * math.cos(rad), ey - L * math.sin(rad)
            a(f'<line x1="{ex:.3f}" y1="{ey:.3f}" x2="{ix:.3f}" y2="{iy:.3f}" '
              'stroke="#333333" stroke-width="0.22"/>')
            if pname:
                if abs(math.sin(rad)) < 0.5 and math.cos(rad) > 0.5:
                    a(f'<text x="{ix+0.55:.3f}" y="{ey:.3f}" font-size="1.05" font-weight="600" '
                      f'fill="#1a237e" text-anchor="start" dominant-baseline="central">{esc(pname)}</text>')
                elif abs(math.sin(rad)) < 0.5 and math.cos(rad) < -0.5:
                    a(f'<text x="{ix-0.55:.3f}" y="{ey:.3f}" font-size="1.05" font-weight="600" '
                      f'fill="#1a237e" text-anchor="end" dominant-baseline="central">{esc(pname)}</text>')
                else:
                    mx, my = (ex + ix) / 2, (ey + iy) / 2
                    off = 0.85 if abs(pa - 90) < 1 else -0.85
                    anc = "start" if off > 0 else "end"
                    a(f'<text x="{mx+off:.3f}" y="{my:.3f}" font-size="1.0" font-weight="600" '
                      f'fill="#1a237e" text-anchor="{anc}" dominant-baseline="central">{esc(pname)}</text>')
            if pnum:
                mx, my = (ex + ix) / 2, (ey + iy) / 2
                a(f'<text x="{mx:.3f}" y="{my:.3f}" font-size="0.86" fill="#616161" text-anchor="middle" '
                  f'dominant-baseline="central" stroke="#ffffff" stroke-width="0.65" paint-order="stroke">'
                  f'{esc(pnum)}</text>')

    # 绘制 stub 导线（绿色导线，从引脚端点连到标签锚点）
    for (x1, y1), (x2, y2) in wsegs:
        a(f'<line x1="{x1:.3f}" y1="{y1:.3f}" x2="{x2:.3f}" y2="{y2:.3f}" '
          'stroke="#1b8a3c" stroke-width="0.28" stroke-linecap="round"/>')

    # Reference / Value
    for s in symbols:
        pm = prop_map(s)
        for key, col, fw in (("Reference", "#0b3d91", "700"), ("Value", "#1b5e20", "700")):
            if key not in pm:
                continue
            val, px, py, hid, fsz = pm[key]
            if hid or not val:
                continue
            rfs = max(fsz, 1.34)
            a(f'<text x="{px:.3f}" y="{py:.3f}" font-size="{rfs:.3f}" font-weight="{fw}" '
              f'fill="{col}" text-anchor="middle" dominant-baseline="central" '
              f'stroke="#ffffff" stroke-width="0.35" paint-order="stroke">{esc(val)}</text>')

    # DNP 徽章
    for ref, (cx, cy) in dnp_badges.items():
        bw, bh = 10.5, 3.4
        a(f'<rect x="{cx-bw/2:.3f}" y="{cy-bh/2:.3f}" width="{bw}" height="{bh}" rx="0.8" '
          'fill="#d00000" stroke="#ffffff" stroke-width="0.3"/>')
        a(f'<text x="{cx:.3f}" y="{cy:.05f}" font-size="2.3" font-weight="700" fill="#ffffff" '
          'text-anchor="middle" dominant-baseline="central">DNP</text>')

    # 标签底框（先全部画底框，避免遮字）
    for nm, lx, ly, lang, bb, tx, ty, anc in label_items:
        a(f'<rect x="{bb[0]:.3f}" y="{bb[1]:.3f}" width="{bb[2]-bb[0]:.3f}" height="{bb[3]-bb[1]:.3f}" '
          'rx="0.45" fill="#f4fbf5" stroke="#2e7d32" stroke-width="0.18"/>')

    # 标签文字 + 导线末端连接点（全部 angle=0 水平正向）
    for nm, lx, ly, lang, bb, tx, ty, anc in label_items:
        a(f'<text x="{tx:.3f}" y="{ty:.3f}" font-size="{LBL_FS:.3f}" font-weight="600" '
          f'fill="#0b5d1e" text-anchor="{anc}" dominant-baseline="central">{esc(nm)}</text>')
        # 若标签直接连导线，画一个小端点圆点标明导线末端与标签锚点重合处
        on_wire_end = any((abs(x2 - lx) < 1e-4 and abs(y2 - ly) < 1e-4) or
                          (abs(x1 - lx) < 1e-4 and abs(y1 - ly) < 1e-4) for (x1, y1), (x2, y2) in wsegs)
        if on_wire_end:
            a(f'<circle cx="{lx:.3f}" cy="{ly:.3f}" r="0.26" fill="#1b8a3c" stroke="#ffffff" stroke-width="0.12"/>')

    # no_connect 红叉（最上层）
    for nc in ncs:
        nx, ny, _ = at_info(nc)
        r = 0.85
        a(f'<path d="M {nx-r:.3f} {ny-r:.3f} L {nx+r:.3f} {ny+r:.3f} M {nx-r:.3f} {ny+r:.3f} L {nx+r:.3f} {ny-r:.3f}" '
          'stroke="#d32f2f" stroke-width="0.36" stroke-linecap="round" fill="none"/>')

    # 可选：给指定 refdes 画橙色虚线定位框（仅外框线，不遮挡文字；仅预览辅助，不属于原理图）
    if highlight:
        want = set(highlight)
        hl_boxes = {}
        ref_pins = {}
        for sym in symbols:
            lid = str(kid(sym, "lib_id")[1])
            ref = next((str(pr[2]) for pr in kids(sym, "property") if str(pr[1]) == "Reference"), "")
            if ref not in want or lid not in lib_defs:
                continue
            ox, oy, _ = at_info(sym)
            xs, ys, pts = [], [], set()
            for x0, y0, x1, y1 in lib_defs[lid][0]:
                xs.extend([ox + x0, ox + x1]); ys.extend([oy - y0, oy - y1])
            for pnum, pname, px, py, pa, L in lib_defs[lid][1]:
                pts.add((round(ox + px, 3), round(oy - py, 3)))
            pm = prop_map(sym)
            for key in ("Reference", "Value"):
                if key in pm and not pm[key][3]:
                    val, px, py, _, _ = pm[key]
                    w = text_w(val, 1.34) * 0.6
                    xs.extend([px - w / 2, px + w / 2]); ys.extend([py - 0.9, py + 0.9])
            hl_boxes[ref] = [min(xs), min(ys), max(xs), max(ys)]
            ref_pins[ref] = pts

        pt_to_ref = {}
        for ref, pts in ref_pins.items():
            for pt in pts:
                pt_to_ref[pt] = ref

        # 相连 stub 的另一端
        for h_seg in wsegs:
            p_a, p_b = (round(h_seg[0][0], 3), round(h_seg[0][1], 3)), (round(h_seg[1][0], 3), round(h_seg[1][1], 3))
            hit = pt_to_ref.get(p_a) or pt_to_ref.get(p_b)
            if hit:
                box = hl_boxes[hit]
                box[0] = min(box[0], h_seg[0][0], h_seg[1][0]); box[1] = min(box[1], h_seg[0][1], h_seg[1][1])
                box[2] = max(box[2], h_seg[0][0], h_seg[1][0]); box[3] = max(box[3], h_seg[0][1], h_seg[1][1])

        for l_item in label_items:
            lbb = l_item[4]
            kpt = (round(l_item[1], 3), round(l_item[2], 3))
            hit = pt_to_ref.get(kpt)
            if not hit:
                for h_seg in wsegs:
                    p_a = (round(h_seg[0][0], 3), round(h_seg[0][1], 3))
                    p_b = (round(h_seg[1][0], 3), round(h_seg[1][1], 3))
                    if p_a == kpt and p_b in pt_to_ref:
                        hit = pt_to_ref[p_b]; break
                    if p_b == kpt and p_a in pt_to_ref:
                        hit = pt_to_ref[p_a]; break
            if hit and hit in hl_boxes:
                box = hl_boxes[hit]
                box[0] = min(box[0], lbb[0]); box[1] = min(box[1], lbb[1])
                box[2] = max(box[2], lbb[2]); box[3] = max(box[3], lbb[3])

        for ref, box in hl_boxes.items():
            pad = 3.0
            x0, y0, x1, y1 = box[0]-pad, box[1]-pad, box[2]+pad, box[3]+pad
            out.append(f'<rect x="{x0:.3f}" y="{y0:.3f}" width="{x1-x0:.3f}" height="{y1-y0:.3f}" rx="1.0" '
                       'fill="none" stroke="#ff6f00" stroke-width="0.5" stroke-dasharray="2.2 1.2"/>')

    # 最上层不透明横幅（最后画，确保任何图纸元素都不会叠到标题上）
    if not crop:
        is_after = ("rev-B" in title) or ("改动后" in title) or ("after" in title.lower()) or ("stub" in title.lower())
        bar_col = "#1b5e20" if is_after else "#0d47a1"
        a(f'<rect x="{view_x:.3f}" y="{view_y:.3f}" width="{view_w:.3f}" height="{B - 2:.3f}" fill="#ffffff"/>')
        a(f'<rect x="0" y="-23.5" width="{paper_w:.3f}" height="21" rx="1.2" fill="{bar_col}"/>')
        a(f'<text x="5" y="-14.5" font-size="5.2" font-weight="700" fill="#ffffff" '
          f'dominant-baseline="central">{esc(title or sch_title)}</text>')
        a(f'<text x="5" y="-6.5" font-size="2.9" fill="#e8f0fe" '
          f'dominant-baseline="central">{esc(subtitle or sch_title)}</text>')
    else:
        cy0 = crop[1]
        a(f'<rect x="{view_x:.3f}" y="{view_y:.3f}" width="{view_w:.3f}" height="{cy0 - view_y:.3f}" fill="#ffffff"/>')
        a(f'<rect x="{view_x:.3f}" y="{view_y:.3f}" width="{view_w:.3f}" height="15.5" fill="#1b5e20"/>')
        a(f'<text x="{view_x + 3:.3f}" y="{view_y + 5.3:.3f}" font-size="3.5" font-weight="700" '
          f'fill="#ffffff" dominant-baseline="central">{esc(title or sch_title)}</text>')
        a(f'<text x="{view_x + 3:.3f}" y="{view_y + 11.4:.3f}" font-size="2.1" '
          f'fill="#e8f0fe" dominant-baseline="central">{esc(subtitle)}</text>')

    a("</svg>")
    stats = {
        "symbols": len(symbols), "labels": len(labels), "no_connect": len(ncs),
        "dnp": len(dnp_badges), "wires": len(wsegs),
        "label_label_overlaps": ll_ov, "label_other_overlaps": lo_ov,
        "width_px": W_px, "height_px": H_px,
    }
    return "\n".join(out), stats


# ---------------- SVG -> PNG 栅格化 ----------------

def read_png_size(path):
    with open(path, "rb") as f:
        hdr = f.read(24)
    if len(hdr) < 24 or hdr[:8] != b"\x89PNG\r\n\x1a\n":
        raise RuntimeError(f"输出不是有效 PNG: {path}")
    return struct.unpack(">II", hdr[16:24])


def find_chrome():
    cands = []
    env_bin = os.environ.get("CHROME_BIN")
    if env_bin:
        cands.append(env_bin)
    for nm in ("chrome", "chromium", "chromium-browser", "google-chrome", "google-chrome-stable"):
        w = shutil.which(nm)
        if w:
            cands.append(w)
    cands += ["/opt/google/chrome/chrome", "/usr/bin/chromium", "/usr/bin/google-chrome"]
    for p in cands:
        if p and os.path.isfile(p) and os.access(p, os.X_OK):
            try:
                with open(p, "rb") as f:
                    if f.read(4) == b"\x7fELF":
                        return p
            except OSError:
                pass
    for p in cands:
        if p and os.path.isfile(p) and os.access(p, os.X_OK):
            return p
    return None


def svg_to_png(svg_text, out_png, width_px, height_px):
    out_png = os.path.abspath(out_png)
    os.makedirs(os.path.dirname(out_png), exist_ok=True)
    chrome = find_chrome()
    tmpdir = tempfile.mkdtemp(prefix="ksch_render_")
    try:
        if chrome:
            html_path = os.path.join(tmpdir, "sheet.html")
            with open(html_path, "w", encoding="utf-8") as f:
                f.write("<!DOCTYPE html><html><head><meta charset='utf-8'>"
                        f"<style>html,body{{margin:0;padding:0;width:{width_px}px;height:{height_px}px;"
                        "overflow:hidden;background:#fff;}svg{display:block;}</style></head><body>"
                        + svg_text + "</body></html>")
            win_w, win_h = width_px, height_px
            env = dict(os.environ)
            env.pop("CHROME_WRAPPER", None)
            for _attempt in range(3):
                # 保持最小参数集，避免受管 Chrome 拒绝额外启动 flag
                cmd = [chrome, "--headless", "--no-sandbox", "--disable-gpu",
                       f"--screenshot={out_png}", f"--window-size={win_w},{win_h}",
                       "file://" + html_path]
                res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=180, env=env)
                if not os.path.isfile(out_png):
                    raise RuntimeError("Chrome 未生成 PNG:\n" + res.stderr.decode("utf-8", "ignore")[-1500:])
                aw, ah = read_png_size(out_png)
                if aw == width_px and ah == height_px:
                    return "chrome-headless"
                win_w += (width_px - aw)
                win_h += (height_px - ah)
            aw, ah = read_png_size(out_png)
            print(f"警告：PNG 实际尺寸 {aw}x{ah} 与期望 {width_px}x{height_px} 不一致", file=sys.stderr)
            return "chrome-headless"

        svg_path = os.path.join(tmpdir, "sheet.svg")
        with open(svg_path, "w", encoding="utf-8") as f:
            f.write(svg_text)
        rsvg = shutil.which("rsvg-convert")
        if rsvg:
            subprocess.run([rsvg, "-w", str(width_px), "-h", str(height_px), "-o", out_png, svg_path],
                           check=True, timeout=180)
            return "rsvg-convert"
        ink = shutil.which("inkscape")
        if ink:
            subprocess.run([ink, svg_path, "--export-type=png", f"--export-filename={out_png}",
                            f"--export-width={width_px}", f"--export-height={height_px}"],
                           check=True, timeout=180)
            return "inkscape"
        raise RuntimeError("找不到可用的 SVG 栅格化器（需要 Chrome/Chromium、rsvg-convert 或 inkscape）")
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser(description="自包含 KiCad .kicad_sch 高清 PNG 预览渲染器（支持 stub 导线）")
    ap.add_argument("input")
    ap.add_argument("output")
    ap.add_argument("--px-per-mm", type=float, default=18.0)
    ap.add_argument("--title", default="")
    ap.add_argument("--subtitle", default="")
    ap.add_argument("--crop", type=float, nargs=4, metavar=("X0", "Y0", "W", "H"), default=None)
    ap.add_argument("--highlight", default="", help="逗号分隔的位号列表，画橙色虚线定位框（仅预览辅助）")
    args = ap.parse_args()

    hl = [x.strip() for x in args.highlight.split(",") if x.strip()]
    svg, stats = render_svg(args.input, args.px_per_mm, args.title, args.subtitle, args.crop, hl)
    backend = svg_to_png(svg, args.output, stats["width_px"], stats["height_px"])
    aw, ah = read_png_size(os.path.abspath(args.output))
    print(f"已生成 {args.output}: {aw}x{ah} px ({os.path.getsize(args.output)} 字节), 后端={backend}, "
          f"器件={stats['symbols']}, 标签={stats['labels']}, 导线={stats['wires']}, "
          f"no_connect={stats['no_connect']}, DNP={stats['dnp']}, "
          f"标签-标签重叠={stats['label_label_overlaps']}, 标签-其它对象重叠={stats['label_other_overlaps']}")


if __name__ == "__main__":
    main()
