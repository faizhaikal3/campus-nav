"""Make the QR codes and printable posters for every start point.

    python make_qr.py --base https://your-real-domain.com
    python make_qr.py --base http://192.168.1.23:5173 --out qr_test      (test with your phone)

Creates, inside the output folder:
    posters.pdf      one A4 page per QR point: "YOU ARE HERE", the QR, and a mini floor plan
    <code>.svg       the QR code alone (vector, for stickers or your own layout)
    qr_list.csv      what to print where; fill in the last column when you install them
"""
import argparse
import csv
import os
import sys

import qrcode
from qrcode.constants import ERROR_CORRECT_Q
from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas

import build_data

HERE = os.path.dirname(os.path.abspath(__file__))
NAVY, SIGNAL, MUTED, BLACK = HexColor('#10263F'), HexColor('#FFC20E'), HexColor('#4A5D72'), HexColor('#000000')
QUIET = 4  # blank border around a QR code, in modules (the standard minimum)


def qr_matrix(url):
    """Grid of True/False modules, without the blank border. Level Q survives scratches and dirt."""
    qr = qrcode.QRCode(error_correction=ERROR_CORRECT_Q, box_size=1, border=0)
    qr.add_data(url)
    qr.make(fit=True)
    return qr.get_matrix()


def runs(row):
    """(start, length) of each run of dark modules in a row."""
    out, x, n = [], 0, len(row)
    while x < n:
        if row[x]:
            x0 = x
            while x < n and row[x]:
                x += 1
            out.append((x0, x - x0))
        else:
            x += 1
    return out


def qr_svg(matrix):
    n = len(matrix)
    size = n + 2 * QUIET
    d = ''.join(f'M{x0 + QUIET} {y + QUIET}h{w}v1h-{w}z'
                for y, row in enumerate(matrix) for x0, w in runs(row))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" '
            f'shape-rendering="crispEdges"><rect width="{size}" height="{size}" fill="#fff"/>'
            f'<path d="{d}" fill="#000"/></svg>')


def draw_qr(c, matrix, x, y, size):
    """Draw the QR (with its blank border) in a square whose bottom-left corner is (x, y)."""
    n = len(matrix)
    mod = size / (n + 2 * QUIET)
    c.setFillColor(white)
    c.rect(x, y, size, size, stroke=0, fill=1)
    c.setFillColor(BLACK)
    for r, row in enumerate(matrix):
        for x0, w in runs(row):
            # tiny overlap so no hairline gaps show between modules in some PDF viewers
            c.rect(x + (x0 + QUIET) * mod, y + size - (r + 1 + QUIET) * mod - 0.2,
                   w * mod + 0.2, mod + 0.4, stroke=0, fill=1)


def wrap(text, font, size, max_w):
    lines, cur = [], ''
    for word in text.split():
        trial = (cur + ' ' + word).strip()
        if stringWidth(trial, font, size) <= max_w:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    return lines + [cur]


def centred(c, text, y, font, size, color):
    c.setFont(font, size)
    c.setFillColor(color)
    c.drawCentredString(A4[0] / 2, y, text)


