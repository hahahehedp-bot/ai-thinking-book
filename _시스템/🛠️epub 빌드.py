import io, os, re, glob, zipfile, html, sys, datetime, shutil

# ─────────────────────────────────────────────────────────────
#  AI Thinking 통독본 EPUB 빌더
#    python "_시스템/🛠️epub 빌드.py" [버전] [메모]
#    예:  python "_시스템/🛠️epub 빌드.py" 0.3 "15장 중복 정리"
#  버전을 생략하면 마지막 버전에서 0.1 올린다.
#  이전 버전은 📕판본/이전 버전/으로 옮기고 빌드 이력에 기록한다.
# ─────────────────────────────────────────────────────────────

SRC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTDIR = os.path.join(SRC, "📕판본")
ARCH = os.path.join(OUTDIR, "이전 버전")
os.makedirs(ARCH, exist_ok=True)
LOG = os.path.join(OUTDIR, "🗂️빌드 이력.md")

def _last():
    """버전은 0.01씩 오른다. 자잘한 손질이 잦아 0.1 단위는 너무 컸다."""
    vs = []
    for f in glob.glob(os.path.join(OUTDIR, "*.epub")) + glob.glob(os.path.join(ARCH, "*.epub")):
        m = re.search(r'v(\d+\.\d+)', os.path.basename(f))
        if m: vs.append(float(m.group(1)))
    return round(max(vs) + 0.01, 2) if vs else 0.01

if len(sys.argv) > 1 and re.fullmatch(r'\d+\.\d+', sys.argv[1]):
    VERSION, NOTE = sys.argv[1], ' '.join(sys.argv[2:])
else:
    VERSION, NOTE = f"{_last():.2f}", ' '.join(sys.argv[1:])

TODAY = datetime.date.today().isoformat()
OUT = os.path.join(OUTDIR, f"AI Thinking v{VERSION} ({TODAY}).epub")

TITLE = f"AI Thinking — 생각 던지기 (v{VERSION})"
AUTHOR = "유여름"
BOOKID = f"urn:uuid:ai-thinking-{VERSION.replace('.','-')}-{TODAY}"

# ─────────────────────────── 인라인 변환 ───────────────────────────
SUB_O, SUB_C, BR = "\x01", "\x02", "\x03"

def emph(t):
    """*, **, *** 를 스택으로 처리한다. 이 원고는 인용문 전체를 볼드로 감싸고
    그 안에서 다시 강조하는 관행이 있어 중첩·홀수가 흔하다.
    스택 방식이면 중첩도 유효한 XHTML(nested strong)이 되고,
    안 닫힌 것은 끝에서 강제로 닫아 well-formed를 보장한다."""
    out, stack, i, n = [], [], 0, len(t)
    OPEN = {'***': '<strong><em>', '**': '<strong>', '*': '<em>'}
    CLOSE = {'***': '</em></strong>', '**': '</strong>', '*': '</em>'}
    while i < n:
        if t[i] == '<':                       # 이미 삽입된 태그는 통째로 통과
            j = t.find('>', i)
            if j == -1: out.append(t[i]); i += 1; continue
            out.append(t[i:j+1]); i = j+1; continue
        if t[i] == '*':
            run = len(t[i:]) - len(t[i:].lstrip('*'))
            tok = '***' if run == 3 else ('**' if run >= 2 else '*')
            if stack and stack[-1] == tok:
                out.append(CLOSE[tok]); stack.pop()
            else:
                out.append(OPEN[tok]); stack.append(tok)
            i += len(tok); continue
        out.append(t[i]); i += 1
    while stack:                               # 안 닫힌 것 강제 종료
        out.append(CLOSE[stack.pop()])
    return ''.join(out)

# ─── 각주와 미주 ───────────────────────────────────────────
#  🔴 v1 출간본에 [^키] 가 그대로 문자로 나갔다.  2026-08-31 에 잡았다 — 부록 C W117
#  ⭐ 각주 = 간단한 용어 해설<그 자리 팝업> · 미주 = 출처<책 말미>
#     가르는 법 — `[^용어-…]` 는 각주, 나머지는 미주
ENDNOTES = []          # [(번호, 키, 내용, 장파일, 장제목)]
NOTEDEF = {}           # 지금 장의 정의  {키: 내용}
CHAPFN = ['']          # 지금 장의 파일 이름
CHAPFOOT = []          # 지금 장의 각주  [(키, 내용)]


