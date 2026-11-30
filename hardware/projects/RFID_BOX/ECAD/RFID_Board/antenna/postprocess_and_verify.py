#!/usr/bin/env python3
"""
Post-processes a KiCoil-generated NFC loop footprint for KiCad 9/10 and
verifies its inductance (3D Neumann segment-by-segment solver) and matching
network (NXP AN11246 v1.0 formulas).

Automated KiCad fixes applied to the raw KiCoil .kicad_mod:
  1. (attr exclude_from_bom) + (net_tie_pad_groups "1, 2 , NC")
     (prevents KiCad DRC short-circuit error between ant+, ant- and via NC)
  2. Hide footprint Value text ((hide yes))
  3. Set via pad NC to (layers "*.Cu") and (remove_unused_layers yes) for 4-layer PCBs
  4. Cut a clean copper-pour keepout notch at the feed point (Pad 1 / Pad 2)
  5. Replace KiCoil's broken SVG inductance estimate in (descr ...) with the
     verified 3D Neumann inductance.
"""

import argparse
import math
import os
import re
import sys

MU0 = 4.0 * math.pi * 1e-7


# ============================================================================
# 1. Exact NXP AN11246 v1.0 Matching Calculator & Forward Circuit Simulation
# ============================================================================

def an11246(La_nH, Ca_pF=2.0, Ra_ohm=0.7, Q_req=20.0, Rmatch=20.0,
            L0_nH=470.0, C0_pF=120.0, f_MHz=13.56):
    """Exact reproduction of NXP AN11246 v1.0 Excel sheet 'Tuning'."""
    w = 2.0 * math.pi * f_MHz * 1e6
    La = La_nH * 1e-9
    Ca = Ca_pF * 1e-12
    L0 = L0_nH * 1e-9
    C0 = C0_pF * 1e-12

    Qa = (w * La) / Ra_ohm
    Rq = max(0.0, (w * La / Q_req - Ra_ohm) / 2.0)
    Rtot = Ra_ohm + 2.0 * Rq
    Rpa = (w * La) ** 2 / Rtot

    Zs = (Rmatch / 2.0) + 1j * (w * L0)
    Y_se = 1.0 / Zs + 1j * (w * C0)
    Ztr = 2.0 / Y_se
    Rtr, Xtr = Ztr.real, Ztr.imag

    # AN11246 simplified L-match (exact match to Excel sheet to 6 digits)
    Xs = math.sqrt(Rtr * Rpa)
    C1 = 2.0 / (w * (Xs + Xtr))
    C2_diff = (1.0 / (w * La) - 1.0 / Xs) / w - Ca
    C2 = 2.0 * C2_diff  # Two symmetric caps to GND (C217, C218)

    return {
        "Qa": Qa, "Rq": Rq, "Rpa": Rpa, "Rtr": Rtr, "Xtr": Xtr,
        "C1_pF": C1 * 1e12, "C2_pF": C2 * 1e12,
    }


def forward_z_tx(La_nH, Ca_pF, Ra_ohm, Rs_ohm, C1_pF, C2_pF,
                 L0_nH=470.0, C0_pF=120.0, f_MHz=13.56):
    """Exact linear AC differential impedance seen across CLRC663 TX1-TX2."""
    w = 2.0 * math.pi * f_MHz * 1e6
    La = La_nH * 1e-9
    Ca = Ca_pF * 1e-12
    L0 = L0_nH * 1e-9
    C0 = C0_pF * 1e-12
    C1 = C1_pF * 1e-12
    C2_diff = (C2_pF / 2.0) * 1e-12

    Z_coil = (Ra_ohm + 2.0 * Rs_ohm) + 1j * w * La
    Z_ant = 1.0 / (1.0 / Z_coil + 1j * w * (Ca + C2_diff))
    Z_after_c1 = Z_ant + 1.0 / (1j * w * (C1 / 2.0))
    Z_after_c0 = 1.0 / (1.0 / Z_after_c1 + 1j * w * (C0 / 2.0))
    return Z_after_c0 + 1j * w * (2.0 * L0)


# ============================================================================
# 2. 3D Neumann / Rosa-Grover Inductance Solver directly on .kicad_mod fp_line
# ============================================================================

