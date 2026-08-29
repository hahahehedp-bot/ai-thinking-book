r"""원고 분량 측정 — 매번 정규식을 손으로 다시 쓰다 실수가 반복돼 함수로 고정한다.
   주의: 문자 클래스 안의 하이픈은 반드시 이스케이프(\-)한다.
        빠뜨리면 '>'~'—' 범위로 해석돼 한글이 통째로 지워진다."""
import glob, io, re, os, sys

STRIP = re.compile(r'[#>|*`<>\-—·:\s]')          # ← \- 이스케이프 필수
FM = re.compile(r'^---\n.*?\n---\n', re.S)

def pure(md):
    return len(STRIP.sub('', FM.sub('', md)))

def measure(d='.'):
    rows = []
    for p in sorted(glob.glob(os.path.join(d, '*.md'))):
        raw = io.open(p, encoding='utf-8').read()
        rows.append((os.path.basename(p)[:-3], os.path.getsize(p), pure(raw)))
    return rows

if __name__ == '__main__':
    d = sys.argv[1] if len(sys.argv) > 1 else '.'
    rows = measure(d)
    only = sys.argv[2] if len(sys.argv) > 2 else None
    # 🔴 규칙 3 — 원고와 그 밖을 갈라 찍고, 뺀 것을 이름으로 남긴다.
    #    ⚠️ 예전에는 폴더의 .md 를 전부 더해 「합계」로 찍었다 — 지도·규약이 원고 분량에 섞였다.
    ms = [r for r in rows if r[0][:1].isdigit()]
    et = [r for r in rows if not r[0][:1].isdigit()]
    for n, b, c in ms:
        if only and only not in n: continue
        print(f"  {n[:38]:<40}{b:>9,}B{c:>9,}자")
    tb, tc = sum(r[1] for r in ms), sum(r[2] for r in ms)
    print(f"  {'원고 '+str(len(ms))+'편':<40}{tb:>9,}B{tc:>9,}자 · 원고지 약 {tc//200:,}매")
    print()
    print(f"📐 잰 것 {len(ms)} / 폴더의 .md {len(rows)} · 뺀 것 {len(et)}   ({d})")
    for n, b, c in et:
        print(f"   🔴 {n} — 원고 아님(숫자 접두 없음) · {c:,}자")
    if not ms:
        print("   🔴 이 폴더에 원고가 없다 — 폴더를 인자로 넘겼는지 본다")