def note_link(key):
    """[^키] 하나를 링크로 바꾼다.  정의가 없으면 그대로 둔다 — 조용히 지우지 않는다."""
    body = NOTEDEF.get(key)
    if body is None:
        return '[^' + key + ']'
    if key.startswith('용어-'):
        if (key, body) not in CHAPFOOT:
            CHAPFOOT.append((key, body))
        i = [k for k, _ in CHAPFOOT].index(key) + 1
        return ('<a epub:type="noteref" class="noteref" href="#fn-' + key +
                '" id="fnr-' + key + '">' + str(i) + ')</a>')
    for num, k, _b, _f, _t in ENDNOTES:
        if k == key:
            n = num
            break
    else:
        n = len(ENDNOTES) + 1
        ENDNOTES.append((n, key, body, CHAPFN[0], ''))
    return ('<a epub:type="noteref" class="noteref" href="notes.xhtml#en' + str(n) +
            '" id="enr' + str(n) + '">' + str(n) + '</a>')


def inline(s):
    s = s.replace("<sub>", SUB_O).replace("</sub>", SUB_C).replace("<br>", BR).replace("<br/>", BR)
    s = html.escape(s, quote=False)
    # <sub>는 '아래첨자'라 TTS가 수식 기호로 보고 건너뛴다. 의미상으로도 틀린 태그이므로
    # 출처·부연 표기는 <span class="src">로 바꾼다. 시각 효과는 CSS로 동일하게 준다.
    s = s.replace(SUB_O, '<span class="src">').replace(SUB_C, "</span>").replace(BR, "<br/>")
    s = re.sub(r'`([^`]+)`', lambda m: '<code>' + m.group(1).replace('*', '\x04') + '</code>', s)
    s = emph(s)
    s = s.replace('\x04', '*')
    s = re.sub(r'\[\[([^\]]+?)\]\]', r'<span class="wiki">\1</span>', s)
    s = re.sub(r'\[([^\]]+?)\]\(([^)]+?)\)', r'<span class="wiki">\1</span>', s)
    s = re.sub(r'\[\^([^\]]{1,60})\]', lambda m: note_link(m.group(1)), s)
    return s

def is_sep(row):
    cells = [c.strip() for c in row.strip().strip('|').split('|')]
    return bool(cells) and all(re.fullmatch(r':?-{2,}:?', c) for c in cells if c != '')

def cells_of(row):
    return [c.strip() for c in row.strip().strip('|').split('|')]