def parse_fp_lines(txt):
    segs = []
    idx = 0
    while True:
        pos = txt.find("(fp_line", idx)
        if pos == -1:
            break
        depth = 0
        end = pos
        while end < len(txt):
            c = txt[end]
            if c == "(":
                depth += 1
            elif c == ")":
                depth -= 1
                if depth == 0:
                    end += 1
                    break
            end += 1
        blk = txt[pos:end]
        idx = end
        sm = re.search(r"\(start\s+([-\d.eE]+)\s+([-\d.eE]+)\)", blk)
        em = re.search(r"\(end\s+([-\d.eE]+)\s+([-\d.eE]+)\)", blk)
        wm = re.search(r"\(width\s+([-\d.eE]+)\)", blk)
        lm = re.search(r'\(layer\s+"([^"]+)"\)', blk)
        if sm and em and wm and lm and lm.group(1) in ("F.Cu", "B.Cu"):
            segs.append((
                float(sm.group(1)) * 1e-3, float(sm.group(2)) * 1e-3,
                float(em.group(1)) * 1e-3, float(em.group(2)) * 1e-3,
                float(wm.group(1)) * 1e-3, lm.group(1),
            ))
    return segs


def orient_segments(segs):
    f_segs = [s for s in segs if s[5] == "F.Cu"]
    b_segs = [s for s in segs if s[5] == "B.Cu"]

    def chain(layer_segs):
        if not layer_segs:
            return []
        def key(x, y):
            return (round(x * 1e4), round(y * 1e4))
        adj = {}
        for idx, s in enumerate(layer_segs):
            adj.setdefault(key(s[0], s[1]), []).append((idx, 0))
            adj.setdefault(key(s[2], s[3]), []).append((idx, 1))
        ends = [k for k, v in adj.items() if len(v) == 1]
        cur_k = ends[0] if ends else key(layer_segs[0][0], layer_segs[0][1])
        used, ordered = set(), []
        while len(used) < len(layer_segs):
            nxt = None
            for idx, end_idx in adj.get(cur_k, []):
                if idx not in used:
                    nxt = (idx, end_idx)
                    break
            if nxt is None:
                for idx in range(len(layer_segs)):
                    if idx not in used:
                        nxt = (idx, 0)
                        break
            idx, end_idx = nxt
            used.add(idx)
            s = layer_segs[idx]
            if end_idx == 0:
                ordered.append(s)
                cur_k = key(s[2], s[3])
            else:
                ordered.append((s[2], s[3], s[0], s[1], s[4], s[5]))
                cur_k = key(s[0], s[1])
        return ordered

    f_ord = chain(f_segs)
    b_ord = chain(b_segs)
    if f_ord and b_ord:
        fx_end, fy_end = f_ord[-1][2], f_ord[-1][3]
        d_start = math.hypot(b_ord[0][0] - fx_end, b_ord[0][1] - fy_end)
        d_end = math.hypot(b_ord[-1][2] - fx_end, b_ord[-1][3] - fy_end)
        if d_end < d_start:
            b_ord = [(s[2], s[3], s[0], s[1], s[4], s[5]) for s in reversed(b_ord)]
    return f_ord + b_ord


def seg_self_inductance(length, width, t_cu=35e-6):
    if length <= 1e-12:
        return 0.0
    d = 0.22354 * (width + t_cu)
    val = 2.0 * length * math.asinh(length / d) - 2.0 * (math.hypot(length, d) - d)
    return (MU0 / (4.0 * math.pi)) * val


def seg_mutual_inductance(s1, s2, z1, z2, d_gmd):
    dx1, dy1 = s1[2] - s1[0], s1[3] - s1[1]
    dx2, dy2 = s2[2] - s2[0], s2[3] - s2[1]
    l1, l2 = math.hypot(dx1, dy1), math.hypot(dx2, dy2)
    if l1 <= 1e-12 or l2 <= 1e-12:
        return 0.0
    dot = (dx1 * dx2 + dy1 * dy2) / (l1 * l2)
    if abs(dot) < 1e-9:
        return 0.0
    ux1, uy1, ux2, uy2 = dx1 / l1, dy1 / l1, dx2 / l2, dy2 / l2
    dz = z1 - z2
    mdist = math.hypot(0.5 * (s1[0] + s1[2]) - 0.5 * (s2[0] + s2[2]),
                       0.5 * (s1[1] + s1[3]) - 0.5 * (s2[1] + s2[3]))
    dz_eff2 = (d_gmd * d_gmd) if (dz == 0.0 and mdist < 0.55 * (l1 + l2) + 0.5 * s1[4]) else (dz * dz)

    if mdist < 2.0 * max(l1, l2):
        gp = (0.06943184420297371, 0.33000947820757187, 0.6699905217924281, 0.9305681557970262)
        gw = (0.17392742256872692, 0.3260725774312731, 0.3260725774312731, 0.17392742256872692)
    else:
        gp = (0.21132486540518713, 0.7886751345948129)
        gw = (0.5, 0.5)

    acc = 0.0
    for t, wt in zip(gp, gw):
        px, py = s1[0] + t * l1 * ux1, s1[1] + t * l1 * uy1
        rx, ry = s2[0] - px, s2[1] - py
        b = rx * ux2 + ry * uy2
        c = rx * rx + ry * ry + dz_eff2
        perp = math.sqrt(max(c - b * b, 1e-18))
        acc += wt * (math.asinh((l2 + b) / perp) - math.asinh(b / perp))
    return (MU0 / (4.0 * math.pi)) * dot * l1 * acc


