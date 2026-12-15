#!/usr/bin/env python3
"""講義のまとめと用語集（Web 資料）のビルド。
src/site.yaml（回の一覧）・src/lectures/<回>/toc.yaml・sections/sNN.md・src/terms*.yaml・src/refs.yaml から
dist/index.html を作る。toc.yaml の無い回は「準備中」のタブになる。
使い方: python3 build.py   （../lecture/ に index.html・img/・icons/ ができる）
"""
import html, json, re, shutil, sys, unicodedata
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent
SRC, DIST = ROOT / 'src', ROOT.parent / 'lecture'   # 公開用の出力はリポジトリの lecture/
site = yaml.safe_load((SRC / 'site.yaml').read_text(encoding='utf-8'))
tdoc = yaml.safe_load((SRC / 'terms.yaml').read_text(encoding='utf-8'))
refs = yaml.safe_load((SRC / 'refs.yaml').read_text(encoding='utf-8'))
GROUPS, TERMS = tdoc['groups'], tdoc['terms']
TERMS.update(yaml.safe_load((SRC / 'terms_add.yaml').read_text(encoding='utf-8')))
TOOLS = site['tools']
LECS = site['lectures']; LEC0 = LECS[0]['id']; LTITLE = {l['id']: l['title'] for l in LECS}
problems = []

# ---------------------------------------------------------------- slides
TOC, slides = {}, {}   # 回ごとの目次と (no, title, chapter, group)
for L in LECS:
    p = SRC / 'lectures' / L['id'] / 'toc.yaml'
    L['ready'] = p.exists()
    if not p.exists(): continue
    TOC[L['id']] = yaml.safe_load(p.read_text(encoding='utf-8'))
    slides[L['id']] = []
    for ch in TOC[L['id']]['chapters']:
        for g in ch.get('groups', [{'name': None, 'slides': ch.get('slides', [])}]):
            for no, title in g['slides']:
                slides[L['id']].append((no, title, ch['name'], g['name']))
SLIDE = {f'{l}-s{no:02d}': t for l, ss in slides.items() for no, t, _, _ in ss}
def secfile(l, no): return SRC / 'lectures' / l / 'sections' / f's{no:02d}.md'
CUR = LEC0   # 本文を処理中の回（[[#s21|…]] の解決に使う）

def ref_url(k):
    r = refs[k]
    if r.get('doi'): return 'https://doi.org/' + r['doi']
    if r.get('url'): return r['url']
    from urllib.parse import quote
    return 'https://scholar.google.com/scholar?q=' + quote(r.get('q', r['text']))

# ---------------------------------------------------------------- auto link
alias = []
for tid, t in TERMS.items():
    names = set(t.get('aliases', [])) | {t['name']}
    for a in names:
        alias.append((a, tid))
alias.sort(key=lambda x: -len(x[0]))
seen = {}
for a, tid in alias:
    if a in seen and seen[a] != tid: problems.append(f'別名の重複: {a} ({seen[a]}, {tid})')
    seen[a] = tid
def _pat(a):
    e = re.escape(html.escape(a, quote=False))
    if re.match(r'[A-Za-z0-9]', a): e = r'(?<![A-Za-z0-9])' + e
    if re.search(r'[A-Za-z0-9]$', a): e = e + r'(?![A-Za-z0-9])'
    return e
ALIAS_RE = re.compile('|'.join(f'(?P<a{i}>{_pat(a)})' for i, (a, _) in enumerate(alias)))
ALIAS_ID = {f'a{i}': tid for i, (_, tid) in enumerate(alias)}

def klink(text, tid):
    return f'<a class="k" data-t="{tid}" href="#t-{tid}">{text}</a>'

def autolink(esc, exclude=None):
    def rep(m):
        tid = ALIAS_ID[m.lastgroup]
        return m.group(0) if tid == exclude else klink(m.group(0), tid)
    return ALIAS_RE.sub(rep, esc)

MATH = []
def mathph(tex, disp):
    MATH.append((tex, disp)); return f'\x00M{len(MATH)-1}\x00'