def poster(c, building, label, url, node_xy, matrix, footer, floor):
    W, H = A4
    # header band
    c.setFillColor(NAVY)
    c.rect(0, H - 130, W, 130, stroke=0, fill=1)
    c.setFillColor(SIGNAL)
    c.rect(0, H - 138, W, 8, stroke=0, fill=1)
    centred(c, 'YOU ARE HERE', H - 85, 'Helvetica-Bold', 46, white)
    # where
    centred(c, building.upper(), H - 178, 'Helvetica-Bold', 17, MUTED)
    y = H - 212
    for line in wrap(label, 'Helvetica-Bold', 30, W - 100):
        centred(c, line, y, 'Helvetica-Bold', 30, NAVY)
        y -= 36
    # QR
    qr_size = 235
    qy = y - 12 - qr_size
    draw_qr(c, matrix, (W - qr_size) / 2, qy, qr_size)
    # call to action
    centred(c, 'Scan to find your lab or room', qy - 28, 'Helvetica-Bold', 22, NAVY)
    centred(c, 'Open your phone camera and point it at the code. No app needed.', qy - 48, 'Helvetica', 12.5, MUTED)
    centred(c, url, qy - 66, 'Helvetica', 9.5, MUTED)
    # mini floor plan with a dot
    img = os.path.join(HERE, floor['image'].replace('.svg', '_print.png'))
    if os.path.exists(img):
        mw = 440
        mh = mw * floor['height'] / floor['width']
        mx, my = (W - mw) / 2, 62
        c.drawImage(img, mx, my, mw, mh)
        c.setStrokeColor(NAVY)
        c.setLineWidth(1)
        c.rect(mx, my, mw, mh, stroke=1, fill=0)
        dx = mx + node_xy[0] / floor['width'] * mw
        dy = my + (1 - node_xy[1] / floor['height']) * mh
        c.setFillColor(SIGNAL)
        c.setStrokeColor(NAVY)
        c.setLineWidth(3)
        c.circle(dx, dy, 8, stroke=1, fill=1)
        tag_w = stringWidth('You are here', 'Helvetica-Bold', 9) + 12
        ty = dy + 14 if dy + 14 + 16 < my + mh else dy - 30
        tx = min(max(dx - tag_w / 2, mx + 2), mx + mw - tag_w - 2)
        c.setFillColor(NAVY)
        c.roundRect(tx, ty, tag_w, 16, 3, stroke=0, fill=1)
        c.setFillColor(white)
        c.setFont('Helvetica-Bold', 9)
        c.drawString(tx + 6, ty + 4.5, 'You are here')
    # footer
    centred(c, footer, 36, 'Helvetica', 10, MUTED)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', default='https://yoursite.com', help='your website address, no trailing slash')
    ap.add_argument('--out', default='qr_codes', help='folder for the results')
    ap.add_argument('--footer', default='Free campus room finder', help='small line at the bottom of each poster')
    a = ap.parse_args()
    base = a.base.rstrip('/')

    if 'localhost' in base or '127.0.0.1' in base:
        sys.exit('STOP: "localhost" only works on your own computer, a phone cannot open it.\n'
                 'Use your computer\'s Wi-Fi address instead, for example --base http://192.168.1.23:5173')
    if 'yoursite.com' in base:
        print('NOTE: yoursite.com is a placeholder. These are SAMPLES: do not print them for real.\n')

    floors, nodes, _, _, qr_points, _ = build_data.build_all()
    floor_of = {f['id']: f for f in floors}
    os.makedirs(a.out, exist_ok=True)
    pdf = canvas.Canvas(os.path.join(a.out, 'posters.pdf'), pagesize=A4)
    pdf.setTitle('QR posters')
    rows = []
    for q in qr_points:
        code, label, floor = q['code'], q['label'], floor_of[q['floor']]
        url = f'{base}/?from={code}'
        matrix = qr_matrix(url)
        with open(os.path.join(a.out, f'{code}.svg'), 'w', encoding='utf-8') as f:
            f.write(qr_svg(matrix))
        n = nodes[q['node_id']]
        poster(pdf, floor['name'], label, url, (n['x'], n['y']), matrix, a.footer, floor)
        pdf.showPage()
        rows.append([floor['name'], code, label, url, n['x'], n['y'], ''])
        print(f"  {floor['name']:10s} {code:20s} {len(matrix)}x{len(matrix)} modules   {url}")
    pdf.save()
    with open(os.path.join(a.out, 'qr_list.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['building', 'code', 'label', 'url', 'plan_x', 'plan_y', 'where I put it'])
        w.writerows(rows)
    print(f'\nDone: {len(rows)} posters in {os.path.join(a.out, "posters.pdf")}')


if __name__ == '__main__':
    main()