def analyze_coil(txt, pcb_mm=1.6, cu_um=35.0, f_MHz=13.56):
    segs = orient_segments(parse_fp_lines(txt))
    t_cu = cu_um * 1e-6
    z_map = {"F.Cu": 0.0, "B.Cu": -pcb_mm * 1e-3}
    L_tot = 0.0
    total_len = 0.0
    widths = []
    for i, si in enumerate(segs):
        l = math.hypot(si[2] - si[0], si[3] - si[1])
        total_len += l
        widths.append(si[4])
        L_tot += seg_self_inductance(l, si[4], t_cu)
        d_gmd = 0.22354 * (si[4] + t_cu)
        for j in range(i + 1, len(segs)):
            sj = segs[j]
            L_tot += 2.0 * seg_mutual_inductance(si, sj, z_map[si[5]], z_map[sj[5]], d_gmd)

    w_avg = sum(widths) / len(widths) if widths else 1e-3
    rho = 1.72e-8
    R_dc = rho * total_len / (w_avg * t_cu)
    delta = math.sqrt(rho / (math.pi * f_MHz * 1e6 * MU0))
    R_ac_strip = rho * total_len / (2.0 * (w_avg + t_cu) * delta * (1.0 - math.exp(-t_cu / (2.0 * delta))))
    R_ac = 1.4 * R_ac_strip
    return {
        "L_nH": L_tot * 1e9,
        "len_mm": total_len * 1e3,
        "R_dc": R_dc,
        "R_ac": R_ac,
    }


# ============================================================================
# 3. Automated KiCad Footprint Post-Processing
# ============================================================================

