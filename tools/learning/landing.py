"""Write learning.html from landing.json. Usage: python3 -I landing.py <build_dir> <site_dir>"""
import html
import json
import os
import sys

build, site = sys.argv[1:3]
L = json.load(open(os.path.join(build, 'landing.json')))
HEAD = open(os.path.join(build, 'shell_head.html')).read()
FOOT = open(os.path.join(build, 'shell_foot.html')).read()

modules = '\n'.join(
    f'          <li><a class="module-card" href="learning/module-{m["num"]}.html">'
    f'<span class="module-num" aria-hidden="true">{m["num"]}</span>'
    f'<span class="module-body"><span class="module-title">{html.escape(m["name"], quote=False)}</span>'
    f'<span class="module-summary">{html.escape(m["summary"], quote=False)}</span>'
    + (f'<span class="module-videos">{m["videos"]} video{"s" if m["videos"] > 1 else ""}</span>' if m.get('videos') else '')
    + '</span>'
    f'<span class="module-go" aria-hidden="true">Open &rarr;</span></a></li>'
    for m in L['modules'])
objectives = '\n'.join(f'          <li>{o}</li>' for o in L['objectives'])
intro_video = (f'''
      <figure class="video-block">
        {L["intro_video"]}
        <figcaption>Dr. Sarah E. Ryan introduces the course (3 minutes).</figcaption>
      </figure>''' if L.get('intro_video') else '')
left_out = 'quizzes, discussion boards, and course logistics' if L.get('all_videos') else 'quizzes, discussion boards, module videos, and course logistics'

body = f'''
  <section class="learning-hero">
    <div class="container">
      <h1>Learning</h1>
      <p>Level 1 of Joint PDI built research skills for library employees. At its center is <em>Research Will Save Us</em>, a 10-module research methods course created by Dr. Sarah E. Ryan of the University of North Texas. The full course materials are open here for anyone to read and use.</p>
    </div>
  </section>

  <section class="learning-block" id="course">
    <div class="container">
      <h2>Research Will Save Us</h2>
      <p>Research Will Save Us provides an overview of social science research planning, design, organization, execution, and reporting. The course covers topic selection, literature review development, methodological selection, data collection and management, descriptive and inferential statistical techniques, and scholarly communication. Its focus is library and information science, but the materials are useful to anyone starting a research project.</p>
      <p>Each module has an overview with learning objectives and key concepts, annotated suggested readings, step-by-step research activities, and a skills lab.</p>{intro_video}
      <div class="credit">
        <p><strong>Created by Dr. Sarah E. Ryan</strong>, University of North Texas. Supported by the University of North Texas and its Libraries and by the Institute of Museum and Library Services (IMLS grant RE-254915-OLS-23).</p>
        <p>Licensed <a href="https://creativecommons.org/share-your-work/cclicenses/" target="_blank" rel="noopener">CC BY-NC</a>: you may share and adapt these materials for noncommercial purposes with credit to the creator. This web edition was adapted from the online course for open reading; {left_out} are not included.</p>
      </div>
    </div>
  </section>

  <section class="learning-block" id="objectives">
    <div class="container">
      <h2>What you will learn</h2>
      <ul>
{objectives}
      </ul>
    </div>
  </section>

  <section class="learning-block" id="modules">
    <div class="container">
      <h2>Modules</h2>
      <p>Open a module to read its overview, readings, research steps, and skills lab.</p>
      <ol class="module-list">
{modules}
      </ol>
      <p class="note">Readings and resources link to outside sites as they were listed in the course.</p>
    </div>
  </section>

  <section class="learning-block" id="workbook">
    <div class="container">
      <h2>Downloads</h2>
      <ul class="downloads">
        <li>
          <span class="file-title">Course workbook</span>
          <span class="file-meta">The worksheets used throughout the course, from topic identification to choosing a journal, plus sample interview and focus group scripts and research timelines. 21 pages.</span><br>
          <a class="file-link" href="learning/files/research-will-save-us-workbook.docx">Word (fill in)</a>
          <a class="file-link" href="learning/files/research-will-save-us-workbook.pdf" target="_blank" rel="noopener">PDF</a>
        </li>
        <li>
          <span class="file-title">The whole course</span>
          <span class="file-meta">All 10 modules in one file, for printing or reading offline.</span><br>
          <a class="file-link" href="learning/files/research-will-save-us-course.pdf" target="_blank" rel="noopener">PDF</a>
        </li>
      </ul>
    </div>
  </section>
'''

page = (HEAD.replace('{{P}}', '').replace('{{TITLE}}', 'Learning | Joint PDI')
        .replace('{{DESC}}', 'Research Will Save Us: open course materials from Joint PDI Level 1, a 10-module research methods course for library employees by Dr. Sarah E. Ryan.')
        + body + FOOT.replace('{{P}}', ''))
open(os.path.join(site, 'learning.html'), 'w').write(page)
print('wrote learning.html')
