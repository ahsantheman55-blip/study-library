#!/usr/bin/env python3
"""Generate the Study Library pages (plain accessible HTML, lang en-GB) from the finished text files.
Text is copied word for word; only markup is added. Usage: python3 tools/build_pages.py [output_dir]"""
import os, re, sys, html, glob

HB = '/workspace/highbrow-segments'
CH = '/workspace/chess-studies'
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
APP = 'https://ahsantheman55-blip.github.io/combined-sanctuary/'

CSS = """
body{font-family:Georgia,'Times New Roman',serif;font-size:1.15rem;line-height:1.6;max-width:44rem;margin:0 auto;padding:1rem;color:#111;background:#fff}
a{color:#0b3d91}a:focus,a:hover{background:#ffec99;color:#000;outline:3px solid #000}
.skip{position:absolute;left:-999px}.skip:focus{left:0;background:#ffec99;padding:.5rem;z-index:5}
h1{font-size:1.8rem;line-height:1.25}h2{font-size:1.4rem;margin-top:2rem;border-top:2px solid #444;padding-top:.5rem}h3{font-size:1.15rem;margin-top:1.5rem}
nav ul{list-style:none;padding:0;display:flex;flex-wrap:wrap;gap:.5rem 1.2rem}
p.cue{font-family:Arial,Helvetica,sans-serif;font-size:1rem;background:#eef2f7;padding:.4rem .6rem}
@media (prefers-color-scheme:dark){body{background:#111;color:#eee}a{color:#9ec3ff}p.cue{background:#1e2733}a:focus,a:hover{background:#ffec99;color:#000}}
"""

def esc(s): return html.escape(s, quote=False)
URL = re.compile(r'(https?://[^\s;)]+)')
def linkify(s):
    out, pos = '', 0
    for m in URL.finditer(s):
        out += esc(s[pos:m.start()]); u = m.group(1).rstrip('.,')
        out += '<a href="%s">%s</a>' % (html.escape(u), esc(u)); pos = m.start() + len(u)
    return out + esc(s[pos:])

def page(title, body, back, nav_extra=''):
    """back: list of (href, label) shown as navigation at the top and bottom."""
    nav = '<nav aria-label="Page navigation"><ul>%s</ul></nav>' % ''.join('<li><a href="%s">%s</a></li>' % (h, esc(l)) for h, l in back)
    return ('<!DOCTYPE html>\n<html lang="en-GB">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            '<title>%s</title>\n<style>%s</style>\n</head>\n<body>\n<a class="skip" href="#main">Skip to the main text</a>\n<header>%s</header>\n<main id="main">\n%s\n</main>\n<footer>%s</footer>\n</body>\n</html>\n'
            % (esc(title), CSS, nav, body, nav))

def render_lines(lines, linkify_urls=False):
    """A paragraph's lines: runs of '- ' lines become a list, other lines are joined with line breaks."""
    out, run, plain = [], [], []
    f = linkify if linkify_urls else esc
    def fl_plain():
        nonlocal plain
        if plain: out.append('<p>' + '<br>\n'.join(f(l) for l in plain) + '</p>'); plain = []
    def fl_run():
        nonlocal run
        if run: out.append('<ul>' + ''.join('<li>%s</li>' % f(l[2:].strip()) for l in run) + '</ul>'); run = []
    for l in lines:
        if l.lstrip().startswith('- '):
            fl_plain(); run.append(l.strip())
        else:
            fl_run(); plain.append(l.strip())
    fl_plain(); fl_run()
    return '\n'.join(out)

def paragraphs(lines):
    paras, p = [], []
    for l in lines:
        if l.strip(): p.append(l.rstrip())
        elif p: paras.append(p); p = []
    if p: paras.append(p)
    return paras

def slug_id(s): return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')[:50]

