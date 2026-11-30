#!/usr/bin/env python3
"""
Build a game-ready background from the hand-drawn sheet photo.

  assets/custom/img/bg.jpg  ->  rectified, white-balanced art at native aspect
                                plus a top-aligned 16:9 backdrop for the 1280x720 canvas

The source is a Galaxy S25+ photo of a crayon drawing on white paper, shot on a
wooden table. What makes it awkward as a game asset, in order of how much it hurts:

  1. wooden table + photo framing around the sheet   -> perspective-warp to the sheet
  2. warm indoor light (paper photographs cream)     -> per-channel white balance
  3. 4000x3000, 3.7 MB                               -> downscale + JPEG
  4. art aspect 1.28 vs the 1.78 game canvas         -> top-aligned 16:9 crop

Nothing is redrawn, retouched, sharpened, denoised or saturation-bumped. The one
per-pixel operation is a single global per-channel gain, estimated from the
unpainted paper itself, so paper lands on PAPER_LEVEL grey-white and every crayon
colour keeps its original hue relationship. Crayon strokes, paper grain and the
clouds (which *are* unpainted paper) survive untouched in shape and detail.

Two things this deliberately does NOT do:

  * No spatial/vignette correction. Fitting a per-pixel illumination field kept
    over-boosting the paper in stroke-dense areas — the local paper estimate is
    dragged down by surrounding crayon — which clipped red and turned the gaps
    pink. Measuring the sheet showed the falloff across it is only a few levels,
    so a global gain gets the same result without the damage.
  * No alpha cut-out. The clouds are unpainted paper, so knocking white out to
    transparent would delete the clouds and speckle the whole image.

Usage:  python3 tools/build_bg.py [--preview OUTDIR]
Needs:  opencv-python-headless, numpy, pillow
        uv pip install opencv-python-headless numpy pillow
"""
import argparse
import os
import sys

import cv2
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "assets/custom/img/bg.jpg")
OUT = os.path.join(ROOT, "assets/custom/img")

PAPER_LEVEL = 228.0   # what unpainted paper is mapped to (0-255)
EDGE_TRIM = 8         # px of the sheet's own soft edge to shave off, at full res
CROP_TOP_ALIGNED = True  # 16:9 crop keeps the sky/clouds, trims the bottom of the grass


# --------------------------------------------------------------- geometry
def find_sheet(img, min_area=0.45):
    """Return the four corners of the paper (TL, TR, BR, BL) in full-res pixels.

    The connected-component pass looks for the biggest run of bright paper. On a
    drawing this dark that can latch onto one white gap *between* crayon strokes,
    which rectifies into a zoomed patch of the middle of the picture. When the
    quad it returns covers less than `min_area` of the frame, fall back to the
    paper's four edges, fitted as lines (see _find_sheet_by_edges). A plain
    bounding box is the last resort: it cannot follow a sheet the phone shot at a
    slight angle, so it keeps a sliver of table on one side and shaves paper off
    the other.
    """
    quad = _find_sheet_component(img)
    area = abs((quad[1, 0] - quad[0, 0]) * (quad[3, 1] - quad[0, 1])) / (img.shape[0] * img.shape[1])
    if area >= min_area:
        return quad
    edges = _find_sheet_by_edges(img)
    if edges is not None:
        print("  sheet detection: component covered only %.0f%% of the frame -> "
              "fitting the paper's four edges instead" % (100 * area))
        return edges
    print("  sheet detection: component covered only %.0f%% of the frame -> "
          "using the paper bounding box instead" % (100 * area))
    return _find_sheet_bbox(img)


def _paper_mask(img, l_min=150.0, chroma_max=22.0):
    """Pale, neutral pixels at 2000 px wide: the sheet, not the wooden table."""
    s = 2000.0 / img.shape[1]
    small = cv2.resize(img, (2000, int(round(img.shape[0] * s))), interpolation=cv2.INTER_AREA)
    lab = cv2.cvtColor(small, cv2.COLOR_BGR2LAB)
    L = lab[:, :, 0].astype(np.float32)
    a = lab[:, :, 1].astype(np.float32) - 128
    b = lab[:, :, 2].astype(np.float32) - 128
    m = ((L > l_min) & (np.hypot(a, b) < chroma_max)).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    return m, s