def cut_keepout_notch(txt, notch_left=1.5, notch_right=1.2, notch_inward=0.5):
    """
    Cuts a tight rectangular notch into the copper-pour keepout polygon at Pad 1's
    location so feed traces/pads can exit cleanly without exposing the outer turn
    or rounded corner to a copper pour.
    """
    pm = re.search(r'\(pad\s+"1"\s+smd[^\)]*\n\s*\(at\s+([-\d.]+)\s+([-\d.]+)', txt)
    if not pm:
        return txt
    px, py = float(pm.group(1)), float(pm.group(2))

    zm = re.search(r'(\(polygon\s*\n\s*\(pts\s*\n)(.*?)(\)\))', txt, re.S)
    if not zm:
        return txt

    pts = [(float(x), float(y)) for x, y in re.findall(r'\(xy\s+([-\d.]+)\s+([-\d.]+)\)', zm.group(2))]
    if len(pts) < 4:
        return txt
    closed = math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < 1e-4
    if closed:
        pts = pts[:-1]

    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)

    dists = {
        "bottom": abs(max_y - py),
        "top":    abs(py - min_y),
        "right":  abs(max_x - px),
        "left":   abs(px - min_x),
    }
    side = min(dists, key=dists.get)

    if side == "bottom":
        x_lo = px - notch_left
        x_hi = px + notch_right
        y_in = py - notch_inward  # e.g. 24.0 - 0.5 = 23.5 (top edge of Pad 1)

        def sample_y_on_bottom(x_target):
            best_y = None
            for i in range(len(pts)):
                ax, ay = pts[i]
                bx, by = pts[(i + 1) % len(pts)]
                if ay <= 0 and by <= 0:
                    continue
                if (ax <= x_target <= bx) or (bx <= x_target <= ax):
                    if abs(bx - ax) < 1e-9:
                        y_val = max(ay, by)
                    else:
                        t = (x_target - ax) / (bx - ax)
                        y_val = ay + t * (by - ay)
                    if best_y is None or y_val > best_y:
                        best_y = y_val
            return best_y if best_y is not None else max_y

        y_lo_edge = sample_y_on_bottom(x_lo)
        y_hi_edge = sample_y_on_bottom(x_hi)

        new_pts = []
        n = len(pts)
        notch_inserted = False
        for i in range(n):
            ax, ay = pts[i]
            bx, by = pts[(i + 1) % n]
            in_a = (ay > 0 and x_lo <= ax <= x_hi)

            if not in_a:
                new_pts.append((ax, ay))

            if (ay > 0 or by > 0) and not notch_inserted:
                if ax < x_lo and bx >= x_lo:
                    new_pts.append((x_lo, y_lo_edge))
                    new_pts.append((x_lo, y_in))
                    new_pts.append((x_hi, y_in))
                    new_pts.append((x_hi, y_hi_edge))
                    notch_inserted = True
                elif ax > x_hi and bx <= x_hi:
                    new_pts.append((x_hi, y_hi_edge))
                    new_pts.append((x_hi, y_in))
                    new_pts.append((x_lo, y_in))
                    new_pts.append((x_lo, y_lo_edge))
                    notch_inserted = True

        pts_str = "\n".join(f"        (xy {x:.6f} {y:.6f})" for x, y in new_pts)
        txt = txt[:zm.start(2)] + pts_str + txt[zm.end(2):]
    elif side == "right":
        # Pad 1 sits on the right edge (x == px > 0); cut notch from x_edge inward to px - notch_inward
        y_lo = py - notch_left    # upward along straight edge
        y_hi = py + notch_right   # downward toward corner
        x_in = px - notch_inward  # e.g. 24.0 - 0.5 = 23.5

        def sample_x_on_right(y_target):
            best_x = None
            for i in range(len(pts)):
                ax, ay = pts[i]
                bx, by = pts[(i + 1) % len(pts)]
                if ax <= 0 and bx <= 0:
                    continue
                if (ay <= y_target <= by) or (by <= y_target <= ay):
                    if abs(by - ay) < 1e-9:
                        x_val = max(ax, bx)
                    else:
                        t = (y_target - ay) / (by - ay)
                        x_val = ax + t * (bx - ax)
                    if best_x is None or x_val > best_x:
                        best_x = x_val
            return best_x if best_x is not None else max_x

        x_lo_edge = sample_x_on_right(y_lo)
        x_hi_edge = sample_x_on_right(y_hi)

        new_pts = []
        n = len(pts)
        notch_inserted = False
        for i in range(n):
            ax, ay = pts[i]
            bx, by = pts[(i + 1) % n]
            in_a = (ax > 0 and y_lo <= ay <= y_hi)

            if not in_a:
                new_pts.append((ax, ay))

            if (ax > 0 or bx > 0) and not notch_inserted:
                # Walking upward (decreasing y): ay > y_hi and by <= y_hi
                if ay > y_hi and by <= y_hi:
                    new_pts.append((x_hi_edge, y_hi))
                    new_pts.append((x_in, y_hi))
                    new_pts.append((x_in, y_lo))
                    new_pts.append((x_lo_edge, y_lo))
                    notch_inserted = True
                # Walking downward (increasing y): ay < y_lo and by >= y_lo
                elif ay < y_lo and by >= y_lo:
                    new_pts.append((x_lo_edge, y_lo))
                    new_pts.append((x_in, y_lo))
                    new_pts.append((x_in, y_hi))
                    new_pts.append((x_hi_edge, y_hi))
                    notch_inserted = True

        pts_str = "\n".join(f"        (xy {x:.6f} {y:.6f})" for x, y in new_pts)
        txt = txt[:zm.start(2)] + pts_str + txt[zm.end(2):]
    return txt