# ─────────────────────────── 블록 변환 ───────────────────────────
def md2xhtml(md):
    md = re.sub(r'^---\r?\n.*?\r?\n---\r?\n', '', md, flags=re.S)   # 프론트매터만 제거
    # 🔴 [^키]: 내용  정의 줄을 먼저 걷어 NOTEDEF 에 넣는다.  본문에는 안 남긴다
    NOTEDEF.clear(); del CHAPFOOT[:]
    def _take(m):
        NOTEDEF[m.group(1)] = m.group(2).strip()
        return ''
    md = re.sub(r'^\[\^([^\]]{1,60})\]:[ \t]*(.+)$', _take, md, flags=re.M)
    lines = md.replace('\r\n', '\n').split('\n')
    out, i, n = [], 0, len(lines)
    while i < n:
        ln = lines[i]
        s = ln.strip()

        if not s:
            i += 1; continue

        m = re.match(r'^(#{1,6})\s+(.*)$', s)
        if m:
            lv = min(len(m.group(1)), 6)
            out.append(f'<h{lv}>{inline(m.group(2))}</h{lv}>')
            i += 1; continue

        if re.fullmatch(r'-{3,}|\*{3,}|_{3,}', s):
            out.append('<hr/>'); i += 1; continue

        if s.startswith('```'):
            i += 1; buf = []
            while i < n and not lines[i].strip().startswith('```'):
                buf.append(html.escape(lines[i], quote=False)); i += 1
            i += 1
            out.append('<pre><code>' + '\n'.join(buf) + '</code></pre>'); continue

        if s.startswith('>'):
            buf = []
            while i < n and lines[i].strip().startswith('>'):
                buf.append(re.sub(r'^\s*>\s?', '', lines[i]))
                i += 1
            # 이 원고의 인용 관행: 한 줄 전체를 **로 감싸고 그 안에서 다시 강조한다.
            # 바깥 **는 벗겨 CSS(blockquote 전체 볼드)에 맡기고, 안쪽 강조만 <strong>으로 살린다.
            def unwrap(x):
                y = x.strip()
                tail = ''
                m2 = re.search(r'(\s*<sub>.*?</sub>\s*)$', y)      # 줄 끝 출처 주석은 떼어 둔다
                if m2:
                    tail = m2.group(1); y = y[:m2.start()].rstrip()
                if y.count('**') % 2 == 1:                          # 표기가 불규칙하면 평문화
                    return y.replace('**', '') + tail
                if y.startswith('**') and y.endswith('**') and len(y) > 4:
                    y = y[2:-2]
                return y + tail
            # 🗣️로 시작하면 청자(잼마)의 말이다. 세로선 색을 달리해 한눈에 가른다.
            cls = ''
            if buf and buf[0].lstrip().startswith('🗣'):
                cls = ' class="jaemma"'
                buf[0] = buf[0].lstrip()[1:].lstrip('️').lstrip()
            body = '<br/>'.join(inline(unwrap(x)) for x in buf if x.strip() != '')
            out.append(f'<blockquote{cls}><p>{body}</p></blockquote>'); continue

        if s.startswith('|'):
            rows = []
            while i < n and lines[i].strip().startswith('|'):
                rows.append(lines[i].strip()); i += 1
            head, body = None, rows
            if len(rows) >= 2 and is_sep(rows[1]):
                head, body = rows[0], rows[2:]
            t = ['<table>']
            if head is not None:
                t.append('<thead><tr>' + ''.join(f'<th>{inline(c)}</th>' for c in cells_of(head)) + '</tr></thead>')
            t.append('<tbody>')
            for r in body:
                if is_sep(r): continue
                t.append('<tr>' + ''.join(f'<td>{inline(c)}</td>' for c in cells_of(r)) + '</tr>')
            t.append('</tbody></table>')
            out.append(''.join(t)); continue

        if re.match(r'^([-*+]|\d+[.)])\s+', s):
            ordered = bool(re.match(r'^\d+[.)]\s+', s))
            items = []
            while i < n and re.match(r'^\s*([-*+]|\d+[.)])\s+', lines[i]):
                items.append(re.sub(r'^\s*([-*+]|\d+[.)])\s+', '', lines[i])); i += 1
            tag = 'ol' if ordered else 'ul'
            out.append(f'<{tag}>' + ''.join(f'<li>{inline(x)}</li>' for x in items) + f'</{tag}>')
            continue

        buf = []
        while i < n and lines[i].strip() and not re.match(r'^\s*(#{1,6}\s|>|\||```|[-*+]\s|\d+[.)]\s)', lines[i]) \
              and not re.fullmatch(r'-{3,}|\*{3,}|_{3,}', lines[i].strip()):
            buf.append(lines[i].strip()); i += 1
        if buf:
            out.append('<p>' + inline(' '.join(buf)) + '</p>')
        else:
            i += 1
    if CHAPFOOT:
        out.append('<section class="footnotes" epub:type="footnotes">')
        out.append('<h2 class="fn-h">\uc6a9\uc5b4</h2>')
        for i, (k, bd) in enumerate(CHAPFOOT, 1):
            out.append('<aside epub:type="footnote" id="fn-' + k + '" class="fn">'
                       '<p><span class="fn-n">' + str(i) + ')</span> ' + inline(bd) +
                       ' <a class="fn-back" href="#fnr-' + k + '">\u21a9</a></p></aside>')
        out.append('</section>')
    return '\n'.join(out)