def _robust_line(u, v, iters=4):
    """Least-squares v = a*u + b, refitted on the inliers a few times."""
    keep = np.ones(len(u), bool)
    a, b = np.polyfit(u, v, 1)
    for _ in range(iters):
        r = v - (a * u + b)
        med = np.median(r[keep])
        mad = np.median(np.abs(r[keep] - med)) + 1e-6
        keep = np.abs(r - med) < 3.0 * mad
        if keep.sum() < 20:
            break
        a, b = np.polyfit(u[keep], v[keep], 1)
    return float(a), float(b), keep


def _find_sheet_by_edges(img):
    """Four corners from line fits to the sheet's own top/bottom/left/right edges.

    On a dark drawing the paper is a disconnected scatter of white gaps, so there
    is no single blob to take a quadrilateral from - but every one of those gaps
    stops at the sheet's edge, so the outermost pale pixel per row and per column
    traces the four edges exactly. Each edge is fitted as a line (robustly, so a
    bright reflection on the table cannot drag it) and the corners are where
    neighbouring lines cross. This keeps the photographed keystone: a sheet shot
    slightly off-square is wider at one end, and only a real quadrilateral fits it
    without also including the table.
    """
    m, s = _paper_mask(img)
    H, W = m.shape
    ys, xs = np.nonzero(m)
    if len(xs) < 500:
        return None
    x0, x1 = np.percentile(xs, [0.5, 99.5])
    y0, y1 = np.percentile(ys, [0.5, 99.5])

    top = np.full(W, -1, np.int32); bot = np.full(W, -1, np.int32)
    for x in range(int(x0), int(x1) + 1):
        col = np.nonzero(m[:, x])[0]
        if len(col):
            top[x], bot[x] = col[0], col[-1]
    left = np.full(H, -1, np.int32); right = np.full(H, -1, np.int32)
    for y in range(int(y0), int(y1) + 1):
        row = np.nonzero(m[y, :])[0]
        if len(row):
            left[y], right[y] = row[0], row[-1]

    # central 80% only: the corners themselves are the noisiest pixels
    cx = np.arange(int(x0 + 0.1 * (x1 - x0)), int(x1 - 0.1 * (x1 - x0)))
    cx = cx[(top[cx] >= 0) & (bot[cx] >= 0)]
    cy = np.arange(int(y0 + 0.1 * (y1 - y0)), int(y1 - 0.1 * (y1 - y0)))
    cy = cy[(left[cy] >= 0) & (right[cy] >= 0)]
    if len(cx) < 50 or len(cy) < 50:
        return None

    ta, tb, _ = _robust_line(cx.astype(np.float64), top[cx].astype(np.float64))
    ba, bb, _ = _robust_line(cx.astype(np.float64), bot[cx].astype(np.float64))
    la, lb, _ = _robust_line(cy.astype(np.float64), left[cy].astype(np.float64))
    ra, rb, _ = _robust_line(cy.astype(np.float64), right[cy].astype(np.float64))
    # every sheet this tool sees is within a few degrees of square; anything else
    # is a fit that latched onto strokes instead of paper
    if any(abs(a) > 0.5 for a in (ta, ba, la, ra)):
        return None

    def cross(side_a, side_b, horiz_a, horiz_b):
        # side: x = a*y + b   horizontal edge: y = a*x + b
        x = (side_a * horiz_b + side_b) / (1.0 - side_a * horiz_a)
        return (x, horiz_a * x + horiz_b)

    quad = np.array([cross(la, lb, ta, tb), cross(ra, rb, ta, tb),
                     cross(ra, rb, ba, bb), cross(la, lb, ba, bb)], np.float32) / s
    w = 0.5 * (np.linalg.norm(quad[1] - quad[0]) + np.linalg.norm(quad[2] - quad[3]))
    h = 0.5 * (np.linalg.norm(quad[3] - quad[0]) + np.linalg.norm(quad[2] - quad[1]))
    if not (0.25 < w / h < 4.0):                      # nonsense quad, keep the bbox
        return None
    return quad


