r"""원고의 저자 인용을 발화 DB에서 되짚어 턴 ID와 직전 질문을 찾는다.

   python "_시스템/🛠️인용 되짚기.py"
   → _색인/📇인용 대응표.tsv

   ⚠️ 지문 대조다.  출처 표기가 없는 인용이 대부분이라 이 방법뿐이고,
      그래서 오탐이 있다.  표본을 손으로 확인한 뒤 원고에 반영한다.
"""
import os, io, re, glob, importlib.util

_h = os.path.join(os.path.dirname(os.path.abspath(__file__)), "🛠️발화 공통.py")
_s = importlib.util.spec_from_file_location("cm", _h)
cm = importlib.util.module_from_spec(_s)
_s.loader.exec_module(cm)

TAB, NL = "\t", "\n"
CH = set("%02d" % i for i in range(1, 27))
# 진행 제안은 질문이 아니다 — 묻는 게 아니라 파는 것이다
JUNK = re.compile(r"만들어(?:볼|드릴)?까|정리해(?:볼|드릴)?까|보여(?:줄|드릴)까|해(?:볼|드릴)까"
                  r"|원하(?:면|시면)|드릴까요|바로 갈까|시작할까|다음 단계로|이어서 갈")


def main():
    turns = cm.flat(cm.load())
    stat = dict(인용=0, 찾음=0, 실패=0, 복수=0, 질문=0)
    rows = []
    for p in sorted(glob.glob(os.path.join(cm.SRC, "[0-9]*.md"))):
        ch = os.path.basename(p)[:2]
        if ch not in CH:
            continue
        for ln, line in enumerate(io.open(p, encoding="utf-8").read().split(NL), 1):
            s = line.strip()
            if not s.startswith(">") or s.startswith("> 🗣"):
                continue
            n = cm.norm(s)
            if len(n) < 40:
                continue
            stat["인용"] += 1
            hits = []
            for a in (10, 30, len(n) // 2, max(0, len(n) - 45)):
                probe = n[a:a + 34]
                if len(probe) < 30:
                    continue
                hits = [t for t in turns if t[3] == "화자" and probe in t[5]]
                if hits:
                    break
            if not hits:
                stat["실패"] += 1
                rows.append([ch, str(ln), "", "", "", "실패", "—"])
                continue
            if len(hits) > 1:
                stat["복수"] += 1
            stat["찾음"] += 1
            t = hits[0]
            prev = next((x for x in turns
                         if x[0] == t[0] and x[2] == t[2] - 1 and x[3] == "청자"), None)
            q = ""
            if prev:
                qs = [x.strip() for x in re.findall(r"[^?\n]{10,150}\?", prev[4][-500:])
                      if not JUNK.search(x)]
                if qs:
                    q = re.sub(r"[*#>`\[\]]", "", qs[-1])[:110]
                    stat["질문"] += 1
            rows.append([ch, str(ln), "%s-T%03d" % (t[0], t[2]), t[1], str(t[2]),
                         "복수" if len(hits) > 1 else "단일", q or "—"])

    io.open(os.path.join(cm.OUT, "📇인용 대응표.tsv"), "w", encoding="utf-8").write(
        TAB.join(["장", "원고줄", "턴ID", "대화ID", "순번", "판정", "직전질문"])
        + NL + NL.join(TAB.join(r) for r in rows))
    print("인용 %(인용)d · ✅ 찾음 %(찾음)d · 🔴 실패 %(실패)d "
          "· ⚠️ 복수 %(복수)d · 직전질문 %(질문)d" % stat)


if __name__ == "__main__":
    main()