# ---------------- Highbrow ----------------
def hb_items():
    txt = open(os.path.join(HB, '00-index.txt'), encoding='utf-8').read()
    items, batch = [], None
    for m in re.finditer(r'^(Batch \d+)$|^(\d+)\. (.+)\nFields joined: (.*)\nSpoken words: (\d+)\nSound cues: (\d+)\nEstimated minutes: ([\d.]+)\nFile: (\S+)', txt, re.M):
        if m.group(1): batch = m.group(1); continue
        items.append(dict(n=int(m.group(2)), title=m.group(3), fields=m.group(4), words=int(m.group(5)), cues=int(m.group(6)), minutes=m.group(7), file=m.group(8), batch=batch))
    return items

def hb_heading(s):
    return s in ('Opening', 'Closing') or s.startswith('Open questions to carry') or re.match(r'^Section \d+:', s) is not None

def build_highbrow(items):
    os.makedirs(os.path.join(OUT, 'highbrow'), exist_ok=True)
    for i, it in enumerate(items):
        raw = open(os.path.join(HB, it['file']), encoding='utf-8').read().split('\n')
        head, rest = raw[:3], raw[3:]
        jump, body, srcs = [], [], False
        parts = []
        # split at the ========== divider (not spoken notes follow it)
        k = next((j for j, l in enumerate(rest) if l.startswith('==========')), len(rest))
        main_lines, tail = rest[:k], rest[k + 1:]
        for p in paragraphs(main_lines):
            if len(p) == 1 and hb_heading(p[0].strip()):
                hid = slug_id(p[0]); jump.append((hid, p[0].strip()))
                body.append('<h2 id="%s">%s</h2>' % (hid, esc(p[0].strip())))
            elif all(l.strip().startswith('[') for l in p):
                for l in p: body.append('<p class="cue">%s</p>' % esc(l.strip()))
            else:
                body.append(render_lines(p))
        if tail:
            jump.append(('sources', 'Sources checked notes'))
            body.append('<h2 id="sources">Sources checked and production notes (not spoken)</h2>')
            for p in paragraphs(tail):
                if len(p) == 1 and p[0].startswith('SOURCES CHECKED'): body.append('<p>%s</p>' % esc(p[0].strip()))
                elif all(l.strip().startswith('[') for l in p):
                    for l in p: body.append('<p class="cue">%s</p>' % esc(l.strip()))
                else: body.append(render_lines(p))
        jl = '<h2 id="jump">Jump to</h2>\n<ul>%s</ul>' % ''.join('<li><a href="#%s">%s</a></li>' % (h, esc(t)) for h, t in jump)
        meta = '<p>%s</p>\n<p>Estimated length %s minutes, %d spoken words, %d sound cues. Sound cue lines are in square brackets and are not spoken.</p>' % (esc(head[2].strip()), it['minutes'], it['words'], it['cues'])
        h1 = '<h1>%d. %s</h1>' % (it['n'], esc(it['title']))
        back = [('index.html', 'Highbrow index'), ('../index.html', 'Study Library home')]
        if i > 0: back.append((items[i - 1]['file'].replace('.txt', '.html'), 'Previous piece'))
        if i + 1 < len(items): back.append((items[i + 1]['file'].replace('.txt', '.html'), 'Next piece'))
        fn = it['file'].replace('.txt', '.html')
        open(os.path.join(OUT, 'highbrow', fn), 'w', encoding='utf-8').write(page('%d. %s, Highbrow Study Segments' % (it['n'], it['title']), h1 + '\n' + meta + '\n' + jl + '\n' + '\n'.join(body), back))
    lis = ''.join('<li><a href="%s">%d. %s</a><br>%s. About %s minutes.</li>\n' % (it['file'].replace('.txt', '.html'), it['n'], esc(it['title']), esc('Fields joined: ' + it['fields']), it['minutes']) for it in items)
    body = ('<h1>Highbrow Study Segments</h1>\n<p>%d finished audio scripts. Each is self-contained and can be read in any order. Each opens by framing a question, builds intuition before rigour, ends with open questions, and closes by landing the idea. Estimated length is about 11 to 14 minutes each at about 150 words a minute, plus the sound cues. Lines in square brackets are sound cues and notes, not spoken.</p>\n'
            '<p>Pieces are listed in order from 1 to %d. Use the heading navigation of your screen reader or the links below.</p>\n<ol>\n%s</ol>' % (len(items), len(items), lis.replace('<li>', '<li>', 1)))
    # ordered list numbers duplicate the numbers in the text: use an unordered list instead
    body = body.replace('<ol>', '<ul>').replace('</ol>', '</ul>')
    open(os.path.join(OUT, 'highbrow', 'index.html'), 'w', encoding='utf-8').write(page('Highbrow Study Segments: index', body, [('../index.html', 'Study Library home'), ('../chess/index.html', 'Chess studies index')]))