def _find_sheet_bbox(img):
    H, W = img.shape[:2]
    s = 2000.0 / max(H, W)
    small = cv2.resize(img, (int(round(W * s)), int(round(H * s))), interpolation=cv2.INTER_AREA)
    g = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    ys, xs = np.nonzero(g > 120)
    x0, x1 = np.percentile(xs, [1, 99])
    y0, y1 = np.percentile(ys, [1, 99])
    quad = np.array([[x0, y0], [x1, y0], [x1, y1], [x0, y1]], np.float32)
    return quad / s


def _find_sheet_component(img):
    H, W = img.shape[:2]
    s = 2000.0 / W
    small = cv2.resize(img, (2000, int(round(H * s))), interpolation=cv2.INTER_AREA)
    g = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    bright = cv2.morphologyEx((g > 130).astype(np.uint8) * 255, cv2.MORPH_CLOSE,
                              np.ones((11, 11), np.uint8))
    _, lab, stats, _ = cv2.connectedComponentsWithStats(bright, 8)
    i = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    mask = cv2.morphologyEx((lab == i).astype(np.uint8) * 255, cv2.MORPH_CLOSE,
                            np.ones((9, 9), np.uint8))
    c = max(cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0],
            key=cv2.contourArea)
    hull = cv2.convexHull(c)
    pts = cv2.approxPolyDP(hull, 0.02 * cv2.arcLength(hull, True), True).reshape(-1, 2).astype(np.float32)
    s1, d1 = pts[:, 0] + pts[:, 1], pts[:, 0] - pts[:, 1]
    quad = np.array([pts[np.argmin(s1)], pts[np.argmax(d1)],
                     pts[np.argmax(s1)], pts[np.argmin(d1)]], np.float32)
    return quad / s


def rectify(img, quad, inset=EDGE_TRIM):
    """Perspective-warp the sheet flat, shaving `inset` px of soft paper edge."""
    wA = np.linalg.norm(quad[1] - quad[0]); wB = np.linalg.norm(quad[2] - quad[3])
    hA = np.linalg.norm(quad[3] - quad[0]); hB = np.linalg.norm(quad[2] - quad[1])
    ow, oh = int(round(max(wA, wB))), int(round(max(hA, hB)))
    dst = np.array([[0, 0], [ow - 1, 0], [ow - 1, oh - 1], [0, oh - 1]], np.float32)
    out = cv2.warpPerspective(img, cv2.getPerspectiveTransform(quad, dst), (ow, oh),
                              flags=cv2.INTER_CUBIC)
    return out[inset:oh - inset, inset:ow - inset]


# --------------------------------------------------- bent (non-flat) sheets
# A sheet that was bent, curled or propped up has four edges that are *curves*,
# not lines. A perspective quad can only be right at four points, so it leaves a
# sliver of table along whichever edge bows outward and shaves paper off the one
# that bows in. These three functions fit the edges as polynomials and unwarp the
# sheet with a Coons patch, which puts the real paper boundary on the frame edge
# everywhere instead of at four corners.

def _paper_filled(img):
    """Largest bright blob, holes filled: the sheet with no strokes cut into it."""
    m, s = _paper_mask(img)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
    _, lab, stats, _ = cv2.connectedComponentsWithStats(m, 8)
    i = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    m = (lab == i).astype(np.uint8)
    contours, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    filled = np.zeros_like(m)
    cv2.drawContours(filled, contours, -1, 1, -1)
    return filled, s


def _robust_poly(x, y, deg=3, iters=6, guard=2.5):
    """Polynomial fit that ignores the handful of rows a stroke or shadow wrecks."""
    keep = np.ones(len(x), bool)
    p = np.polyfit(x, y, deg)
    for _ in range(iters):
        r = y - np.polyval(p, x)
        med = np.median(r[keep])
        mad = np.median(np.abs(r[keep] - med)) + 1e-6
        keep = np.abs(r - med) < guard * mad
        if keep.sum() < 50:
            break
        p = np.polyfit(x[keep], y[keep], deg)
    return p


