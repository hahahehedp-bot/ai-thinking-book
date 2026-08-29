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
    for n, b, c in rows:
        if only and only not in n: continue
        print(f"  {n[:38]:<40}{b:>9,}B{c:>9,}자")
    tb, tc = sum(r[1] for r in rows), sum(r[2] for r in rows)
    print(f"  {'합계 '+str(len(rows))+'파일':<40}{tb:>9,}B{tc:>9,}자 · 원고지 약 {tc//200:,}매")