CSS = """@charset "utf-8";
/* ── 색과 서체 원칙 ───────────────────────────────────────
   이 책은 세 목소리를 구분해야 한다. 그래서 색은 한 곳에만 쓴다.
     · 저자 발화(blockquote) = 앰버 + 산세리프  ← 색이 있는 곳은 여기뿐
     · 관찰자 AI 서술        = 세리프, 색 없음
     · 그 밖의 장치(소제목·표·코드) = 중립 회색
   그리고 배경은 rgba 반투명으로만 준다. 밝은 배경을 고정하면
   다크 화면에서 그 부분만 하얗게 뜨고, 어두운 글자색을 고정하면
   검은 배경에 검은 글씨가 된다.
   ──────────────────────────────────────────────────────── */
/* 리더는 배경만 바꾸고 글자색은 그대로 두는 경우가 있다(「원본 글꼴」 모드).
   그때 글자색을 지정하지 않으면 기본값 검정이 남아 검은 배경에 검은 글씨가 된다.
   color-scheme으로 명암 대응을 선언하고, 글자색은 시스템 색 CanvasText로 잡는다.
   CanvasText는 밝은 배경에서 검정, 어두운 배경에서 흰색으로 저절로 바뀐다. */
:root{color-scheme:light dark}
html,body{margin:0;padding:0}
body{font-family:"Noto Serif KR","Nanum Myeongjo",serif;line-height:1.85;
 padding:1.1em 1.2em;word-break:keep-all;overflow-wrap:break-word;
 color:CanvasText}
h1{font-size:1.55em;line-height:1.35;margin:0 0 1.4em;padding-bottom:.5em;
 border-bottom:3px solid currentColor;font-family:"Noto Sans KR",sans-serif;font-weight:800}
h2{font-size:1.22em;margin:2.4em 0 .9em;padding-left:.55em;
 border-left:5px solid rgba(145,145,160,.55);
 font-family:"Noto Sans KR",sans-serif;font-weight:700}
h3{font-size:1.06em;margin:1.9em 0 .7em;padding-left:.45em;
 border-left:3px solid rgba(145,145,160,.38);
 font-family:"Noto Sans KR",sans-serif;font-weight:700}
h4,h5,h6{font-size:1em;margin:1.5em 0 .6em;font-family:"Noto Sans KR",sans-serif;font-weight:700}
p{margin:0 0 1.05em;text-align:justify}

/* ── 저자 발화 ── 색과 서체를 함께 바꿔 한눈에 갈리게 한다 */
blockquote{margin:1.5em 0;padding:.85em 1em .85em 1.1em;
 border-left:7px solid #b8831f;background:rgba(184,131,31,.38);
 border-radius:0 6px 6px 0;
 font-family:"Noto Sans KR","Malgun Gothic",sans-serif;font-size:.97em;line-height:1.78}
blockquote p{margin:0;text-align:left;font-weight:500}
blockquote p + p{margin-top:.7em}
blockquote strong{font-weight:800;background:rgba(120,80,10,.26);
 padding:0 .18em;border-radius:2px}
blockquote em{font-style:normal;opacity:.85}
blockquote code{background:rgba(120,80,10,.22)}
blockquote .src{opacity:.72}

/* ── 청자(잼마)의 말 ── 저자와 색을 갈라 세로선만 봐도 누가 말했는지 안다.
   앰버의 반대편에서 청록을 골랐다. 저자 쪽보다 옅게 두어 무게도 다르다. */
blockquote.jaemma{border-left-color:#2f7d86;background:rgba(47,125,134,.20);
 font-weight:400}
blockquote.jaemma p{font-weight:400}
blockquote.jaemma strong{font-weight:700;background:rgba(20,90,98,.22)}
blockquote.jaemma::before{content:"잼마";display:block;
 font-size:.72em;letter-spacing:.12em;opacity:.62;margin-bottom:.45em;font-weight:700}
/* 발화 아래에도 위와 같은 빈 줄을 둔다.
   위쪽은 앞 문단의 margin-bottom(1.05em)이 더해져 넓어 보이는데
   아래쪽은 blockquote의 margin만 남아 좁았다. 리더가 마진 병합을
   안 하는 경우가 많아 다음 요소에 직접 준다 — 병합하는 리더에서는
   1.5em으로 흡수되니 어느 쪽이든 위아래가 같아진다. */
blockquote + p, blockquote + ul, blockquote + ol, blockquote + table{margin-top:1.05em}

strong{font-weight:800}
em{font-style:italic}
code{font-family:"D2Coding",Consolas,monospace;font-size:.86em;
 background:rgba(145,145,160,.20);padding:.08em .34em;border-radius:3px}
pre{background:rgba(145,145,160,.14);padding:.9em;border-radius:5px;overflow-x:auto;
 border-left:4px solid rgba(145,145,160,.5);line-height:1.5}
pre code{background:none;padding:0;font-size:.82em}
table{border-collapse:collapse;width:100%;margin:1.3em 0;font-size:.9em;
 font-family:"Noto Sans KR",sans-serif}
th,td{border:1px solid rgba(145,145,160,.6);padding:.5em .6em;text-align:left;vertical-align:top}
th{background:rgba(145,145,160,.22);font-weight:700}
ul,ol{margin:0 0 1.05em;padding-left:1.5em}
li{margin:.35em 0}
hr{border:0;border-top:1px solid rgba(145,145,160,.4);margin:2.2em 0}
.src,sub{font-size:.78em;vertical-align:baseline;line-height:1.5;opacity:.66}
.wiki{border-bottom:1px dotted currentColor;opacity:.82}
.partpage{text-align:center;padding-top:26%}
.pmark{font-size:1.4em;opacity:.45;margin:0 0 1.2em}
.ptitle{border:0;font-size:1.7em;line-height:1.4;margin:0 0 .5em;font-weight:800}
.psub{font-family:"Noto Sans KR",sans-serif;font-size:1em;opacity:.7;margin:0 0 2.6em}
.plist{list-style:none;padding:0;margin:0 auto;display:inline-block;text-align:left;
 font-family:"Noto Sans KR",sans-serif;font-size:.92em;opacity:.78;line-height:2.1}
.plist li{margin:0}
.plist li::before{content:"— ";opacity:.5}

@media (prefers-color-scheme: dark){
  body{color:#e8e8ec}
  th{background:rgba(200,200,215,.20)}
  blockquote{border-left-color:#edb141;background:rgba(237,177,65,.22)}
  blockquote.jaemma{border-left-color:#57b8c4;background:rgba(87,184,196,.20)}
  blockquote.jaemma strong{background:rgba(120,210,220,.24)}
  blockquote strong{background:rgba(255,205,110,.30)}
  blockquote code{background:rgba(255,205,110,.24)}
}

/* 각주와 미주 — 2026-08-31.  각주는 용어 해설, 미주는 출처 */
.noteref{font-size:.72em;vertical-align:super;line-height:0;
  text-decoration:none;color:#b8860b;padding:0 .1em}
.footnotes{margin-top:2.2em;padding-top:.8em;border-top:1px solid #ddd;font-size:.9em}
.fn-h{font-size:.85em;color:#888;letter-spacing:.06em;margin:0 0 .5em}
.fn{margin:.35em 0}
.fn-n{color:#b8860b}
.fn-back{text-decoration:none;color:#b8860b;padding-left:.3em}
ol.endnotes{padding-left:1.4em}
ol.endnotes li.en{margin:.7em 0;font-size:.94em;line-height:1.7}
"""

