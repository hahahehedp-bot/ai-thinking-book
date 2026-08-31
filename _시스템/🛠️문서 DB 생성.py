# -*- coding: utf-8 -*-
r"""볼트 문서를 경로로 색인한다.  세션 번호가 없어도 경로가 키가 된다.

   🔴 왜 —  「무엇을 안 캤는지」를 세기 위해서다.  안 세면 「검토했다」를 못 쓴다.  29_부록 C W118
   ⭐ 노드의 `출처:` 와 맞춰서 어느 문서에서 몇 개를 캤는지 낸다.

   쓰기 —  python "🛠️문서 DB 생성.py"
"""
import io, os, re, sys, csv

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))   # HAD/
ATMS = os.path.join(os.path.dirname(HERE), "📗v2", "🧭논지 ATMS.md")
OUT = os.path.join(os.path.dirname(HERE), "_색인", "📇문서 DB.tsv")

# 🔴 원자료와 산출물은 뺀다 — 캘 대상이 아니다
SKIP = ("/.git", "/_색인", "/📕판본", "/nexus/", "/chatgpt-신규", "/제미나이 테이크아웃",
        "/backup/_", "/📜세션 - ", "/📺ChatGPT 대화 원본", "/_참고", "/.obsidian",
        "/_Originals", "/daily", "/private")
# ⭐ 갈래 — 접두 이모지로 가른다.  HAD/CLAUDE.md 의 S.Tree.M.
KIND = {"📺": "외부", "📰": "외부", "📚": "외부",
        "🌳": "나무", "💡": "나무", "🕊️": "나무", "🕊": "나무",
        "🗺️": "지도", "🗺": "지도", "🧭": "지도", "📆": "지도",
        "🤖": "대화", "🗣️": "발화", "🗣": "발화"}


def kind(name):
    for k, v in KIND.items():
        if name.startswith(k):
            return v
    return "일반"


def main():
    # ① 노드의 출처를 모은다
    src = {}
    if os.path.exists(ATMS):
        t = io.open(ATMS, encoding="utf-8").read()
        for m in re.finditer(r'  - id: (\w+)\n(?:.*\n)*?    출처: "(.*?)"', t):
            src.setdefault(m.group(2), []).append(m.group(1))
    # 🔴 출처는 꼬리만 적힌 경우가 많다.  파일명으로 맞춘다 — 경로 조각으로 맞추면 다 걸린다
    bysame = {}
    for k, v in src.items():
        bysame.setdefault(k.rsplit("/", 1)[-1], []).extend(v)

    rows = []
    for base, dirs, files in os.walk(ROOT):
        p = base.replace(os.sep, "/")
        if any(s in p + "/" for s in SKIP):
            dirs[:] = []
            continue
        for f in files:
            if not f.endswith(".md"):
                continue
            full = (p + "/" + f)[len(ROOT.replace(os.sep, "/")) + 1:]
            stem = full[:-3]
            got = bysame.get(stem.rsplit("/", 1)[-1], [])
            try:
                n = os.path.getsize(os.path.join(base, f))
            except OSError:
                n = 0
            rows.append((full, kind(f), n, len(got), " ".join(got)))

    rows.sort(key=lambda r: (-r[3], -r[2]))
    with io.open(OUT, "w", encoding="utf-8", newline="") as fp:
        w = csv.writer(fp, delimiter="\t", lineterminator="\n")
        w.writerow(["경로", "갈래", "바이트", "캔노드", "노드"])
        w.writerows(rows)

    tot = len(rows)
    mined = sum(1 for r in rows if r[3])
    print("✅ 📇문서 DB.tsv")
    print("   %-14s %d" % ("문서", tot))
    print("   %-14s %d" % ("캔 것", mined))
    print("   🔴 %-12s %d" % ("안 캔 것", tot - mined))
    print()
    print("   갈래별 — 전체 / 캔 것 / 바이트")
    agg = {}
    for full, k, n, c, _ in rows:
        a = agg.setdefault(k, [0, 0, 0])
        a[0] += 1
        a[1] += 1 if c else 0
        a[2] += n
    for k in sorted(agg, key=lambda x: -agg[x][2]):
        a = agg[k]
        print("   %-6s %5d / %4d / %9d" % (k, a[0], a[1], a[2]))
    print()
    print("   🔴 안 캔 것 중 큰 것 열둘")
    for full, k, n, c, _ in sorted([r for r in rows if not r[3]], key=lambda r: -r[2])[:12]:
        print("   %6d  %-4s %s" % (n, k, full[:88]))


if __name__ == "__main__":
    main()
