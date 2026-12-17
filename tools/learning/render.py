"""Render the Learning pages from blocks.json.

Usage: python3 -I render.py <blocks.json> <figdir> <site_dir> <print_html_out>
"""
import html
import json
import os
import re
import shutil
import sys

blocks_path, figdir, site, print_out = sys.argv[1:5]
B = json.load(open(blocks_path))
ARCHIVE_START = 375

ADOBE_IMAGES = {2248, 2253, 2258}
# Our own figures (curves.py) in place of the Adobe Stock images
REPLACE_IMAGES = {
    2248: ('normal-curve.svg', 'A bell-shaped normal curve. The mean, median, and mode line up at the peak in the center, and the two sides mirror each other.'),
    2253: ('normal-curve-68.svg', 'A normal curve with the area within one standard deviation of the mean shaded: 34% on each side of the mean, 68% in all.'),
    2258: ('normal-curve-typical.svg', 'A normal curve divided into low, average, and high. The average band, within one standard deviation of the mean, holds about two-thirds of the population.'),
}
NOT_HEADINGS = {578, 579, 580, 581, 620, 1743, 2295, 2903}  # example statements and sentences, not headings
DROP_PAGE = re.compile(r'self-quiz|^optional|^articulating and sharing|^notes from our reading vacations|video|imls cuts|skills lab: excel skills|skills lab: i\.r\.b\. at unt', re.I)
DROP_SUBSECTION = {'module to-do list'}
DROP_LINE = re.compile(r'^Due No due date|^Image credit: Adobe stock image', re.I)

# The course videos, on Virginia Tech's Panopto (videos.json); a video without a Panopto id stays out
VIDEOS = json.load(open(os.path.join(os.path.dirname(__file__), 'videos.json')))
VIDEO_PAGES = {v['page']: v for v in VIDEOS if v['panopto']}
PANOPTO = 'https://virginiatech.hosted.panopto.com/Panopto/Pages/'


def video_embed(v):
    src = (f'{PANOPTO}Embed.aspx?id={v["panopto"]}&amp;autoplay=false&amp;offerviewer=true'
           '&amp;showtitle=false&amp;showbrand=true&amp;captions=false&amp;interactivity=all')
    return (f'<div class="video"><iframe src="{src}" title="Video: {html.escape(v["title"])}" loading="lazy" '
            'allow="autoplay; fullscreen" allowfullscreen></iframe></div>')


def video_link(v):
    return (f'<p>Watch the video online: <a href="{PANOPTO}Viewer.aspx?id={v["panopto"]}">{esc(v["title"])}</a> '
            f'({v["minutes"]} minutes).</p>')


def esc(t):
    return html.escape(t, quote=False)


def slug(t):
    return re.sub(r'[^a-z0-9]+', '-', t.lower()).strip('-')[:60]


def is_subhead(x):
    t = x['text'].strip()
    if x['type'] != 'p' or x['list'] or x['size'] or x['i'] in NOT_HEADINGS:
        return False
    if len(t) >= 75 or re.search(r'[.:;,)"”]$', t) or 'http' in t:
        return False
    if re.match(r'(\d+\.\s+[a-z]|\*|Instructions:|Quiz answers|Image credit)', t):
        return False
    return True


def tidy(h):
    h = re.sub(r'\s*,?\s*and share it in the discussion board that comes next', '', h)
    h = re.sub(r',? and answer the questions accordingly', '', h)
    h = re.sub(r' and a discussion board post', '', h)
    if 'Descriptive Statistics Video [18 minutes]' in VIDEO_PAGES:
        h = h.replace('Click to the next page to watch my video', 'Next, watch my video')
    h = re.sub(r'\s*Click to the next page to watch my video[^.]*\.', '', h)
    return h


# Sentences that point to Canvas-only content (quiz questions, Canvas downloads)
POST_FIXES = [
    (r'\s*Or, you can download this\s*Excel sheet', ''),
    (r'Review and diagnose the weaknesses in the following annotated bibliography segments\.\s*', ''),
    (r'to answer five questions about the data\.', 'to explore the data.'),
    (r'Using the study, referenced below, answer the questions\.', 'Read the study, referenced below.'),
    (r'\s*and answer the questions based upon that CFP information\.', '.'),
    (r'\s*Answer the following questions based upon that online information\.', ''),
    (r'\s*Then, answer the questions below based upon those guidelines\.', ''),
]


def post_fix(h):
    for a, b in POST_FIXES:
        h = re.sub(a, b, h)
    return h


