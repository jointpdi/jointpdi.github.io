"""Parse the Level 1 workbook .docx into structured, cleaned blocks (JSON).

Usage: python3 -I parse.py <docx> <out.json> <imgdir>
"""
import html
import json
import os
import re
import sys
import zipfile

docx, out_json, imgdir = sys.argv[1:4]
z = zipfile.ZipFile(docx)
doc = z.read('word/document.xml').decode()
rels_xml = z.read('word/_rels/document.xml.rels').decode()
rels = {}
for m in re.finditer(r'<Relationship [^>]*>', rels_xml):
    r = m.group(0)
    rels[re.search(r'Id="([^"]+)"', r).group(1)] = html.unescape(re.search(r'Target="([^"]+)"', r).group(1))

# list formats: numId -> abstractNumId -> ilvl -> numFmt
numbering = z.read('word/numbering.xml').decode()
abs_fmt = {}
for m in re.finditer(r'<w:abstractNum [^>]*w:abstractNumId="(\d+)".*?</w:abstractNum>', numbering, re.S):
    lv = {}
    for l in re.finditer(r'<w:lvl [^>]*w:ilvl="(\d+)".*?<w:numFmt w:val="([^"]+)"', m.group(0), re.S):
        lv[int(l.group(1))] = l.group(2)
    abs_fmt[m.group(1)] = lv
num_abs = dict(re.findall(r'<w:num w:numId="(\d+)"[^>]*>\s*<w:abstractNumId w:val="(\d+)"', numbering))

INVISIBLE = re.compile('[​‎‏‪-‮⁦-⁩﻿]')
CANVAS = 'untprolearning.instructure.com'
INTERNAL = ('sharepoint.com', 'safelinks.protection.outlook.com')
WORKBOOK_WORDS = ['topic identification', 'search system', 'article evaluation', 'commit to a discipline',
                  'write your h and rq', 'population', 'continuums', 'triangulated', 'scope & aims',
                  'strategizing your submission', 'interview script', 'script']


def clean_text(t):
    t = INVISIBLE.sub('', html.unescape(t))
    t = t.replace('Links to an external site.', '')
    return t


def run_parts(xml):
    """Yield (text, bold, italic, href) for runs, including runs inside hyperlinks."""
    for m in re.finditer(r'<w:hyperlink ([^>]*)>(.*?)</w:hyperlink>|<w:r[ >].*?</w:r>', xml, re.S):
        if m.group(1) is not None:
            rid = re.search(r'r:id="([^"]+)"', m.group(1))
            href = rels.get(rid.group(1)) if rid else None
            for r in re.findall(r'<w:r[ >].*?</w:r>', m.group(2), re.S):
                yield from one_run(r, href)
        else:
            yield from one_run(m.group(0), None)


def one_run(r, href):
    rpr = re.search(r'<w:rPr>(.*?)</w:rPr>', r, re.S)
    rpr = rpr.group(1) if rpr else ''
    bold = bool(re.search(r'<w:b/>|<w:b w:val="(1|true)"/>', rpr))
    ital = bool(re.search(r'<w:i/>|<w:i w:val="(1|true)"/>', rpr))
    for piece in re.finditer(r'<w:t[^>]*>([^<]*)</w:t>|<w:t/>|<w:tab/>|<w:br/>', r):
        if piece.group(1) is not None:
            yield clean_text(piece.group(1)), bold, ital, href
        elif piece.group(0) == '<w:tab/>':
            yield ' ', bold, ital, href
        elif piece.group(0) == '<w:br/>':
            yield '\n', bold, ital, href