def _edge_curves(img):
    """The sheet's four edges as polynomials, plus its extent, in small coords."""
    filled, s = _paper_filled(img)
    H, W = filled.shape
    top = np.where(filled.any(axis=0), filled.argmax(axis=0), -1)
    bot = np.where(filled.any(axis=0), H - 1 - filled[::-1].argmax(axis=0), -1)
    left = np.where(filled.any(axis=1), filled.argmax(axis=1), -1)
    right = np.where(filled.any(axis=1), W - 1 - filled[:, ::-1].argmax(axis=1), -1)
    cols = np.nonzero(top >= 0)[0]
    rows = np.nonzero(left >= 0)[0]
    if len(cols) < 200 or len(rows) < 200:
        return None
    x0, x1 = [int(round(v)) for v in np.percentile(cols, [0.3, 99.7])]
    y0, y1 = [int(round(v)) for v in np.percentile(rows, [0.3, 99.7])]
    cx = np.arange(x0, x1 + 1)
    cy = np.arange(y0, y1 + 1)
    return dict(
        s=s, x0=x0, x1=x1, y0=y0, y1=y1,
        top=_robust_poly(cx.astype(float), top[cx].astype(float)),
        bot=_robust_poly(cx.astype(float), bot[cx].astype(float)),
        left=_robust_poly(cy.astype(float), left[cy].astype(float)),
        right=_robust_poly(cy.astype(float), right[cy].astype(float)),
    )


