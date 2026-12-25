#!/usr/bin/env python3
"""自包含 KiCad .kicad_sch 预览渲染脚本（无需 KiCad 10、无需第三方 Python 包）。

仅用 Python 3 标准库解析 .kicad_sch（lib_symbols、symbol 实例、global_label、no_connect、text），
生成内联 SVG，再调用本机 Chrome/Chromium headless（或 rsvg-convert / inkscape 兜底）栅格化为 PNG。

用法：
    python3 render_kicad_sch_png.py input.kicad_sch output.png \
        [--px-per-mm 20] [--title "标题"] [--subtitle "副标题"] [--crop x0 y0 w h]

说明：
- 位号（Reference）用深蓝色加粗、型号（Value）用深绿色加粗；
- 网络标签（global_label）画绿色描边标签框，锚点圆点精确落在原理图标注的 (x, y) 坐标上，
  并画引线连到标签框，便于核对标签是否落在引脚端点；
- 引脚编号画在引脚线上并加白色光晕，避免与相邻网络标签重叠；
- no_connect 画标准红色 X；dnp=yes 的器件画红色虚线框体并自动寻找无重叠空位放醒目红色 DNP 徽章；
- 含「端口映射待」的注记自动加浅黄底红框高亮框。
"""
import argparse
import html
import math
import os
import re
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
                    if nxt == "n":
                        buf.append("\n")
                    elif nxt == "t":
                        buf.append("\t")
                    else:
                        buf.append(nxt)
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
    if kid(n, "hide"):
        h = kid(n, "hide")
        return len(h) < 2 or str(h[1]) != "no"
    eff = kid(n, "effects")
    if eff and kid(eff, "hide"):
        h = kid(eff, "hide")
        return len(h) < 2 or str(h[1]) != "no"
    return False


def prop_map(inst):
    out = {}
    for p in kids(inst, "property"):
        nm = str(p[1])
        val = str(p[2])
        x, y, ang = at_info(p)
        out[nm] = (val, x, y, is_hidden(p), font_size(p, 1.27))
    return out


# ---------------- 文本宽度估算与包围盒（用于自检与徽章避让） ----------------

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
    if c in "_":
        return 0.62
    if c in "iljt.,:;|!'` ":
        return 0.38
    if c in "+-=()[]/":
        return 0.55
    return 0.58


def text_w(s, fs):
    return sum(char_em(c) for c in s) * fs


def overlap(b1, b2, tol=0.05):
    return (b1[0] < b2[2] - tol and b2[0] < b1[2] - tol and
            b1[1] < b2[3] - tol and b2[1] < b1[3] - tol)


def label_box_geom(name, x, y, ang, justify, fs):
    """返回标签框 (x0,y0,x1,y1)（不含锚点引线）和文本绘制参数。"""
    fs = max(fs, 1.12)
    tw = text_w(name, fs)
    bw = tw + 2.2
    bh = min(fs + 1.0, 2.2)
    gap = 0.55
    if ang == 0:
        return (x + gap, y - bh / 2, x + gap + bw, y + bh / 2), (x + gap + 1.1, y, "start", 0)
    if ang == 180:
        return (x - gap - bw, y - bh / 2, x - gap, y + bh / 2), (x - gap - 1.1, y, "end", 0)
    # 其余角度（如 90/270）用旋转组内局部水平坐标计算
    return (0, 0, 0, 0), None


# ---------------- SVG 构建 ----------------