def page(title, body):
    return ('<?xml version="1.0" encoding="utf-8"?>\n'
            '<!DOCTYPE html>\n'
            '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops"'
            ' xml:lang="ko" lang="ko">\n'
            f'<head><meta charset="utf-8"/><title>{html.escape(title)}</title>'
            '<link rel="stylesheet" type="text/css" href="style.css"/></head>\n'
            f'<body>\n{body}\n</body></html>')

# ─── 부 구조 ───────────────────────────────────────────────
#  00_목차와 집필 지침에 정의된 7부 구성을 그대로 따른다.
#  본문 여러 장이 "2부에서 보았다" "5부에서 다룰"처럼 부를 참조하므로
#  전자책에서도 부가 드러나야 한다.
PARTS = [
    (["00"], "집필 지침", "출간본에서는 빠진다"),
    (["01"], "여는 글", None),
    (["02","03","04","05"], "제1부 · 왜 편향인가", "지금의 AI 사용이 평균을 낳는 이유"),
    (["06","07","08","09","10"], "제2부 · 편향이란 무엇인가", "정의 · 원천 · 조건 · 목적지"),
    (["11","12","13","14","15","16"], "제3부 · 편향을 던진다", "고전적 근거와 방법론 — 생각 던지기"),
    (["17","18"], "제4부 · 편향을 발견한다", "인간 쪽 두 효과"),
    (["19","20"], "제5부 · 편향을 키운다", "AI 쪽 두 효과"),
    (["21","22","23"], "제6부 · 편향이 자라는 환경", "말하기 · 움직임 · 도구"),
    (["24","25"], "제7부 · 편향의 민주화", "확산과 문명"),
    (["26"], "닫는 글", None),
    (["27","28","29"], "부록", None),
    (["30"], "편집 노트", "퇴고용 · 출간본에서는 빠진다"),
]

def part_page(name, sub, titles):
    lis = "".join(f'<li>{html.escape(c)}</li>' for c in titles)
    subh = f'<p class="psub">{html.escape(sub)}</p>' if sub else ''
    return (f'<div class="partpage"><p class="pmark">◆</p>'
            f'<h1 class="ptitle">{html.escape(name)}</h1>{subh}'
            f'<ul class="plist">{lis}</ul></div>')