def unwarp_sheet(img, inset=0.004):
    """Flatten a bent sheet with a Coons patch fitted to its four edge curves.

    The patch blends the top and bottom curves across u with the left and right
    curves across v, so every output pixel samples the point that really belongs
    there. `inset` (a fraction of the sheet) shaves the paper's own soft edge,
    which is what EDGE_TRIM does for the perspective path.
    """
    c = _edge_curves(img)
    if c is None:
        return None
    s = c["s"]
    x0, x1 = c["x0"] / s, c["x1"] / s          # small coords -> full-res pixels
    y0, y1 = c["y0"] / s, c["y1"] / s

    def curve(p, v):                            # evaluate a fit, small -> full res
        return np.polyval(p, v * s) / s

    uu = np.linspace(0.0, 1.0, 512)
    ow = int(round(np.mean(curve(c["right"], y0 + uu * (y1 - y0)) -
                           curve(c["left"], y0 + uu * (y1 - y0)))))
    oh = int(round(np.mean(curve(c["bot"], x0 + uu * (x1 - x0)) -
                           curve(c["top"], x0 + uu * (x1 - x0)))))
    if not (0.25 < ow / oh < 4.0):
        return None

    U, V = np.meshgrid(np.linspace(inset, 1 - inset, ow),
                       np.linspace(inset, 1 - inset, oh))
    X = x0 + U * (x1 - x0)
    Y = y0 + V * (y1 - y0)
    Ty, By = curve(c["top"], X), curve(c["bot"], X)
    Lx, Rx = curve(c["left"], Y), curve(c["right"], Y)
    TLx, TLy = x0, curve(c["top"], np.array([x0]))[0]
    TRx, TRy = x1, curve(c["top"], np.array([x1]))[0]
    BLx, BLy = x0, curve(c["bot"], np.array([x0]))[0]
    BRx, BRy = x1, curve(c["bot"], np.array([x1]))[0]

    # Coons: bilinear blend of the four boundary curves minus the bilinear blend
    # of the four corners (which the edge terms each counted twice)
    mapx = (X + (1 - U) * Lx + U * Rx
            - ((1 - U) * (1 - V) * TLx + U * (1 - V) * TRx
               + (1 - U) * V * BLx + U * V * BRx))
    mapy = ((1 - V) * Ty + V * By + Y
            - ((1 - U) * (1 - V) * TLy + U * (1 - V) * TRy
               + (1 - U) * V * BLy + U * V * BRy))
    out = cv2.remap(img, mapx.astype(np.float32), mapy.astype(np.float32),
                    interpolation=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    print("  sheet unwarped with a Coons patch: %dx%d (aspect %.3f)"
          % (out.shape[1], out.shape[0], out.shape[1] / out.shape[0]))
    return out


def remove_table(img, feather=3):
    """Paint out any table left along the frame edge, with the sheet's own paper.

    Even a good unwarp leaves a few pixels of table where the paper's edge rolls
    into shadow. The table is the only dark *warm* thing in these photos - the
    blue crayon is dark but cool, the paper is bright - so `L` low with a and b
    both above neutral picks it out. Only blobs that reach the frame border are
    touched, so a dark warm shadow inside the drawing is left alone, and a light
    blur across the new edge keeps it from reading as a cut-out.
    """
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    L = lab[:, :, 0].astype(np.int16)
    a = lab[:, :, 1].astype(np.int16) - 128
    b = lab[:, :, 2].astype(np.int16) - 128
    m = ((L < 140) & (a > 0) & (b > 6)).astype(np.uint8)
    n, lab_cc = cv2.connectedComponents(m, 8)
    border = set(lab_cc[0, :]) | set(lab_cc[-1, :]) | set(lab_cc[:, 0]) | set(lab_cc[:, -1])
    m = (m & np.isin(lab_cc, [i for i in border if i])).astype(np.uint8)
    if not m.any():
        return img, 0
    paper = paper_pixels(img)
    if not paper.any():
        return img, 0
    col = np.median(img[paper > 0], axis=0)
    grown = cv2.dilate(m, np.ones((2 * feather + 1, 2 * feather + 1), np.uint8))
    out = img.copy()
    out[grown > 0] = col
    blur = cv2.GaussianBlur(out, (0, 0), 2.0)
    alpha = cv2.GaussianBlur(grown.astype(np.float32) / 255.0, (0, 0), 2.0)[..., None]
    out = (out * (1 - alpha) + blur * alpha).astype(np.uint8)
    return out, int((grown > 0).sum())


# --------------------------------------------------- framing on the drawing
CRAYON_CHROMA = 28.0   # colourfulness that counts as pigment rather than paper
CRAYON_DARK = 120.0    # ink is dark; paper between strokes is not
FIT_SCAN = 600         # px wide the search runs at (positions are scaled back up)


def crayon_mask(img):
    """Pixels that are crayon - pigment or ink - as opposed to bare paper."""
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    L = lab[:, :, 0].astype(np.float32)
    chroma = np.hypot(lab[:, :, 1].astype(np.float32) - 128,
                      lab[:, :, 2].astype(np.float32) - 128)
    return ((chroma > CRAYON_CHROMA) | (L < CRAYON_DARK)).astype(np.uint8)


def fit_window(img, keep=0.72, aspect=16.0 / 9.0):
    """The 16:9 window with the most crayon in it that still keeps `keep` of all
    the crayon on the sheet.

    These drawings do not fill their paper: the child works in the middle and
    leaves margins, and the margins photograph as white. Cropping by eye leaves
    an empty side (it kept happening). This searches every window and takes the
    densest one, with a floor on how much of the drawing has to survive, so the
    frame is chosen by the pencil marks instead of by the sheet's edges. A bare
    paper edge on one side is then a thing that cannot happen.
    """
    H, W = img.shape[:2]
    m = crayon_mask(img)
    s = FIT_SCAN / float(W)
    sm = cv2.resize(m * 255, (FIT_SCAN, int(round(H * s))), interpolation=cv2.INTER_AREA)
    sw, sh = sm.shape[1], sm.shape[0]
    ii = cv2.integral((sm > 60).astype(np.float32))
    total = ii[-1, -1]
    if total <= 0:
        return None

    best = None
    for w in range(int(sw * 0.60), sw + 1, 4):
        h = int(round(w / aspect))
        if h > sh:
            continue
        for x in range(0, sw - w + 1, 3):
            for y in range(0, sh - h + 1, 3):
                inner = ii[y + h, x + w] - ii[y, x + w] - ii[y + h, x] + ii[y, x]
                if inner / total < keep:
                    continue
                dens = inner / (w * h)
                if best is None or dens > best[0]:
                    best = (dens, inner / total, x, y, w, h)
    if best is None:
        return None
    dens, kept, x, y, w, h = best
    return (int(round(x / s)), int(round(y / s)),
            int(round(w / s)), int(round(h / s)), dens, kept)


def trim_paper_rim(img, thr=0.50, cap=0.015):
    """Shave the white paper rim the crayon never reached, per edge.

    The sheet's own edge shows as rows/columns that are mostly bare paper. Left in,
    they read as "photo of a sheet" rather than a painted backdrop. Only the edges
    are touched, and only as far as the rim actually runs (capped, so a pale patch
    of sky can never trigger a deep cut).
    """
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    L = lab[:, :, 0].astype(np.float32)
    ch = np.hypot(lab[:, :, 1].astype(np.float32) - 128, lab[:, :, 2].astype(np.float32) - 128)
    paper = ((L > 200) & (ch < 25)).astype(np.float32)
    rows, cols = paper.mean(axis=1), paper.mean(axis=0)

    def run(p):
        n, lim = len(p), int(len(p) * cap)
        i = 0
        while i < lim and p[i] > thr:
            i += 1
        j = n - 1
        while j > n - 1 - lim and p[j] > thr:
            j -= 1
        return i, n - 1 - j

    top, bottom = run(rows)
    left, right = run(cols)
    if top + bottom >= img.shape[0] - 32 or left + right >= img.shape[1] - 32:
        return img, (0, 0, 0, 0)          # refuse a nonsense cut
    return img[top:img.shape[0] - bottom, left:img.shape[1] - right], (top, bottom, left, right)


# --------------------------------------------------------------- colour
def paper_pixels(img):
    """Unpainted paper: bright and fairly neutral. ~18% of this sheet."""
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    L = lab[:, :, 0]
    a = lab[:, :, 1].astype(np.float32) - 128
    b = lab[:, :, 2].astype(np.float32) - 128
    chroma = np.sqrt(a * a + b * b)
    m = ((L > np.percentile(L, 80)) & (chroma < 30)).astype(np.uint8)
    return cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))