INLINE = re.compile(r'\$([^$]+)\$|\{\{(\w+)\}\}|\[\[#((?:\w+/)?s\d+)\|([^\]]+)\]\]|\[\[(\w+)\|([^\]]+)\]\]|\*\*(.+?)\*\*|\*([^*\s][^*]*?)\*')
def inline(s, exclude=None):
    out, pos = [], 0
    for m in INLINE.finditer(s):
        out.append(autolink(html.escape(s[pos:m.start()], quote=False), exclude))
        if m.group(1):
            out.append(mathph(m.group(1), False))
        elif m.group(2):
            k = m.group(2)
            if k not in refs: problems.append(f'文献がない: {k}'); out.append(f'[{k}?]')
            else: out.append(f'<a class="cite" href="{html.escape(ref_url(k))}" target="_blank" rel="noopener" title="{html.escape(refs[k]["text"])}">{html.escape(refs[k]["cite"])}</a>')
        elif m.group(3):
            l, _, sn = m.group(3).rpartition('/'); l = l or CUR
            if f'{l}-{sn}' not in SLIDE: problems.append(f'節がない: {l}/{sn}')
            out.append(f'<a class="sl" href="#{l}/{sn}">{html.escape(m.group(4))}</a>')
        elif m.group(5):
            if m.group(5) not in TERMS: problems.append(f'用語がない: {m.group(5)}')
            out.append(klink(html.escape(m.group(6)), m.group(5)))
        elif m.group(7): out.append(f'<strong>{inline(m.group(7), exclude)}</strong>')
        elif m.group(8): out.append(f'<i>{html.escape(m.group(8))}</i>')
        pos = m.end()
    out.append(autolink(html.escape(s[pos:], quote=False), exclude))
    return ''.join(out)

def cjk(s):
    s = ' '.join(s.split())
    s = re.sub(r'(?<=[^\x00-\x7F]) (?=[^\x00-\x7F])', '', s)
    return re.sub(r'(?<=[。、）」]) ', '', s)

def plain(s):
    s = re.sub(r'\{\{\w+\}\}', '', s)
    s = re.sub(r'\$([^$]+)\$', lambda m: re.sub(r'[\\{}_^]', '', m.group(1)), s)
    s = re.sub(r'\[\[#?[\w/]+\|([^\]]+)\]\]', r'\1', s)
    return re.sub(r'\*', '', s)

# ---------------------------------------------------------------- blocks
def render_md(md):
    blocks, plain_txt = [], []
    paras = re.split(r'\n\s*\n', md.strip())
    for p in paras:
        lines = p.strip().split('\n')
        head = lines[0]
        if head.startswith('::figlink'):
            k, fig, cap = [x.strip() for x in head[len('::figlink'):].split('|')]
            r = refs[k]
            blocks.append(f'<div class="figlink"><div class="fl-l">図は論文で見る</div><div class="fl-c"><b>{html.escape(r["cite"])}, {html.escape(fig)}</b>　{inline(cap)}</div>'
                          f'<a class="btn" href="{html.escape(ref_url(k))}" target="_blank" rel="noopener">論文を開く ↗</a></div>')
            plain_txt.append(cap)
        elif head.startswith('::img'):
            f, cap, credit = [x.strip() for x in head[len('::img'):].split('|')]
            if not (SRC.parent / 'img' / f).exists(): problems.append(f'画像がない: {f}')
            from PIL import Image as _I
            try:
                _w,_h=_I.open(ROOT/'img'/f).size
                _k=min(1, 680/_w, 340/_h); _w,_h=round(_w*_k),round(_h*_k)
            except Exception: _w,_h=0,0
            blocks.append(f'<figure><img src="img/{html.escape(f)}" alt="{html.escape(cap)}" width="{_w}" height="{_h}" loading="lazy">'
                          f'<figcaption>{inline(cap)}<span class="credit">{html.escape(credit)}</span></figcaption></figure>')
            plain_txt.append(cap)
        elif head.startswith('::table'):
            note = head.split('|', 1)[1].strip() if '|' in head else ''
            rows = [[c.strip() for c in l.split('|')] for l in lines[1:]]
            th = ''.join(f'<th>{inline(c)}</th>' for c in rows[0])
            tb = ''.join('<tr>' + ''.join(f'<td>{inline(c)}</td>' for c in r) + '</tr>' for r in rows[1:])
            blocks.append(f'<div class="scroll"><table><thead><tr>{th}</tr></thead><tbody>{tb}</tbody></table></div>'
                          + (f'<p class="note">{html.escape(note)}</p>' if note else ''))
            plain_txt += [' '.join(r) for r in rows]
        elif head.startswith('::math'):
            blocks.append('<div class="math">' + ''.join(mathph(l.strip(), True) for l in lines[1:] if l.strip()) + '</div>')
        elif head.startswith('::tool'):
            t = TOOLS[head.split()[1]]
            blocks.append(f'<p><a class="btn" href="{t["url"]}" target="_blank" rel="noopener">{html.escape(t["name"])}を開く ↗</a></p>')
        elif all(l.startswith('- ') for l in lines):
            blocks.append('<ul>' + ''.join(f'<li>{inline(l[2:])}</li>' for l in lines) + '</ul>')
            plain_txt += [plain(l[2:]) for l in lines]
        else:
            txt = cjk(' '.join(l.strip() for l in lines))
            blocks.append(f'<p>{inline(txt)}</p>'); plain_txt.append(plain(txt))
    return '\n'.join(blocks), ' '.join(plain_txt)