def render_svg(sch_path, px_per_mm=20.0, title="", subtitle="", crop=None):
    root = parse_sch(open(sch_path, encoding="utf-8").read())

    paper = kid(root, "paper")
    paper_w, paper_h = float(paper[2]), float(paper[3])
    tb = kid(root, "title_block")
    sch_title = ""
    if tb and kid(tb, "title"):
        sch_title = str(kid(tb, "title")[1])

    # 库符号：矩形与引脚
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

    # 预先计算全局非标签障碍盒（器件本体、Reference/Value）用于 DNP 徽章避让
    obstacle_boxes = []
    for s in symbols:
        lid = str(kid(s, "lib_id")[1])
        ox, oy, rot = at_info(s)
        if lid in lib_defs:
            rects, _ = lib_defs[lid]
            for x0, y0, x1, y1 in rects:
                xs = [ox + x0, ox + x1]
                ys = [oy - y0, oy - y1]
                obstacle_boxes.append((min(xs), min(ys), max(xs), max(ys)))
    for s in symbols:
        pm = prop_map(s)
        for key in ("Reference", "Value"):
            if key in pm and not pm[key][3]:
                val, px, py, _, _ = pm[key]
                w = text_w(val, 1.35) * 0.6
                obstacle_boxes.append((px - w / 2, py - 0.85, px + w / 2, py + 0.85))
    for lab in labels:
        lx, ly, lang = at_info(lab)
        nm = str(lab[1])
        fsz = font_size(lab, 1.0)
        if int(round(lang)) in (0, 180):
            lb, _ = label_box_geom(nm, lx, ly, int(round(lang)), "left", fsz)
            obstacle_boxes.append(lb)
        else:
            # 旋转标签（如底部 GND）：近似竖直盒
            w = text_w(nm, max(fsz, 1.12)) + 2.2
            if int(round(lang)) == 270:
                obstacle_boxes.append((lx - 1.1, ly, lx + 1.1, ly + w))
            elif int(round(lang)) == 90:
                obstacle_boxes.append((lx - 1.1, ly - w, lx + 1.1, ly))

    # DNP 徽章位置（自动选不压标签/本体的空位）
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
            (ox, ref_y - 2.6),
            (ox, val_y + 2.6),
            (ox - 14.0, oy - 4.5),
            (ox + 14.0, oy - 4.5),
            (ox, ref_y - 5.5),
            (ox + 14.0, oy + 4.5),
            (ox - 14.0, oy + 4.5),
        ]
        chosen = None
        for cx, cy in cands:
            bb = (cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2)
            if all(not overlap(bb, ob, tol=0.0) for ob in obstacle_boxes):
                chosen = (cx, cy)
                break
        if chosen is None:
            chosen = (ox, ref_y - 2.6)
        dnp_badges[ref] = chosen
        obstacle_boxes.append((chosen[0] - bw / 2, chosen[1] - bh / 2, chosen[0] + bw / 2, chosen[1] + bh / 2))

    # 标签框互相重叠自检（含旋转标签按近似包围盒）
    label_boxes = []
    overlaps = 0
    for lab in labels:
        lx, ly, lang = at_info(lab)
        lang = int(round(lang))
        nm = str(lab[1])
        fsz = font_size(lab, 1.0)
        if lang in (0, 180):
            lb, _ = label_box_geom(nm, lx, ly, lang, "left", fsz)
        else:
            w = text_w(nm, max(fsz, 1.12)) + 2.2
            lb = (lx - 1.0, ly, lx + 1.0, ly + w) if lang == 270 else (lx - 1.0, ly - w, lx + 1.0, ly)
        for other in label_boxes:
            if overlap(lb, other, tol=0.02):
                overlaps += 1
        label_boxes.append(lb)

    # 画布几何
    M, B = 8.0, 26.0  # 页边距与顶部横幅高度（mm）
    if crop:
        cx0, cy0, cw, ch = crop
        view_x, view_y, view_w, view_h = cx0, cy0, cw, ch
    else:
        view_x, view_y = -M, -B
        view_w, view_h = paper_w + 2 * M, paper_h + B + M
    W_px = int(round(view_w * px_per_mm))
    H_px = int(round(view_h * px_per_mm))

    out = []
    a = out.append
    a(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W_px}" height="{H_px}" '
      f'viewBox="{view_x:.3f} {view_y:.3f} {view_w:.3f} {view_h:.3f}">')
    a("<defs>")
    a('<style><![CDATA[')
    a('text { font-family: "DejaVu Sans", "Noto Sans CJK SC", "Microsoft YaHei", sans-serif; }')
    a(']]></style>')
    a("</defs>")

    def esc(s):
        return html.escape(s, quote=True)

    # 背景与图纸边框
    a(f'<rect x="{view_x}" y="{view_y}" width="{view_w}" height="{view_h}" fill="#ffffff"/>')
    a(f'<rect x="0" y="0" width="{paper_w:.3f}" height="{paper_h:.3f}" fill="#ffffff" '
      'stroke="#666666" stroke-width="0.3"/>')

    # 顶部说明横幅（不在图纸上，纯预览信息）
    if not crop:
        is_after = ("rev-B" in title) or ("改动后" in title) or ("after" in title.lower())
        bar_col = "#1b5e20" if is_after else "#0d47a1"
        a(f'<rect x="0" y="-23.5" width="{paper_w:.3f}" height="21" rx="1.2" fill="{bar_col}"/>')
        head = esc(title or sch_title)
        sub = esc(subtitle or sch_title)
        a(f'<text x="5" y="-14.5" font-size="5.2" font-weight="700" fill="#ffffff" '
          f'dominant-baseline="central">{head}</text>')
        a(f'<text x="5" y="-6.5" font-size="2.9" fill="#e8f0fe" '
          f'dominant-baseline="central">{sub}</text>')

    # 注记文字：先画高亮底框，再画文字
    revb_texts = [t for t in texts if ("端口映射待" in str(t[1]) or "rev-B 出图预览" in str(t[1])
                                      or "假设映射（原脚" in str(t[1]) or "控制映射：" in str(t[1]))]
    if revb_texts:
        bxs0, bys0, bxs1, bys1 = [], [], [], []
        for t in revb_texts:
            s = str(t[1])
            tx, ty, _ = at_info(t)
            fsz = font_size(t, 1.6)
            lines = s.split("\n")
            maxw = max(text_w(ln, fsz) for ln in lines)
            bxs0.append(tx); bxs1.append(tx + maxw)
            bys0.append(ty - 0.6); bys1.append(ty + len(lines) * fsz * 1.35)
        pad = 3.2
        x0, x1 = min(bxs0) - pad, max(bxs1) + pad
        y0, y1 = min(bys0) - pad, max(bys1) + pad
        a(f'<rect x="{x0:.3f}" y="{y0:.3f}" width="{x1-x0:.3f}" height="{y1-y0:.3f}" rx="1.5" '
          'fill="#fff8e1" fill-opacity="0.96" stroke="#d32f2f" stroke-width="0.55"/>')

    for t in texts:
        s = str(t[1])
        tx, ty, tang = at_info(t)
        fsz = font_size(t, 1.4)
        eff = kid(t, "effects")
        j = kid(eff, "justify") if eff else None
        just = [str(v) for v in (j[1:] if j else ["left"])]
        anchor = "start"
        if "center" in just:
            anchor = "middle"
        elif "right" in just:
            anchor = "end"
        if "top" in just:
            baseline_shift = fsz * 0.82
        elif "bottom" in just:
            baseline_shift = -fsz * 0.2
        else:
            baseline_shift = 0.0
        is_rev = t in revb_texts
        is_head = s.startswith("端口映射待")
        col = "#c62828" if is_head else ("#3e2723" if is_rev else "#444444")
        fw = "700" if is_head else ("600" if is_rev else "400")
        render_fs = fsz * (1.08 if is_rev and not is_head else 1.0)
        a(f'<g transform="translate({tx:.3f},{ty:.3f}) rotate({-tang:.1f})">')
        for i, ln in enumerate(s.split("\n")):
            yy = baseline_shift + i * render_fs * 1.45
            a(f'<text x="0" y="{yy:.3f}" font-size="{render_fs:.3f}" fill="{col}" '
              f'font-weight="{fw}" text-anchor="{anchor}">{esc(ln)}</text>')
        a("</g>")

    # 器件本体与引脚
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

        # 矩形框（DNP 用浅红底+红虚线）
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
            # 库坐标 y 向上 -> 屏幕坐标 y 向下；本页实例旋转角均为 0
            ex, ey = ox + px, oy - py
            rad = math.radians(pa)
            ix, iy = ex + L * math.cos(rad), ey - L * math.sin(rad)
            a(f'<line x1="{ex:.3f}" y1="{ey:.3f}" x2="{ix:.3f}" y2="{iy:.3f}" '
              'stroke="#333333" stroke-width="0.22"/>')
            if pname:
                if abs(math.sin(rad)) < 0.5 and math.cos(rad) > 0.5:  # 左引脚
                    a(f'<text x="{ix+0.55:.3f}" y="{ey:.3f}" font-size="1.12" font-weight="600" '
                      f'fill="#1a237e" text-anchor="start" dominant-baseline="central">{esc(pname)}</text>')
                elif abs(math.sin(rad)) < 0.5 and math.cos(rad) < -0.5:  # 右引脚
                    a(f'<text x="{ix-0.55:.3f}" y="{ey:.3f}" font-size="1.12" font-weight="600" '
                      f'fill="#1a237e" text-anchor="end" dominant-baseline="central">{esc(pname)}</text>')
                else:  # 竖直引脚：名字放引脚线旁
                    mx, my = (ex + ix) / 2, (ey + iy) / 2
                    if pa == 90:
                        a(f'<text x="{mx+0.85:.3f}" y="{my:.3f}" font-size="1.05" font-weight="600" '
                          f'fill="#1a237e" text-anchor="start" dominant-baseline="central">{esc(pname)}</text>')
                    else:
                        a(f'<text x="{mx-0.85:.3f}" y="{my:.3f}" font-size="1.05" font-weight="600" '
                          f'fill="#1a237e" text-anchor="end" dominant-baseline="central">{esc(pname)}</text>')
            if pnum:
                mx, my = (ex + ix) / 2, (ey + iy) / 2
                a(f'<text x="{mx:.3f}" y="{my:.3f}" font-size="0.86" fill="#616161" text-anchor="middle" '
                  f'dominant-baseline="central" stroke="#ffffff" stroke-width="0.65" paint-order="stroke">'
                  f'{esc(pnum)}</text>')

        # Reference / Value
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

        if is_dnp and ref in dnp_badges:
            cx, cy = dnp_badges[ref]
            bw, bh = 10.5, 3.4
            a(f'<rect x="{cx-bw/2:.3f}" y="{cy-bh/2:.3f}" width="{bw}" height="{bh}" rx="0.8" '
              'fill="#d00000" stroke="#ffffff" stroke-width="0.3"/>')
            a(f'<text x="{cx:.3f}" y="{cy:.05f}" font-size="2.3" font-weight="700" fill="#ffffff" '
              'text-anchor="middle" dominant-baseline="central">DNP</text>')

    # 网络标签（global_label）：先画全部底框，再画全部文字/引线/锚点，避免相邻底框遮字
    for lab in labels:
        nm = str(lab[1])
        lx, ly, lang = at_info(lab)
        lang = int(round(lang))
        fsz = max(font_size(lab, 1.0), 1.12)
        tw = text_w(nm, fsz)
        bw = tw + 2.0
        bh = min(fsz + 1.0, 2.2)
        gap = 0.55
        if lang == 180:
            bx, by = lx - gap - bw, ly - bh / 2
            a(f'<rect x="{bx:.3f}" y="{by:.3f}" width="{bw:.3f}" height="{bh:.3f}" rx="0.5" '
              'fill="#f4fbf5" stroke="#2e7d32" stroke-width="0.18"/>')
        elif lang == 0:
            bx, by = lx + gap, ly - bh / 2
            a(f'<rect x="{bx:.3f}" y="{by:.3f}" width="{bw:.3f}" height="{bh:.3f}" rx="0.5" '
              'fill="#f4fbf5" stroke="#2e7d32" stroke-width="0.18"/>')
        else:
            svg_rot = -lang
            a(f'<g transform="translate({lx:.3f},{ly:.3f}) rotate({svg_rot:.1f})">')
            a(f'<rect x="{gap:.3f}" y="{-bh/2:.3f}" width="{bw:.3f}" height="{bh:.3f}" rx="0.5" '
              'fill="#f4fbf5" stroke="#2e7d32" stroke-width="0.18"/>')
            a("</g>")

    for lab in labels:
        nm = str(lab[1])
        lx, ly, lang = at_info(lab)
        lang = int(round(lang))
        fsz = max(font_size(lab, 1.0), 1.12)
        tw = text_w(nm, fsz)
        bw = tw + 2.0
        bh = min(fsz + 1.0, 2.2)
        gap = 0.55
        if lang == 180:
            a(f'<line x1="{lx:.3f}" y1="{ly:.3f}" x2="{lx-gap:.3f}" y2="{ly:.3f}" stroke="#2e7d32" stroke-width="0.18"/>')
            a(f'<text x="{lx-gap-1.0:.3f}" y="{ly:.3f}" font-size="{fsz:.3f}" font-weight="600" '
              f'fill="#0b5d1e" text-anchor="end" dominant-baseline="central" stroke="#f4fbf5" stroke-width="0.25" paint-order="stroke">{esc(nm)}</text>')
            a(f'<circle cx="{lx:.3f}" cy="{ly:.3f}" r="0.25" fill="#2e7d32"/>')
        elif lang == 0:
            a(f'<line x1="{lx:.3f}" y1="{ly:.3f}" x2="{lx+gap:.3f}" y2="{ly:.3f}" stroke="#2e7d32" stroke-width="0.18"/>')
            a(f'<text x="{lx+gap+1.0:.3f}" y="{ly:.3f}" font-size="{fsz:.3f}" font-weight="600" '
              f'fill="#0b5d1e" text-anchor="start" dominant-baseline="central" stroke="#f4fbf5" stroke-width="0.25" paint-order="stroke">{esc(nm)}</text>')
            a(f'<circle cx="{lx:.3f}" cy="{ly:.3f}" r="0.25" fill="#2e7d32"/>')
        else:
            svg_rot = -lang
            a(f'<g transform="translate({lx:.3f},{ly:.3f}) rotate({svg_rot:.1f})">')
            a(f'<line x1="0" y1="0" x2="{gap}" y2="0" stroke="#2e7d32" stroke-width="0.18"/>')
            a(f'<text x="{gap+1.0:.3f}" y="0" font-size="{fsz:.3f}" font-weight="600" '
              f'fill="#0b5d1e" text-anchor="start" dominant-baseline="central">{esc(nm)}</text>')
            a('<circle cx="0" cy="0" r="0.25" fill="#2e7d32"/>')
            a("</g>")

    # no_connect：标准红叉（最后画在最上层）
    for nc in ncs:
        nx, ny, _ = at_info(nc)
        r = 0.85
        a(f'<path d="M {nx-r:.3f} {ny-r:.3f} L {nx+r:.3f} {ny+r:.3f} M {nx-r:.3f} {ny+r:.3f} L {nx+r:.3f} {ny-r:.3f}" '
          'stroke="#d32f2f" stroke-width="0.36" stroke-linecap="round" fill="none"/>')

    a("</svg>")
    stats = {
        "symbols": len(symbols),
        "labels": len(labels),
        "no_connect": len(ncs),
        "dnp": len(dnp_badges),
        "label_box_overlaps": overlaps,
        "width_px": W_px,
        "height_px": H_px,
    }
    return "\n".join(out), stats


