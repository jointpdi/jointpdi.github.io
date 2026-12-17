# Learning pages build

Builds `learning.html`, `learning/module-1.html` to `module-10.html`, and the downloads in `learning/files/` from the Level 1 course workbook Sarah Ryan sent (a Word file holding the workbook plus the Canvas course text). The Word file is not in this repo.

What the build leaves out: phone, email and office hours; UNT syllabus policies, grading and certificate rules; self-quizzes, discussion boards and quiz-only skills labs; links into the UNT Canvas site (worksheet links point to the workbook instead); "Links to an external site." labels; the three Adobe Stock images (replaced by our own figures from `curves.py`); the "IMLS Cuts" bonus (an internal UNT Zoom link). Reading links are kept as they were.

```sh
B=<scratch folder>; SITE=<this repo>
python3 -I parse.py <workbook.docx> $B/blocks.json $B/figs
python3 -I curves.py $B/figs   # our normal-curve figures
cp shell_head.html shell_foot.html $B/
python3 -I render.py $B/blocks.json $B/figs $SITE $B/print-body.html
python3 -I landing.py $B $SITE
python3 -I printpdf.py $B $SITE/learning/files/research-will-save-us-course.pdf   # needs Google Chrome
```

`render.py` and `landing.py` look for the shell templates and `landing.json` in the folder given. The workbook Word/PDF downloads were cut from the same file (everything before the course "Introduction"), with unused images removed, and exported to PDF from Microsoft Word.

## Videos

The course has 10 videos of its own, now on Virginia Tech's Panopto (folder `PDI_Level1`): a course introduction plus 9 in Modules 1, 2, 4, 5, 6 and 7 (Modules 3 and 8 to 10 have none). `videos.json` lists them in course order, each with the Canvas page title it stands in for. To add one, put its Panopto id (the `id=` in its embed code) in `panopto` and rebuild: the introduction plays on `learning.html`, each other video becomes a "Video: ..." section of its module where its Canvas page was, its module card shows a video count, and the print PDF gets a link to it. A video without an id stays out. The embed hides Panopto's own title (`showtitle=false`) because the Panopto names are file names such as `V01 - RWSU - Introduction_JDH_pass_color`. The videos must be viewable without a login.