# ---------------------------------------------------------------- sections html
sec_html, search_sec, toc_html = [], [], []
for L in LECS:
    l = CUR = L['id']
    sec_html.append(f'<div class="lec" data-l="{l}" hidden>')
    toc_html.append(f'<ul class="tree" data-l="{l}" hidden>')
    if not L['ready']:
        sec_html.append(f'<div class="chap"><h2>{html.escape(L["title"])}</h2><p class="stub">この回の資料は準備中です。</p></div></div>')
        toc_html.append('<li class="tg">準備中</li></ul>'); continue
    cur_ch = cur_g = None
    for no, title, ch, g in slides[l]:
        sid = f'{l}-s{no:02d}'
        if ch != cur_ch:
            if cur_ch is not None: sec_html.append('</div>')
            sec_html.append(f'<div class="chap"><h2>{html.escape(ch)}</h2>'); cur_ch, cur_g = ch, None
        if g and g != cur_g:
            sec_html.append(f'<p class="grp">{html.escape(g)}</p>'); cur_g = g
        f = secfile(l, no)
        if f.exists():
            body, ptxt = render_md(f.read_text(encoding='utf-8')); cls = 'sec'
        else:
            body, ptxt, cls = '<p class="stub">本文は準備中です。</p>', '', 'sec stub'
        sec_html.append(f'<section id="{sid}" class="{cls}"><h3><span class="no">スライド {no}</span>{html.escape(title)}</h3>{body}</section>')
        search_sec.append({'id': sid, 'href': f'{l}/s{no:02d}', 'lec': l, 'title': title, 'text': ptxt, 'ready': f.exists()})
    sec_html.append('</div></div>')
    for ch in TOC[l]['chapters']:
        toc_html.append(f'<li class="tc"><span>{html.escape(ch["name"])}</span><ul>')
        for g in ch.get('groups', [{'name': None, 'slides': ch.get('slides', [])}]):
            if g['name']: toc_html.append(f'<li class="tg">{html.escape(g["name"])}</li>')
            for no, title in g['slides']:
                ready = secfile(l, no).exists()
                toc_html.append(f'<li><a href="#{l}/s{no:02d}" data-s="{l}-s{no:02d}" class="{"" if ready else "dim"}"><span class="n">{no}</span>{html.escape(title)}</a></li>')
        toc_html.append('</ul></li>')
    toc_html.append('</ul>')