# ---- split into modules and pages ----
modules = []
intro = []
cur_mod = cur_page = None
for x in B:
    if x['i'] < ARCHIVE_START:
        continue
    if x['type'] == 'p' and x['size'] == 34:
        if x['text'].startswith('Module'):
            cur_mod = {'title': x['text'].strip(), 'pages': []}
            modules.append(cur_mod)
            cur_page = None
        elif cur_mod and not cur_page:
            cur_mod['title'] += ' ' + x['text'].strip()  # title split over two lines
        continue
    if cur_mod is None:
        intro.append(x)
        continue
    if x['type'] == 'p' and x['size'] == 26:
        cur_page = {'title': x['text'].strip(), 'blocks': []}
        cur_mod['pages'].append(cur_page)
        continue
    if cur_page is not None:
        cur_page['blocks'].append(x)

for m in modules:
    m['title'] = re.sub(r'\s+', ' ', m['title']).strip()
    m['num'] = int(re.match(r'Module (\d+)', m['title']).group(1))
    m['name'] = re.sub(r'^Module \d+:\s*', '', m['title'])


def page_title(t):
    t = re.sub(r'^Module \d+:\s*', '', t)
    t = re.sub(r"^Overview, Learning Objectives, Key Concepts, & To-Do's", 'Overview, Learning Objectives & Key Concepts', t)
    return t


# ---- render blocks to HTML ----
used_figs = set()


def render_blocks(blocks, prefix, fig_prefix):
    out = []
    stack = []  # open lists: (numId, lvl, tag)
    skipping = False

    def close_lists(to_lvl=-1):
        while stack and stack[-1][1] > to_lvl:
            out.append(f'</{stack.pop()[2]}>')

    for x in blocks:
        if x['type'] == 'p' and is_subhead(x):
            skipping = x['text'].strip().lower() in DROP_SUBSECTION
        if skipping:
            continue
        if x['type'] == 'img':
            if x['i'] in ADOBE_IMAGES:
                x = dict(x, src=REPLACE_IMAGES[x['i']][0], alt=REPLACE_IMAGES[x['i']][1])
            close_lists()
            used_figs.add(x['src'])
            alt = html.escape(x['alt'] or 'Figure')
            out.append(f'<figure><img src="{fig_prefix}{x["src"]}" alt="{alt}" loading="lazy"></figure>')
            continue
        if x['type'] == 'table':
            close_lists()
            rows = x['rows']
            t = ['<div class="table-wrap"><table>']
            for r, row in enumerate(rows):
                tag = 'th' if r == 0 else 'td'
                t.append('<tr>' + ''.join(f'<{tag}>{c.replace("{WORKBOOK}", prefix + "learning.html#workbook")}</{tag}>' for c in row) + '</tr>')
            t.append('</table></div>')
            out.append(''.join(t))
            continue
        if x['canvas_only'] or DROP_LINE.search(x['text'].strip()):
            continue
        h = tidy(x['html']).replace('{WORKBOOK}', prefix + 'learning.html#workbook')
        if not re.sub(r'<[^>]+>', '', h).strip():
            continue
        if x['list']:
            if 'discussion board' in x['text'].lower():
                continue
            lvl = x['list']['lvl']
            tag = 'ol' if x['list']['ordered'] else 'ul'
            if stack and stack[-1][1] == lvl and (stack[-1][0] != x['list']['num'] or stack[-1][2] != tag):
                close_lists(lvl - 1)
            close_lists(lvl)
            while not stack or stack[-1][1] < lvl:
                out.append(f'<{tag}>')
                stack.append((x['list']['num'], (stack[-1][1] + 1) if stack else 0, tag))
            out.append(f'<li>{h}</li>')
            continue
        close_lists()
        if x['bold'] and len(x['text']) < 120:
            out.append(f'<h4>{h}</h4>')
        elif is_subhead(x):
            out.append(f'<h3>{h}</h3>')
        else:
            out.append(f'<p>{h}</p>')
    close_lists()
    return '\n'.join(out)


SUMMARY = {
    6: 'In this first of our two statistics modules, we will explore descriptive statistics such as counts, medians, and interquartile ranges.',
    7: 'In this second statistics module, we move from describing a dataset to inferential statistics: hypothesis testing, chi-square tests, t-tests, ANOVA, and regression.',
    10: "In this module, we will wrap up your research plan and this course: which journals you'll target, how you'll share your findings, how to package your research for promotion or tenure, research prizes, and a multi-year research agenda.",
}


def summary(m):
    if m['num'] in SUMMARY:
        return SUMMARY[m['num']]
    for p in m['pages']:
        for x in p['blocks']:
            if x['type'] == 'p' and not x['list'] and len(x['text']) > 80:
                parts = re.split(r'(?<=[.!?])\s+', x['text'].strip())
                return parts[0] if len(parts[0]) >= 70 or len(parts) == 1 else parts[0] + ' ' + parts[1]
    return ''