# ─────────────────────────── 수집 ───────────────────────────
files = sorted(glob.glob(os.path.join(SRC, '*.md')))
chapters = []
for p in files:
    raw = io.open(p, encoding='utf-8').read()
    CHAPFN[0] = 'ch' + os.path.basename(p)[:2] + '.xhtml'   # 🔴 미주가 돌아갈 자리
    body = md2xhtml(raw)
    m = re.search(r'^#\s+(.+)$', re.sub(r'^---\r?\n.*?\r?\n---\r?\n', '', raw, flags=re.S), re.M)
    t = m.group(1).strip() if m else os.path.basename(p)[:-3]
    t = re.sub(r'<sub>.*?</sub>', '', t).strip()
    chapters.append((os.path.basename(p)[:-3], t, body))

# 표지
COVER_IMG = os.path.join(OUTDIR, "cover.jpg")
HAS_COVER = os.path.exists(COVER_IMG)

if HAS_COVER:
    cover = page(TITLE,
        '<div style="margin:0;padding:0;text-align:center">'
        '<img src="cover.jpg" alt="표지" style="max-width:100%;height:auto"/></div>')
    front = page("이 책을 읽기 전에", f"""<div style="padding-top:6%">
<h1 style="border:0;font-size:1.45em;text-align:center;margin-bottom:.2em">이 책을 읽기 전에</h1>
<p style="text-align:center;font-size:.85em;opacity:.55;margin:0 0 2.4em">{TITLE} · 초고 v{VERSION} · {TODAY}</p>

<p>이 책에는 <strong>세 사람</strong>이 나온다. 하나는 인간이고 둘은 AI다.</p>

<table>
<tr><th>역할</th><th>누구</th><th>무엇을 하나</th></tr>
<tr><td><strong>화자</strong></td><td><strong>{AUTHOR}</strong></td><td>걸으면서 <strong>말한다</strong>. 이 책의 저자다</td></tr>
<tr><td><strong>청자</strong></td><td><strong>잼마</strong></td><td>야외에서 <strong>듣고 되묻는다</strong></td></tr>
<tr><td><strong>기자</strong></td><td>이 원고를 쓰는 AI</td><td>책상에서 <strong>적는다</strong></td></tr>
</table>

<p><strong>잼마</strong>는 저자가 대화한 AI들을 함께 부르는 이름이다. ChatGPT와 제미나이 여러 세션이 섞여 있어 <strong>한 인물이 아니다</strong>. 저자가 어릴 적 담요와 인형에 그랬듯 이름을 붙였고, <strong>17장이 그 의인화를 다룬다</strong>.</p>

<p><strong>기자</strong>는 그 대화에 없었다. 남은 기록을 읽고 적을 뿐이다. 플라톤이 소크라테스를, 마태가 예수를 적은 것과 같은 자리이고 <strong>여기서 새로운 것은 적는 쪽이 AI라는 것뿐이다</strong>. 그래서 본문은 저자를 <strong>3인칭</strong>으로 쓴다.</p>

<hr style="margin:2.2em auto;width:38%"/>

<p><strong>두 목소리는 색으로 갈린다.</strong></p>

<blockquote><p>이것이 <strong>저자</strong>의 말이다. 말투와 어순을 그대로 두었고 군더더기만 덜었다. 생략은 <code>(…)</code>로 표시한다.</p></blockquote>

<blockquote class="jaemma"><p>이것이 <strong>잼마</strong>의 말이다. 원문에 이모지와 표기가 섞여 있어 <strong>요지로 옮긴다</strong>.</p></blockquote>

<p>잼마는 <strong>네 자리에서만</strong> 인용한다 — <strong>핵심 질문 · 결정적 아이디어 · 반론 · 보강</strong>. 넷 다 이 책이 <strong>효과</strong>라 부르는 것이라, 지우면 주장의 증거가 함께 사라진다.</p>

<p>⚠️ 는 <strong>확인되지 않았거나 결정되지 않은 것</strong>, 🔴 은 <strong>충돌하거나 틀린 것</strong>이다. <strong>지우지 않고 남겨 두었다.</strong></p>

<p style="opacity:.82;font-size:.94em">저자가 그렇게 정했기 때문이다 — <em>"책이야 팔리든 말든 제대로 보여 주는 게 가장 중요해. 사실을 남겨야 의미가 있지 않겠어?"</em></p>
</div>""")
else:
    front = None
    cover = page(TITLE, f"""<div style="text-align:center;padding-top:22%">
<h1 style="border:0;font-size:2.05em;margin-bottom:.15em">AI Thinking</h1>
<p style="font-size:1.25em;color:#555;margin:0 0 2.4em;font-family:'Noto Sans KR',sans-serif">생각 던지기</p>
<p style="font-size:1.05em;margin:0 0 .4em">{AUTHOR}</p>
<p style="color:#888;font-size:.9em;margin:0">초고 v{VERSION} · {TODAY}</p>
<hr style="margin:2.8em auto;width:38%"/>
<p style="color:#777;font-size:.86em;line-height:1.9;text-align:center">
이 책에는 <strong>세 목소리</strong>가 있다.<br/>
<strong>저자</strong>는 인용문으로, <strong>당사자 AI</strong>는 직접 인용하지 않고,<br/>
<strong>관찰자 AI</strong>가 서술한다.<br/><br/>
⚠️ 표시는 <strong>미결 쟁점</strong>이다. 그대로 남겨 두었다.</p>
</div>""")