# ---------------- Chess ----------------
def ch_items():
    txt = open(os.path.join(CH, 'studies', '00-index.txt'), encoding='utf-8').read()
    return sorted(((int(m.group(1)), m.group(2)) for m in re.finditer(r'^(\d+)\. .*?File: (\S+?\.txt)\.', txt, re.M)))

def build_chess(items):
    os.makedirs(os.path.join(OUT, 'chess'), exist_ok=True)
    info = []
    for i, (n, f) in enumerate(items):
        raw = open(os.path.join(CH, 'studies', f), encoding='utf-8').read().split('\n')
        i1 = next(j for j, l in enumerate(raw) if l.strip() == 'PART ONE: FULL STUDY MODE')
        i2 = next(j for j, l in enumerate(raw) if l.strip() == 'PART TWO: FUN MODE')
        title = raw[1].strip()
        info.append((n, f, title, raw[2].strip(), raw[3].strip()))
        def render_part(lines, mode):
            body, jump = [], []
            for p in paragraphs(lines):
                if len(p) == 1 and re.match(r'^(SECTION \d+:|AFTER THE STUDY:)', p[0].strip()):
                    hid = slug_id(p[0]); jump.append((hid, p[0].strip()))
                    body.append('<h3 id="%s">%s</h3>' % (hid, esc(p[0].strip())))
                elif mode == 'fun' and re.match(r'^(Best move \d+|Quick board picture)', p[0].strip()) and len(p) >= 1:
                    first = p[0].strip()
                    m = re.match(r'^(Best move \d+, at move \d+\.)\s*(.*)$', first)
                    if m:
                        hid = slug_id(m.group(1)); jump.append((hid, m.group(1)))
                        body.append('<h3 id="%s">%s</h3>' % (hid, esc(m.group(1))))
                        rest = ([m.group(2)] if m.group(2) else []) + p[1:]
                        if rest: body.append(render_lines(rest))
                    else: body.append(render_lines(p))
                else:
                    body.append(render_lines(p))
            return body, jump
        head = [l for l in raw[2:i1] if True]
        head_html = '\n'.join(render_lines(p) for p in paragraphs(head))
        fb, fj = render_part(raw[i1 + 1:i2], 'full')
        nb, nj = render_part(raw[i2 + 1:], 'fun')
        jump = ('<h2 id="jump">Jump to</h2>\n<ul>\n<li><a href="#full-mode">Part one: full study mode</a></li>\n<li><a href="#fun-mode">Part two: fun mode</a></li>\n'
                + ''.join('<li><a href="#%s">%s</a></li>\n' % (h, esc(t)) for h, t in fj if t.startswith('AFTER THE STUDY'))
                + '</ul>')
        body = ('<h1>%s</h1>\n%s\n%s\n<h2 id="full-mode">PART ONE: FULL STUDY MODE</h2>\n%s\n<h2 id="fun-mode">PART TWO: FUN MODE</h2>\n%s'
                % (esc(title), head_html, jump, '\n'.join(fb), '\n'.join(nb)))
        back = [('index.html', 'Chess studies index'), ('../index.html', 'Study Library home'), ('#full-mode', 'Full study mode'), ('#fun-mode', 'Fun mode')]
        if i > 0: back.append((items[i - 1][1].replace('.txt', '.html'), 'Previous study'))
        if i + 1 < len(items): back.append((items[i + 1][1].replace('.txt', '.html'), 'Next study'))
        open(os.path.join(OUT, 'chess', f.replace('.txt', '.html')), 'w', encoding='utf-8').write(page(title + ', Independent Chess Studies', body, back))
    lis = ''.join('<li><a href="%s">%s</a><br>%s<br>%s<br>Both modes on the page: <a href="%s#full-mode">full study mode</a> and <a href="%s#fun-mode">fun mode</a>.</li>\n'
                  % (f.replace('.txt', '.html'), esc(t), esc(g), esc(th), f.replace('.txt', '.html'), f.replace('.txt', '.html')) for n, f, t, g, th in info)
    body = ('<h1>Independent Chess Studies</h1>\n<p>%d finished studies. Each study page has two parts with headings to jump between them: part one is the full study mode, part two is the fun mode. The result of each game appears only in a clearly marked section after the full study. Moves are spoken first, with standard notation in brackets. Every move was replayed and checked with the python-chess library against a game record.</p>\n'
            '<p><a href="catalogue.html">The research catalogue of verified games</a> is the reference list behind the studies.</p>\n<ul>\n%s</ul>' % (len(items), lis))
    open(os.path.join(OUT, 'chess', 'index.html'), 'w', encoding='utf-8').write(page('Independent Chess Studies: index', body, [('../index.html', 'Study Library home'), ('catalogue.html', 'Catalogue'), ('../highbrow/index.html', 'Highbrow index')]))