# ---- page shell ----
HEAD = open(os.path.join(os.path.dirname(__file__), 'shell_head.html')).read()
FOOT = open(os.path.join(os.path.dirname(__file__), 'shell_foot.html')).read()


def shell(title, desc, prefix, body):
    return (HEAD.replace('{{P}}', prefix).replace('{{TITLE}}', esc(title)).replace('{{DESC}}', html.escape(desc))
            + body + FOOT.replace('{{P}}', prefix))


os.makedirs(os.path.join(site, 'learning', 'images'), exist_ok=True)
kept_pages = {}
for m in modules:
    secs = []
    for p in m['pages']:
        v = VIDEO_PAGES.get(p['title'].strip())
        if v:
            t = f'Video: {v["title"]} ({v["minutes"]} minutes)'
            secs.append((slug('Video: ' + v['title']), t, video_embed(v), video_link(v)))
            continue
        if DROP_PAGE.search(page_title(p['title'])):
            continue
        body = post_fix(render_blocks(p['blocks'], '../', 'images/'))
        if not re.sub(r'<[^>]+>', '', body).strip():
            continue
        t = page_title(p['title'])
        secs.append((slug(t), t, body, body))
    kept_pages[m['num']] = secs
    toc = '\n'.join(f'<li><a href="#{s}">{esc(t)}</a></li>' for s, t, _, _ in secs)
    sections = '\n'.join(f'<section class="lesson-section" id="{s}">\n<h2>{esc(t)}</h2>\n{b}\n</section>' for s, t, b, _ in secs)
    prev_l = f'<a href="module-{m["num"]-1}.html">&larr; Module {m["num"]-1}</a>' if m['num'] > 1 else '<a href="../learning.html">&larr; All modules</a>'
    next_l = f'<a href="module-{m["num"]+1}.html">Module {m["num"]+1} &rarr;</a>' if m['num'] < len(modules) else '<a href="../learning.html">All modules &rarr;</a>'
    body = f'''
  <section class="learning-hero">
    <div class="container">
      <p class="eyebrow"><a href="../learning.html">Research Will Save Us</a> &middot; Module {m["num"]} of {len(modules)}</p>
      <h1>{esc(m["name"])}</h1>
    </div>
  </section>
  <section class="lesson">
    <div class="container">
      <nav class="lesson-toc" aria-label="On this page"><h2>On this page</h2><ol>
{toc}
      </ol></nav>
{sections}
      <nav class="lesson-pager" aria-label="Modules">{prev_l}{next_l}</nav>
    </div>
  </section>
'''
    with open(os.path.join(site, 'learning', f'module-{m["num"]}.html'), 'w') as f:
        f.write(shell(f'Module {m["num"]}: {m["name"]} | Joint PDI', f'Research Will Save Us, Module {m["num"]}: {m["name"]}. Open course materials from Joint PDI Level 1.', '../', body))

for name in used_figs:
    shutil.copy(os.path.join(figdir, name), os.path.join(site, 'learning', 'images', name))

# ---- course objectives from the intro ----
objectives, in_obj = [], False
for x in intro:
    if x['type'] != 'p':
        continue
    if x['text'].strip() == 'Course Objectives':
        in_obj = True
        continue
    if in_obj and x['list']:
        objectives.append(x['html'])
    elif in_obj and objectives:
        break
objectives = [o for o in objectives if 'research community' not in o]
intro_video = next((v for v in VIDEOS if v['module'] == 0 and v['panopto']), None)
json.dump({'modules': [{'num': m['num'], 'name': m['name'], 'summary': summary(m),
                        'videos': sum(1 for v in VIDEO_PAGES.values() if v['module'] == m['num'])} for m in modules],
           'objectives': objectives,
           'intro_video': video_embed(intro_video) if intro_video else '',
           'all_videos': all(v['panopto'] for v in VIDEOS)},
          open(os.path.join(os.path.dirname(blocks_path), 'landing.json'), 'w'), indent=1, ensure_ascii=False)

# ---- one printable document for the PDF ----
parts = []
for m in modules:
    parts.append(f'<h1 class="module">Module {m["num"]}: {esc(m["name"])}</h1>')
    for s, t, _, b in kept_pages[m['num']]:
        b = b.replace('src="images/', f'src="{os.path.join(site, "learning", "images")}/')
        b = b.replace('href="../learning.html#workbook"', 'href="https://jointpdi.github.io/learning.html#workbook"')
        parts.append(f'<h2>{esc(t)}</h2>\n{b}')
with open(print_out, 'w') as f:
    f.write('\n'.join(parts))
print('modules', len(modules), 'figures', sorted(used_figs))
for m in modules:
    print(m['num'], m['name'], '|', len(kept_pages[m['num']]), 'sections |', summary(m)[:80])
