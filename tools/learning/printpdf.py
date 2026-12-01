"""Wrap print-body.html with a title page and print it to PDF with headless Chrome.

Usage: python3 -I printpdf.py <build_dir> <out.pdf>
"""
import json
import subprocess
import sys

S, out = sys.argv[1:3]
L = json.load(open(S + '/landing.json'))
body = open(S + '/print-body.html').read()
css = '''@page { size: letter; margin: 0.8in 0.85in; @bottom-center { content: counter(page); font-size: 9pt; color: #777; } }
body { font-family: "Avenir Next", "Helvetica Neue", Arial, sans-serif; font-size: 10.5pt; line-height: 1.5; color: #222; }
.title { page-break-after: always; padding-top: 0.9in; }
.title h1 { font-size: 30pt; margin: 0 0 6pt; }
.title .sub { font-size: 14pt; color: #555; margin-bottom: 30pt; }
.title p { max-width: 5.8in; }
.title h2 { margin-top: 24pt; }
h1.module { page-break-before: always; font-size: 20pt; color: #1b5eab; border-bottom: 2px solid #1b5eab; padding-bottom: 6pt; }
h2 { font-size: 14.5pt; margin: 20pt 0 6pt; page-break-after: avoid; }
h3 { font-size: 12pt; color: #1b5eab; margin: 14pt 0 4pt; page-break-after: avoid; }
h4 { font-size: 10.5pt; margin: 10pt 0 2pt; page-break-after: avoid; }
a { color: #1b5eab; text-decoration: none; word-break: break-word; }
figure { text-align: center; margin: 10pt 0; page-break-inside: avoid; }
figure img { max-width: 80%; }
table { border-collapse: collapse; font-size: 9pt; margin: 8pt 0; }
th, td { border: 1px solid #bbb; padding: 3pt 5pt; vertical-align: top; text-align: left; }
th { background: #eef2f8; }'''
mods = ''.join(f'<li>{m["name"]}</li>' for m in L['modules'])
title = f'''<section class="title">
<h1>Research Will Save Us</h1>
<p class="sub">A research methods course for library employees</p>
<p><strong>Created by Dr. Sarah E. Ryan</strong>, University of North Texas.</p>
<p>Supported by the University of North Texas and its Libraries and by the Institute of Museum and Library Services (IMLS grant RE-254915-OLS-23), as Level 1 of the Joint Professional Development Institute to Cultivate Collaborative Library Scholars (Joint PDI).</p>
<p>License: CC BY-NC. You may share and adapt this work for noncommercial purposes with credit to the creator. This edition was adapted from the online course for open reading; quizzes, discussion boards, videos, and course logistics are not included. Readings link to outside sites as they were listed in the course.</p>
<p>Online edition and course workbook: <a href="https://jointpdi.github.io/learning.html">jointpdi.github.io/learning.html</a></p>
<h2>Modules</h2><ol>{mods}</ol>
</section>'''
html = (f'<!DOCTYPE html><html><head><meta charset="utf-8"><title>Research Will Save Us: Course Materials</title>'
        f'<meta name="author" content="Sarah E. Ryan"><style>{css}</style></head><body>{title}{body}</body></html>')
open(S + '/course-print.html', 'w').write(html)
subprocess.run(['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '--headless=new', '--disable-gpu',
                '--no-pdf-header-footer', f'--print-to-pdf={out}', f'file://{S}/course-print.html'],
               check=True, stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
print('printed', out)