# ---------------------------------------------------------------- term data
KIND = {'A': '講義で説明あり', 'B': '講義では名前のみ', 'C': '前提知識'}
tjs = {}
for tid, t in TERMS.items():
    for k in ('rel',):
        for r in t.get(k, []):
            if r not in TERMS: problems.append(f'{tid}: 関連語がない {r}')
    # sec は [番号…]（最初の回）か {回: [番号…]}。kind は A/B/C か {回: A/B/C}
    secd = t.get('sec', [])
    if not isinstance(secd, dict): secd = {LEC0: secd}
    for l, nos in secd.items():
        for n in nos:
            if f'{l}-s{n:02d}' not in SLIDE: problems.append(f'{tid}: スライドがない {l}/{n}')
    kd = t['kind'] if isinstance(t['kind'], dict) else {l: t['kind'] for l in secd} or {LEC0: t['kind']}
    k0 = next(iter(kd.values()))
    tjs[tid] = {
        'name': t['name'], 'en': t.get('en', ''), 'kind': k0, 'kindName': KIND[k0],
        'kindBy': {l: [k, KIND[k]] for l, k in kd.items()}, 'lecs': list(secd),
        'group': t['group'], 'def': inline(cjk(t['def']), exclude=tid),
        'sec': [{'id': f'{l}-s{n:02d}', 'href': f'{l}/s{n:02d}', 'lec': l, 'no': n, 'title': SLIDE.get(f'{l}-s{n:02d}', '?'),
                 'ready': secfile(l, n).exists()} for l, nos in secd.items() for n in nos],
        'rel': t.get('rel', []),
        'refs': [{'cite': refs[r]['cite'], 'text': refs[r]['text'], 'url': ref_url(r), 'doi': bool(refs[r].get('doi'))} for r in t.get('refs', []) if r in refs],
        'tools': [TOOLS[x] for x in t.get('tools', [])],
        'alias': sorted(set(t.get('aliases', [])) - {t['name']}),
        'plain': plain(cjk(t['def'])),
    }
    for r in t.get('refs', []):
        if r not in refs: problems.append(f'{tid}: 文献がない {r}')
# 対称な関連にそろえる（マップの線と「関連する用語」）
for tid, t in tjs.items():
    for r in t['rel']:
        if tid not in tjs[r]['rel']: tjs[r]['rel'].append(tid)

data = {'terms': tjs, 'groups': GROUPS, 'secs': search_sec,
        'lecs': [{'id': L['id'], 'title': L['title'], 'ready': L['ready']} for L in LECS]}

# ---------------------------------------------------------------- write
import subprocess
if MATH:
    r = subprocess.run(['node', str(ROOT / 'katex_render.js')], input=json.dumps(MATH), capture_output=True, text=True, cwd=ROOT)
    MR = json.loads(r.stdout)
    for i, m in enumerate(MR):
        if m.startswith('ERR:'): problems.append(f'式の誤り: {MATH[i][0]} {m}')
    def unph(x): return re.sub('\x00M(\\d+)\x00', lambda m: MR[int(m.group(1))], x)
    sec_html = [unph(x) for x in sec_html]
    for t in tjs.values(): t['def'] = unph(t['def'])
tpl = (ROOT / 'template.html').read_text(encoding='utf-8')
out = (tpl.replace('/*DATA*/', 'const DATA=' + json.dumps(data, ensure_ascii=False).replace('</', '<\\/') + ';')
          .replace('<!--TOC-->', '\n'.join(toc_html))
          .replace('<!--SECTIONS-->', '\n'.join(sec_html))
          .replace('{{TITLE}}', html.escape(site['title']))
          .replace('{{SUBTITLE}}', html.escape(site['subtitle'])))
DIST.mkdir(exist_ok=True)
(DIST / 'index.html').write_text(out, encoding='utf-8')
if (DIST / 'img').exists(): shutil.rmtree(DIST / 'img')
shutil.copytree(ROOT / 'img', DIST / 'img')
if (DIST / 'icons').exists(): shutil.rmtree(DIST / 'icons')
shutil.copytree(ROOT / 'icons', DIST / 'icons', ignore=shutil.ignore_patterns('*.py'))
shutil.copy(SRC / 'manifest.webmanifest', DIST / 'manifest.webmanifest')
print(f'用語 {len(tjs)}、回 {sum(L["ready"] for L in LECS)}/{len(LECS)}、スライド {len(search_sec)}（本文あり {sum(s["ready"] for s in search_sec)}）、文献 {len(refs)}')
for p in problems: print('！', p)
sys.exit(1 if problems else 0)