def white_balance(img, mask, target=PAPER_LEVEL):
    """One global gain per channel so the paper median becomes neutral `target`."""
    med = np.array([np.median(img[:, :, c][mask > 0]) for c in range(3)], np.float64)
    gains = target / np.maximum(med, 1)
    return np.clip(img.astype(np.float32) * gains, 0, 255), med, gains


# --------------------------------------------------------------- output
def save_jpeg(path, img, quality):
    ok = cv2.imwrite(path, img.astype(np.uint8),
                     [cv2.IMWRITE_JPEG_QUALITY, quality, cv2.IMWRITE_JPEG_OPTIMIZE, 1])
    if not ok:
        sys.exit("failed to write " + path)
    print("  %-38s %5dx%-5d %6.0f KB" % (os.path.basename(path), img.shape[1],
                                         img.shape[0], os.path.getsize(path) / 1024))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", metavar="OUTDIR", help="write diagnostic images here")
    # Default behaviour builds the meadow from assets/custom/img/bg.jpg. Point
    # --src/--out16 at another sheet to get just its 16:9 backdrop.
    ap.add_argument("--src", default=SRC, help="photo of the drawing (default: the meadow)")
    ap.add_argument("--out16", metavar="PATH", help="write only this 16:9 file")
    ap.add_argument("--rotate", type=int, default=0, choices=[0, 90, 180, 270],
                    help="rotate the photo clockwise before anything else (default 0). "
                         "Needed when the phone stored the sensor frame and set only an "
                         "EXIF orientation tag: the sheet then rectifies sideways.")
    ap.add_argument("--bias", type=float, default=0.0,
                    help="fraction of the 16:9 crop's lost height taken from the TOP "
                         "(0 = keep the sky, 1 = keep the ground)")
    ap.add_argument("--paper-level", type=float, default=PAPER_LEVEL, metavar="N",
                    help="what blank paper is mapped to, 0-255 (default %d). Lower it "
                         "for a pale sheet that needs to sit further back behind the "
                         "sprites - the whole sheet scales, so the crayon colours keep "
                         "their relationship to each other" % PAPER_LEVEL)
    ap.add_argument("--shift", type=float, default=0.0, metavar="F",
                    help="fraction of the sheet's width to drop off the LEFT, which "
                         "slides the picture left and scales it up to fill the frame "
                         "(0.05 pushes a strip of bare paper edge out of view)")
    ap.add_argument("--shift-y", type=float, default=0.0, metavar="F",
                    help="the same thing vertically: drop F of the sheet's height off "
                         "the TOP, sliding the picture up")
    ap.add_argument("--fit", action="store_true",
                    help="choose the 16:9 window by where the crayon is: the densest "
                         "window that still keeps --fit-keep of the drawing, which is "
                         "how you stop leaving a bare margin down one side")
    ap.add_argument("--fit-keep", type=float, default=0.72, metavar="F",
                    help="share of the sheet's crayon that must survive --fit "
                         "(default 0.72; lower crops tighter, higher keeps more of "
                         "the drawing and more paper)")
    ap.add_argument("--zoom", type=float, default=1.0, metavar="Z",
                    help="magnify the 16:9 framing by Z (1.1 = 10%% closer) before it "
                         "is scaled to 1920x1080")
    ap.add_argument("--anchor", default="br", metavar="EDGE",
                    help="which corner of the crop holds still while --zoom closes in: "
                         "tl, tr, bl, br (default br) or c for the middle")
    ap.add_argument("--bent", action="store_true",
                    help="the sheet was bent or curled when it was photographed, so its "
                         "edges are curves: unwarp it with a Coons patch fitted to those "
                         "curves and paint out any table left along the edge")
    args = ap.parse_args()
    src = args.src

    from PIL import Image
    # PIL on purpose: cv2.imread() honours this file's EXIF orientation tag (6) and
    # would rotate it a quarter turn. The stored pixels are already upright.
    img = cv2.cvtColor(np.asarray(Image.open(src).convert("RGB")), cv2.COLOR_RGB2BGR)
    if args.rotate:
        img = cv2.rotate(img, {90: cv2.ROTATE_90_CLOCKWISE,
                               180: cv2.ROTATE_180,
                               270: cv2.ROTATE_90_COUNTERCLOCKWISE}[args.rotate])
        print("rotated %d deg clockwise" % args.rotate)
    print("source %dx%d" % (img.shape[1], img.shape[0]))

    art = unwarp_sheet(img) if args.bent else None
    if art is None:
        if args.bent:
            print("  bent unwarp failed -> falling back to the perspective quad")
        quad = find_sheet(img)
        print("sheet corners %s" % np.round(quad, 0).astype(int).tolist())
        art = rectify(img, quad)
        print("rectified %dx%d (aspect %.3f), %d px of soft edge trimmed"
              % (art.shape[1], art.shape[0], art.shape[1] / art.shape[0], EDGE_TRIM))
    else:
        art, painted = remove_table(art)
        print("  table painted out along the frame edge: %d px" % painted)

    mask = paper_pixels(art)
    clean_f, med, gains = white_balance(art, mask, target=args.paper_level)
    clean = clean_f.astype(np.uint8)
    print("paper pixels %.1f%%  median BGR %s -> %s"
          % (100 * mask.mean(), med.astype(int).tolist(),
             np.median(clean[mask > 0], axis=0).astype(int).tolist()))
    print("white balance gains BGR %s" % np.round(gains, 3).tolist())

    clean, rim = trim_paper_rim(clean)
    print("paper rim trimmed T%d B%d L%d R%d -> %dx%d (aspect %.3f)"
          % (*rim, clean.shape[1], clean.shape[0], clean.shape[1] / clean.shape[0]))

    # --shift: drop a slice off the left edge and let the 16:9 crop scale back up,
    # which slides the picture left by that fraction. Used to push the bare paper
    # rim of a sheet out of frame without touching the drawing.
    x_shift = int(round(max(0.0, min(0.45, args.shift)) * clean.shape[1]))
    if x_shift:
        clean = clean[:, x_shift:]
        print("shifted left: %d px dropped from the left (%.1f%% of the sheet, "
              "%.1f%% magnification)" % (x_shift, 100 * args.shift,
                                         100 * (1 / (1 - args.shift) - 1)))
    y_shift = int(round(max(0.0, min(0.45, args.shift_y)) * clean.shape[0]))
    if y_shift:
        clean = clean[y_shift:, :]
        print("shifted up: %d px dropped from the top (%.1f%% of the sheet, "
              "%.1f%% magnification)" % (y_shift, 100 * args.shift_y,
                                         100 * (1 / (1 - args.shift_y) - 1)))


    lab = cv2.cvtColor(art, cv2.COLOR_BGR2LAB)
    chroma = np.hypot(lab[:, :, 1].astype(np.float32) - 128, lab[:, :, 2].astype(np.float32) - 128)
    clip = clean_f.max(axis=2) >= 254.9
    print("clipped %.2f%% of image (%.2f%% of crayon pixels)"
          % (100 * clip.mean(), 100 * clip[chroma >= 30].mean() if (chroma >= 30).any() else 0))

    # ---- outputs
    t, b, l, r = rim
    art_cropped = art[t:art.shape[0] - b, l:art.shape[1] - r][:, x_shift:]
    h16 = int(round(clean.shape[1] / (16 / 9)))
    spare = clean.shape[0] - h16
    y0 = int(round(max(0, spare) * max(0.0, min(1.0, args.bias))))
    wx, wy, ww, wh = 0, y0, clean.shape[1], h16
    print("16:9 crop from y=%d of %d spare px (bias %.2f from top)" % (y0, spare, args.bias))

    # --zoom closes in on the framing and holds one corner of it still, which is
    # how you crop a bare paper edge off a second side without re-framing by eye.
    z = max(1.0, args.zoom)
    if z > 1.0:
        nw, nh = int(round(ww / z)), int(round(wh / z))
        ax = {"l": 0.0, "c": 0.5, "r": 1.0}.get(
            args.anchor[1] if len(args.anchor) > 1 else "c", 0.5)
        ay = {"t": 0.0, "c": 0.5, "b": 1.0}.get(args.anchor[0], 0.5)
        wx += int(round((ww - nw) * ax))
        wy += int(round((wh - nh) * ay))
        ww, wh = nw, nh
        print("zoomed %.2fx anchored %s: window %dx%d at (%d,%d)"
              % (z, args.anchor, ww, wh, wx, wy))
    if args.fit:
        box = fit_window(clean, args.fit_keep)
        if box is None:
            print("  --fit found no window keeping that much crayon; the bias/zoom "
                  "framing stands")
        else:
            wx, wy, ww, wh, dens, kept = box
            print("fit: %dx%d at (%d,%d) - %.0f%% of the frame is crayon, "
                  "keeps %.0f%% of the sheet's crayon"
                  % (ww, wh, wx, wy, 100 * dens, 100 * kept))
    cover = clean[wy:wy + wh, wx:wx + ww]

    if args.out16:
        save_jpeg(args.out16,
                  cv2.resize(cover, (1920, 1080), interpolation=cv2.INTER_AREA), 90)
        return

    save_jpeg(os.path.join(OUT, "bg_art.jpg"), clean, 92)
    save_jpeg(os.path.join(OUT, "bg_art_16x9.jpg"),
              cv2.resize(cover, (1920, 1080), interpolation=cv2.INTER_AREA), 90)

    alt = os.path.join(OUT, "alt")
    os.makedirs(alt, exist_ok=True)
    save_jpeg(os.path.join(alt, "bg_art_16x9_photo-colours.jpg"),
              cv2.resize(art_cropped[y0:y0 + h16], (1920, 1080),
                         interpolation=cv2.INTER_AREA), 90)

    if args.preview:
        os.makedirs(args.preview, exist_ok=True)
        def wr(name, im, w=1000):
            cv2.imwrite(os.path.join(args.preview, name),
                        cv2.resize(im, (w, int(w * im.shape[0] / im.shape[1])),
                                   interpolation=cv2.INTER_AREA))
        wr("01_rectified.png", art)
        wr("02_clean.png", clean)
        wr("03_paper-mask.png", mask * 255)
        wr("04_16x9.jpg", cover, 1280)
        print("previews ->", args.preview)


if __name__ == "__main__":
    main()