import xml.etree.ElementTree as _ET
def safe_page(title, body, tag):
    """XHTML이 깨지면 문제 블록의 태그를 벗겨 평문으로 낮춘다. 내용은 잃지 않는다."""
    doc = page(title, body)
    try:
        _ET.fromstring(doc); return doc
    except Exception:
        pass
    fixed, bad = [], 0
    for blk in body.split('\n'):
        try:
            _ET.fromstring('<r>' + blk + '</r>'); fixed.append(blk)
        except Exception:
            bad += 1
            fixed.append('<p>' + html.escape(re.sub(r'<[^>]+>', '', blk), quote=False) + '</p>')
    doc = page(title, '\n'.join(fixed))
    _ET.fromstring(doc)
    print(f"    [복구] {title[:26]} — 블록 {bad}개 평문화")
    return doc

items, spine, nav = [], [], []
items.append(('cover.xhtml', 'application/xhtml+xml', cover))
spine.append('cover.xhtml')
nav.append(('cover.xhtml', '표지', []))
if HAS_COVER:
    items.append(('front.xhtml', 'application/xhtml+xml', front))
    spine.append('front.xhtml')
    nav.append(('front.xhtml', '이 책을 읽기 전에', []))

by_key = {stem[:2]: (stem, t2, b) for stem, t2, b in chapters}
npart = 0
for keys, pname, psub in PARTS:
    have = [k for k in keys if k in by_key]
    if not have: continue
    npart += 1
    pf = f'part{npart:02d}.xhtml'
    items.append((pf, 'application/xhtml+xml',
                  page(pname, part_page(pname, psub, [by_key[k][1] for k in have]))))
    spine.append(pf)
    kids = []
    for k in have:
        stem, t2, body = by_key[k]
        fn = f'ch{k}.xhtml'
        items.append((fn, 'application/xhtml+xml', safe_page(t2, body, stem)))
        spine.append(fn); kids.append((fn, t2))
    nav.append((pf, pname, kids))

# 🔴 미주 — 책 말미.  본문으로 돌아가는 링크를 함께 단다
if ENDNOTES:
    rows = []
    for num, key, body, fn, _t in ENDNOTES:
        rows.append('<li id="en' + str(num) + '" class="en"><p>' + inline(body) +
                    ' <a class="fn-back" href="' + fn + '#enr' + str(num) + '">↩</a></p></li>')
    nb = ('<h1>미주</h1>' +
          '<p class="src">출처와 근거다.  본문의 번호를 누르면 여기로 오고, '
          '↩ 를 누르면 읽던 자리로 돌아간다.</p>' +
          '<ol class="endnotes">' + ''.join(rows) + '</ol>')
    items.append(('notes.xhtml', 'application/xhtml+xml', page('미주', nb)))
    spine.append('notes.xhtml')
    nav.append(('notes.xhtml', '미주', []))

manifest = '\n'.join(
    f'    <item id="{os.path.splitext(f)[0]}" href="{f}" media-type="{mt}"/>' for f, mt, _ in items)
opf = f"""<?xml version="1.0" encoding="utf-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bookid" xml:lang="ko">
  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
    <dc:identifier id="bookid">{BOOKID}</dc:identifier>
    <dc:title>{html.escape(TITLE)}</dc:title>
    <dc:creator>{html.escape(AUTHOR)}</dc:creator>
    <dc:language>ko</dc:language>
    <dc:date>{TODAY}</dc:date>
    <dc:description>초고 통독본</dc:description>
    <meta property="dcterms:modified">{TODAY}T00:00:00Z</meta>
{'    <meta name="cover" content="cover-image"/>' if HAS_COVER else ''}
  </metadata>
  <manifest>
{manifest}
    <item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>
    <item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>
    <item id="css" href="style.css" media-type="text/css"/>
{'    <item id="cover-image" href="cover.jpg" media-type="image/jpeg" properties="cover-image"/>' if HAS_COVER else ''}
  </manifest>
  <spine toc="ncx">
{chr(10).join(f'    <itemref idref="{os.path.splitext(f)[0]}"/>' for f in spine)}
  </spine>
</package>"""