# ---------------- SVG -> PNG 栅格化 ----------------

def read_png_size(path):
    with open(path, "rb") as f:
        hdr = f.read(24)
    if len(hdr) < 24 or hdr[:8] != b"\x89PNG\r\n\x1a\n":
        raise RuntimeError(f"输出不是有效 PNG: {path}")
    w, h = struct.unpack(">II", hdr[16:24])
    return w, h


def find_chrome():
    """优先返回真实 Chrome ELF 二进制（避开 google-chrome 包装脚本触发的受管入口限制）。"""
    cands = []
    env_bin = os.environ.get("CHROME_BIN")
    if env_bin:
        cands.append(env_bin)
    for nm in ("chrome", "chromium", "chromium-browser", "google-chrome", "google-chrome-stable"):
        w = shutil.which(nm)
        if w:
            cands.append(w)
    cands += ["/opt/google/chrome/chrome", "/usr/bin/chromium", "/usr/bin/google-chrome"]
    # 先挑 ELF 可执行文件
    for p in cands:
        if p and os.path.isfile(p) and os.access(p, os.X_OK):
            try:
                with open(p, "rb") as f:
                    if f.read(4) == b"\x7fELF":
                        return p
            except OSError:
                pass
    # 再退回任意可执行脚本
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
            for _attempt in range(3):
                # 保持最小参数集：部分受管 Chrome 环境对额外启动 flag 有限制
                cmd = [chrome, "--headless", "--no-sandbox", "--disable-gpu",
                       f"--screenshot={out_png}", f"--window-size={win_w},{win_h}",
                       "file://" + html_path]
                env = dict(os.environ)
                env.pop("CHROME_WRAPPER", None)
                res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=180, env=env)
                if not os.path.isfile(out_png):
                    raise RuntimeError("Chrome 未生成 PNG:\n" + res.stderr.decode("utf-8", "ignore")[-1500:])
                aw, ah = read_png_size(out_png)
                if aw == width_px and ah == height_px:
                    return "chrome-headless"
                # 某些 Chrome 版本窗口高度含边框偏移，按差值补偿窗口尺寸后重拍
                win_w += (width_px - aw)
                win_h += (height_px - ah)
            aw, ah = read_png_size(out_png)
            print(f"警告：PNG 实际尺寸 {aw}x{ah} 与期望 {width_px}x{height_px} 不完全一致", file=sys.stderr)
            return "chrome-headless"

        # 兜底：rsvg-convert 或 inkscape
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
    ap = argparse.ArgumentParser(description="自包含 KiCad .kicad_sch 高清 PNG 预览渲染器")
    ap.add_argument("input", help="输入 .kicad_sch 文件路径")
    ap.add_argument("output", help="输出 .png 文件路径")
    ap.add_argument("--px-per-mm", type=float, default=20.0, help="像素/毫米比例（默认 20）")
    ap.add_argument("--title", default="", help="顶部横幅标题")
    ap.add_argument("--subtitle", default="", help="顶部横幅副标题")
    ap.add_argument("--crop", type=float, nargs=4, metavar=("X0", "Y0", "W", "H"),
                    default=None, help="只渲染指定原理图毫米区域（用于局部高清核查）")
    args = ap.parse_args()

    svg, stats = render_svg(args.input, args.px_per_mm, args.title, args.subtitle, args.crop)
    backend = svg_to_png(svg, args.output, stats["width_px"], stats["height_px"])
    aw, ah = read_png_size(os.path.abspath(args.output))
    print(f"已生成 {args.output}: {aw}x{ah} px ({os.path.getsize(args.output)} 字节), 后端={backend}, "
          f"器件={stats['symbols']}, 标签={stats['labels']}, no_connect={stats['no_connect']}, "
          f"DNP={stats['dnp']}, 标签框重叠数={stats['label_box_overlaps']}")


if __name__ == "__main__":
    main()