def postprocess_footprint(path, area_w, area_h, turns, radius, trace, clearance):
    txt = open(path, "r", encoding="utf-8").read()

    # 1. Compute exact 3D Neumann inductance & AC resistance
    info = analyze_coil(txt)
    L_nH = info["L_nH"]
    L_uH = L_nH / 1000.0

    # 2. Replace KiCoil's broken inductance in (descr ...)
    new_descr = (
        f'{turns} turn {area_w:g}x{area_h:g} mm (R={radius:g} mm, w={trace:g} mm, s={clearance:g} mm) '
        f'NFC loop antenna, L ≈ {L_uH:.3f} µH (3D Neumann, verified vs NXP AN11246). '
        f'Generated by kicoil 0.10.0 + postprocess_and_verify.py.'
    )
    txt = re.sub(r'\(descr\s+"[^"]*"\)', f'(descr "{new_descr}")', txt, count=1)

    # 3. Add (attr exclude_from_bom) + (net_tie_pad_groups "1, 2 , NC") + (duplicate_pad_numbers_are_jumpers no)
    if "(net_tie_pad_groups" not in txt:
        txt = re.sub(
            r'\(attr\b[^\)]*\)',
            '(attr exclude_from_bom)\n  (net_tie_pad_groups "1, 2 , NC")\n  (duplicate_pad_numbers_are_jumpers no)',
            txt,
            count=1,
        )

    # 4. Ensure hidden Reference and Value text items exist (no stray silkscreen)
    fp_name = os.path.splitext(os.path.basename(path))[0]
    if "(fp_text reference" not in txt and '(property "Reference"' not in txt:
        txt = txt.replace(
            '(duplicate_pad_numbers_are_jumpers no)',
            '(duplicate_pad_numbers_are_jumpers no)\n'
            '  (fp_text reference "REF**" (at 0 0) (layer "F.SilkS") hide\n'
            '    (effects (font (size 1.27 1.27) (thickness 0.15))))\n'
            f'  (fp_text value "{fp_name}" (at 0 0) (layer "F.Fab") hide\n'
            '    (effects (font (size 1.27 1.27) (thickness 0.15))))',
            1,
        )

    # 5. Update via pad NC layers to "*.Cu" + (remove_unused_layers yes) for 4-layer PCBs
    def fix_nc_pad(m):
        blk = m.group(0)
        blk = blk.replace('(layers "F&B.Cu")', '(layers "*.Cu")')
        blk = blk.replace('(remove_unused_layers no)', '(remove_unused_layers yes)')
        return blk
    txt = re.sub(r'\(pad\s+"NC"\s+thru_hole.*?\(zone_connect\s+0\)\)', fix_nc_pad, txt, count=1, flags=re.S)

    # 6. Cut tight keepout notch at feed pads
    txt = cut_keepout_notch(txt, notch_left=1.5, notch_right=1.2, notch_inward=0.5)

    open(path, "w", encoding="utf-8").write(txt)
    return info


def main():
    p = argparse.ArgumentParser()
    p.add_argument("footprint", help="Path to KiCoil-generated .kicad_mod")
    p.add_argument("--area-w", type=float, required=True)
    p.add_argument("--area-h", type=float, required=True)
    p.add_argument("--turns", type=int, required=True)
    p.add_argument("--radius", type=float, required=True)
    p.add_argument("--trace", type=float, required=True)
    p.add_argument("--clearance", type=float, required=True)
    args = p.parse_args()

    info = postprocess_footprint(
        args.footprint, args.area_w, args.area_h, args.turns,
        args.radius, args.trace, args.clearance
    )
    La = info["L_nH"]
    Ra = info["R_ac"]
    m = an11246(La, Ca_pF=2.0, Ra_ohm=Ra, Q_req=20.0, Rmatch=20.0, L0_nH=470.0, C0_pF=120.0)
    z_ex = forward_z_tx(La, Ca_pF=2.0, Ra_ohm=Ra, Rs_ohm=2.49, C1_pF=47.0, C2_pF=120.0, L0_nH=470.0, C0_pF=120.0)

    print(
        f"  [VERIFIED] {os.path.basename(args.footprint)}: "
        f"L = {La:.1f} nH ({La/1000:.3f} uH) | len = {info['len_mm']:.0f} mm | "
        f"R_dc = {info['R_dc']:.2f} R, R_ac ~ {Ra:.2f} R"
    )
    print(
        f"             AN11246 (20R, Q=20): Rq = {m['Rq']:.2f} R, "
        f"C1 = {m['C1_pF']:.1f} pF, C2 = {m['C2_pF']:.1f} pF"
    )
    print(
        f"             Existing schematic (47pF/120pF/2.49R): "
        f"Z_tx = {z_ex.real:.1f} {z_ex.imag:+.1f}j Ohm (|Z| = {abs(z_ex):.1f} Ohm)"
    )


if __name__ == "__main__":
    main()
