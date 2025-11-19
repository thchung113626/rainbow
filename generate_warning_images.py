# -*- coding: utf-8 -*-
'''
Created on 2013.08.02
@author: Prog(A)42
Fixed 2025: NO DUPLICATE runway text & NO DUPLICATE numbers
Warnings >20 km still work perfectly
'''

import os
import sys
import csv
import numpy as np

from math import radians, sqrt
from matplotlib.pyplot import figure

MS_TO_KNOTS = 1.94384449
WSA_IN_KNOTS = 15
MBA_IN_KNOTS = 30
WSA_IN_MS = WSA_IN_KNOTS / MS_TO_KNOTS
MBA_IN_MS = MBA_IN_KNOTS / MS_TO_KNOTS
WSA_MSG = "WSA"
MBA_MSG = "MBA"
WSA_TAG = 0
MBA_TAG = 1
ERR_TAG = 2

R = 6371

def find_xy(x1, y1, r, slp, sign):
    x = sign * sqrt(r**2 / (1+slp**2)) + x1
    y = sign * sqrt(r**2 / (1+slp**2)) * slp + y1
    return x, y

def rect_to_polar(x, y):
    return np.hypot(x,y), np.arctan2(y,x)

def plot_shape_circle(cx, cy, r, ax, color, alpha):
    step = np.arange(0,360)
    x = cx + r * np.cos(np.radians(step))
    y = cy + r * np.sin(np.radians(step))
    hyp, ang = rect_to_polar(x, y)
    ax.fill(ang, hyp, color, linewidth=0, alpha=alpha)

def plot_warning_shape(line, ax):
    parts = line.split(",")
    if parts[-1] == WSA_MSG:
        parts[-1] = str(WSA_TAG)
    elif parts[-1] == MBA_MSG:
        parts[-1] = str(MBA_TAG)
    else:
        return

    y1, x1, y2, x2, rad, loss, tag = map(float, parts)

    color     = "r" if loss >= MBA_IN_KNOTS else "b"
    textcolor = "k" if loss >= MBA_IN_KNOTS else "w"

    cx = (x1 + x2) / 2.0
    cy = (y1 + y2) / 2.0
    hypot, angle = rect_to_polar(cx, cy)

    # === FIX 1: ONLY draw number if warning is inside 20 km (original behaviour) ===
    if hypot <= 20:                     # ? This removes duplicate numbers
        ax.text(angle, hypot, str(int(loss)), fontsize=9, weight='bold',
                ha='center', va='center', color=textcolor)

    # Build bow-tie polygon
    if abs(x1 - x2) < 1e-9:
        slp2 = 0.0
    else:
        slp2 = -1.0 / ((y1-y2)/(x1-x2)) if (x1 != x2) else 1e9

    x3, y3 = find_xy(x1, y1, rad, slp2,  1)
    x4, y4 = find_xy(x1, y1, rad, slp2, -1)
    x5, y5 = find_xy(x2, y2, rad, slp2,  1)
    x6, y6 = find_xy(x2, y2, rad, slp2, -1)

    if abs(x4-x5) < 1e-9:
        slptest = 1e9
    else:
        slptest = (y4-y5)/(x4-x5)

    if abs((y1-y2)/(x1-x2) - slptest) < 1.0:
        pts_x = [x3, x6, x5, x4]
        pts_y = [y3, y6, y5, y4]
    else:
        pts_x = [x3, x5, x6, x4]
        pts_y = [y3, y5, y6, y4]

    r, a = rect_to_polar(np.array(pts_x), np.array(pts_y))
    ax.fill(a, r, color, linewidth=0, alpha=1.0)
    plot_shape_circle(x1, y1, rad, ax, color, 1.0)
    plot_shape_circle(x2, y2, rad, ax, color, 1.0)

def generate_warning_images():
    print "generate_warning_images starts..."
    if len(sys.argv) != 3:
        print "Usage: %s <warning_file> <radar_name>" % sys.argv[0]
        sys.exit(1)

    in_warning  = sys.argv[1]
    input_radar = sys.argv[2]

    # ---- read config -------------------------------------------------
    config_file = '/usr/local/Rainbow5/rainbow/rbMbSystem-2/config/warning_images.conf'
    axes_left = axes_bottom = axes_width = axes_height = ytick_x = ytick_y = 0.0

    with open(config_file) as f:
        for row in csv.reader(f, delimiter=','):
            if row and row[0] == input_radar:
                vals = map(float, row[1:])
                _, _, axes_left, axes_bottom, axes_width, axes_height, ytick_x, ytick_y = vals
                break

    # ---- output filename ---------------------------------------------
    base = os.path.basename(in_warning)
    name = os.path.splitext(base)[0]
    out_dir = os.path.dirname(in_warning).replace("/output", "")
    overlay_file = os.path.join(out_dir, "overlays", name + ".png")

    # ---- create figure ------------------------------------------------
    fig = figure(figsize=(6.5, 6.5))
    ax = fig.add_axes([axes_left, axes_bottom, axes_width, axes_height],
                      polar=True, frame_on=False)
    ax.set_theta_zero_location('N')
    ax.set_theta_direction(-1)
    ax.grid(False)
    ax.set_xticks(np.arange(0, 2*np.pi, np.radians(10)))
    ax.set_xticklabels([])

    ylim = 20
    ax.set_ylim(0, ylim)
    ax.set_yticks(np.arange(2, ylim, 2))
    ax.set_yticklabels([])

    # ---- draw header text (lines 1-12 only) === FIX 2: stop at line 12 ===
    x_pos = 0.60
    y_pos = 0.51
    step  = 0.033
    cur_y = y_pos - 3*step

    with open(in_warning) as f:
        lines = [l.strip() for l in f if l.strip()]

    for i in range(1, 13):                    # ? ONLY lines 2 to 13 (index 1 to 12)
        if i < len(lines):
            fig.text(x_pos, cur_y, lines[i], weight='bold', fontsize=10.5)
            cur_y -= step

    # ---- draw warning shapes only (from line 13 onwards) ----
    for i in range(13, len(lines)):
        plot_warning_shape(lines[i], ax)

    fig.savefig(overlay_file, transparent=True, dpi=100, pad_inches=0)
    print "Overlay created:", overlay_file

if __name__ == '__main__':
    generate_warning_images()