def to_inline(parts):
    """Merge runs into segments and render HTML; returns (html, plain, all_bold, links)."""
    segs = []
    for t, b, i, h in parts:
        if not t:
            continue
        if segs and segs[-1][1:] == [b, i, h]:
            segs[-1][0] += t
        else:
            segs.append([t, b, i, h])
    plain = ''.join(s[0] for s in segs)
    visible = [s for s in segs if s[0].strip()]
    all_bold = bool(visible) and all(s[1] for s in visible)
    # group consecutive segments by link
    out, links = [], []
    k = 0
    while k < len(segs):
        h = segs[k][3]
        grp = [segs[k]]
        k += 1
        while k < len(segs) and segs[k][3] == h:
            grp.append(segs[k])
            k += 1
        inner = ''
        for t, b, i, _ in grp:
            e = html.escape(t, quote=False).replace('\n', '<br>')
            if i and t.strip():
                e = f'<em>{e}</em>'
            if b and t.strip() and not all_bold:
                e = f'<strong>{e}</strong>'
            inner += e
        text = ''.join(g[0] for g in grp)
        if h and h.startswith('http'):
            links.append(h)
            out.append(('link', h, text, inner))
        else:
            out.append(('text', None, text, inner))
    return out, plain, all_bold, links


def render_inline(out):
    """Render inline pieces, applying the Canvas link rules."""
    res = ''
    skip_next_download = False
    for kind, href, text, inner in out:
        if kind == 'link' and CANVAS in href:
            low = text.strip().lower()
            if low.startswith('download'):
                continue  # Canvas's duplicate "Download X" link
            if '/files/' in href and any(w in low for w in WORKBOOK_WORDS):
                res += f'<a href="{{WORKBOOK}}">{inner}</a>'
            else:
                res += inner  # keep the words, drop the dead link
        elif kind == 'link' and any(d in href for d in INTERNAL):
            res += inner  # private UNT link: keep the words only
        elif kind == 'link':
            res += f'<a href="{html.escape(href)}" target="_blank" rel="noopener">{inner}</a>'
        else:
            res += inner
    res = re.sub(r'\s+(<br>)', r'\1', res)
    return res.strip()


body = doc[doc.index('<w:body>') + 8:]
raw = re.findall(r'<w:tbl>.*?</w:tbl>|<w:p[ >].*?</w:p>|<w:p/>', body, re.S)
os.makedirs(imgdir, exist_ok=True)
blocks = []
for idx, b in enumerate(raw):
    if b.startswith('<w:tbl'):
        rows = []
        for row in re.findall(r'<w:tr[ >].*?</w:tr>', b, re.S):
            cells = []
            for c in re.findall(r'<w:tc>.*?</w:tc>', row, re.S):
                paras = re.findall(r'<w:p[ >].*?</w:p>', c, re.S)
                cells.append('<br>'.join(filter(None, (render_inline(to_inline(list(run_parts(p)))[0]) for p in paras))))
            rows.append(cells)
        blocks.append({'i': idx, 'type': 'table', 'rows': rows})
        continue
    for rid in re.findall(r'r:embed="([^"]+)"', b):
        alt = re.search(r'descr="([^"]*)"', b)
        alt = html.unescape(alt.group(1)) if alt else ''
        alt = re.sub(r'\s*AI-generated content may be incorrect\.\s*', '', alt).strip()
        name = f'figure-{idx}{os.path.splitext(rels[rid])[1]}'
        with open(os.path.join(imgdir, name), 'wb') as f:
            f.write(z.read('word/' + rels[rid]))
        blocks.append({'i': idx, 'type': 'img', 'src': name, 'alt': alt})
    out, plain, all_bold, links = to_inline(list(run_parts(b)))
    plain = plain.strip()
    if not plain:
        continue
    sz = [int(s) for s in re.findall(r'<w:sz w:val="(\d+)"', b)]
    num = re.search(r'<w:numId w:val="(\d+)"', b)
    lvl = re.search(r'<w:ilvl w:val="(\d+)"', b)
    lst = None
    if num and num.group(1) != '0':
        ilvl = int(lvl.group(1)) if lvl else 0
        fmt = abs_fmt.get(num_abs.get(num.group(1), ''), {}).get(ilvl, 'bullet')
        lst = {'num': num.group(1), 'lvl': ilvl, 'ordered': fmt not in ('bullet', 'none')}
    blocks.append({'i': idx, 'type': 'p', 'html': render_inline(out), 'text': plain,
                   'size': max(sz) if sz else 0, 'bold': all_bold, 'list': lst,
                   'canvas_only': bool(links) and all(CANVAS in l for l in links)
                   and re.fullmatch(r'https?://\S+', plain) is not None})

json.dump(blocks, open(out_json, 'w'), indent=1, ensure_ascii=False)
print(len(blocks), 'blocks')