def build_catalogue():
    raw = open(os.path.join(CH, 'catalog.md'), encoding='utf-8').read().split('\n')
    body, jump = [], []
    for p in paragraphs(raw):
        if len(p) == 1 and p[0].startswith('# '): body.append('<h1>%s</h1>' % esc(p[0][2:].strip()))
        elif len(p) == 1 and p[0].startswith('## '):
            hid = slug_id(p[0][3:]); jump.append((hid, p[0][3:].strip())); body.append('<h2 id="%s">%s</h2>' % (hid, esc(p[0][3:].strip())))
        elif re.match(r'^\d+\. ', p[0]):
            body.append('<h3>%s</h3>' % esc(p[0].strip()))
            if len(p) > 1: body.append(render_lines(p[1:], True))
        else: body.append(render_lines(p, True))
    jl = '<h2 id="jump">Jump to</h2>\n<ul>%s</ul>' % ''.join('<li><a href="#%s">%s</a></li>' % (h, esc(t)) for h, t in jump)
    # put the jump list after the first heading and its notes: simplest is after the h1
    first = body[0]; body = [first, jl] + body[1:]
    open(os.path.join(OUT, 'chess', 'catalogue.html'), 'w', encoding='utf-8').write(page('Independent Chess Studies: research catalogue', '\n'.join(body), [('index.html', 'Chess studies index'), ('../index.html', 'Study Library home')]))

def build_home(nh, nc):
    body = ('<h1>Study Library</h1>\n<p>Two collections of audio scripts for listening and reading, written for Ahsan Ali. Each page is plain text with real headings, so a screen reader can jump by heading. They are also in the Cross-disciplinary Sanctuary app, where Daniel reads them aloud.</p>\n'
            '<ul>\n<li><a href="highbrow/index.html">Highbrow Study Segments</a>: %d pieces, one page each.</li>\n'
            '<li><a href="chess/index.html">Independent Chess Studies</a>: %d studies, one page each with full study mode and fun mode.</li>\n'
            '<li><a href="chess/catalogue.html">Chess research catalogue</a>: the verified games behind the studies, on one page.</li>\n'
            '<li><a href="%s">Cross-disciplinary Sanctuary app</a>: open Lectures to find Highbrow Study Segments and Independent Chess Studies.</li>\n</ul>' % (nh, nc, APP))
    open(os.path.join(OUT, 'index.html'), 'w', encoding='utf-8').write(page('Study Library', body, [('highbrow/index.html', 'Highbrow Study Segments'), ('chess/index.html', 'Independent Chess Studies'), ('chess/catalogue.html', 'Catalogue')]))

if __name__ == '__main__':
    hb = hb_items(); ch = ch_items()
    build_highbrow(hb); build_chess(ch); build_catalogue(); build_home(len(hb), len(ch))
    print('highbrow pages', len(hb), 'chess pages', len(ch), 'plus index pages and catalogue')