def _li(f, t, kids):
    inner = ''
    if kids:
        inner = '<ol>' + ''.join(f'<li><a href="{k}">{html.escape(v)}</a></li>' for k, v in kids) + '</ol>'
    return f'<li><a href="{f}">{html.escape(t)}</a>{inner}</li>'

navdoc = ('<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE html>\n'
 '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="ko">\n'
 '<head><meta charset="utf-8"/><title>목차</title>'
 '<link rel="stylesheet" type="text/css" href="style.css"/></head><body>\n'
 '<nav epub:type="toc" id="toc"><h1>목차</h1><ol>\n'
 + '\n'.join(_li(f, t, k) for f, t, k in nav)
 + '\n</ol></nav></body></html>')

_pts = []; _k = 0
for f, t, kids in nav:
    _k += 1; sub = ''
    for kf, kt in kids:
        _k += 1
        sub += (f'<navPoint id="n{_k}" playOrder="{_k}"><navLabel><text>{html.escape(kt)}</text>'
                f'</navLabel><content src="{kf}"/></navPoint>')
    _pts.append(f'    <navPoint id="p{f}" playOrder="{_k - len(kids)}"><navLabel>'
                f'<text>{html.escape(t)}</text></navLabel><content src="{f}"/>{sub}</navPoint>')
points = '\n'.join(_pts)

ncx = f"""<?xml version="1.0" encoding="utf-8"?>
<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1">
  <head><meta name="dtb:uid" content="{BOOKID}"/></head>
  <docTitle><text>{html.escape(TITLE)}</text></docTitle>
  <navMap>
{points}
  </navMap>
</ncx>"""

with zipfile.ZipFile(OUT, 'w') as z:
    z.writestr(zipfile.ZipInfo('mimetype'), 'application/epub+zip', compress_type=zipfile.ZIP_STORED)
    z.writestr('META-INF/container.xml',
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
        '<rootfiles><rootfile full-path="OEBPS/content.opf" '
        'media-type="application/oebps-package+xml"/></rootfiles></container>',
        compress_type=zipfile.ZIP_DEFLATED)
    for f, mt, data in items:
        z.writestr('OEBPS/' + f, data, compress_type=zipfile.ZIP_DEFLATED)
    z.writestr('OEBPS/style.css', CSS, compress_type=zipfile.ZIP_DEFLATED)
    z.writestr('OEBPS/content.opf', opf, compress_type=zipfile.ZIP_DEFLATED)
    z.writestr('OEBPS/nav.xhtml', navdoc, compress_type=zipfile.ZIP_DEFLATED)
    z.writestr('OEBPS/toc.ncx', ncx, compress_type=zipfile.ZIP_DEFLATED)
    if HAS_COVER:
        z.write(COVER_IMG, 'OEBPS/cover.jpg', compress_type=zipfile.ZIP_DEFLATED)

# 이전 버전 보관
for f in glob.glob(os.path.join(OUTDIR, "*.epub")):
    if os.path.abspath(f) != os.path.abspath(OUT):
        shutil.move(f, os.path.join(ARCH, os.path.basename(f)))

# 빌드 이력
row = f"| **v{VERSION}** | {TODAY} | {len(chapters)}편 | {os.path.getsize(OUT):,} B | {NOTE or '—'} |"
if os.path.exists(LOG):
    log = io.open(LOG, encoding='utf-8').read().rstrip()
    log = log.replace("<!--ROWS-->", "<!--ROWS-->\n" + row, 1)
else:
    log = ("# 🗂️빌드 이력\n\n"
           "> `_시스템/🛠️epub 빌드.py`로 만든 통독본 목록이다. "
           "최신본은 `📕판본/`에, 이전 버전은 `📕판본/이전 버전/`에 있다.\n\n"
           "| 버전 | 날짜 | 편수 | 크기 | 무엇이 바뀌었나 |\n"
           "| :-- | :-- | --: | --: | :-- |\n"
           "<!--ROWS-->\n" + row)
io.open(LOG, 'w', encoding='utf-8').write(log + "\n")

print(f"생성: {OUT}")
print(f"v{VERSION} · {len(chapters)}편 + 표지 · {os.path.getsize(OUT):,} 바이트")
if NOTE: print(f"메모: {NOTE}")
