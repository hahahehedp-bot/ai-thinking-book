r"""아직 원고에 안 쓴 화자 발화를 목록으로 낸다.  중복과 되풀이를 묶는다.

   python "_시스템/🛠️미인용 목록.py"
   → _색인/📇미인용 발화.tsv

   🔴 번호는 이미 붙어 있으므로 잇는 일이 없다.  돌리면 매번 다시 나온다.

   ⚠️ 「미인용」은 「미검토」가 아니다.  세 가지가 섞여 있다.
      ① 브랜치 쌍둥이 — 같은 대화의 가지라 글자까지 같다
      ② 되풀이  — 🔴 세션이 바뀌면 AI 에게 맥락이 없어 저자가 같은 설명을 다시 했다
      ③ 읽고 안 쓴 것 · 아직 안 본 것
"""
import os, io, collections, importlib.util

_h = os.path.join(os.path.dirname(os.path.abspath(__file__)), "🛠️발화 공통.py")
_s = importlib.util.spec_from_file_location("cm", _h)
cm = importlib.util.module_from_spec(_s); _s.loader.exec_module(cm)

TAB, NL = "\t", "\n"
import re
NG, TH = 3, 0.35           # 🔴 어절 3-그램 · 자카드 문턱 (원문으로 잰다 — norm 은 공백을 지운다)


def shingles(s):
    w = re.findall(r"[가-힣]{2,}|[A-Za-z]{2,}|\d+", s.lower())
    return {tuple(w[i:i + NG]) for i in range(len(w) - NG + 1)}


def main():
    db = [l.rstrip("\n").split("\t") for l in
          io.open(os.path.join(cm.OUT, "📇발화 DB.tsv"), encoding="utf-8") if l.strip()][1:]
    qt = [l.rstrip("\n").split("\t") for l in
          io.open(os.path.join(cm.OUT, "📇인용 대응표.tsv"), encoding="utf-8") if l.strip()][1:]
    cited = {r[3] for r in qt if len(r) > 3 and r[3]}

    all_me = [r for r in db if r[4] == "화자"]
    # 🔴 집필 세션(윌슨)은 뺀다 — 지시·붙여넣기가 섞여 같은 자로 못 잰다 <2026-08-28 저자 결정>
    me = [r for r in all_me if r[6] != "윌슨"]
    skipped = len(all_me) - len(me)
    out = [r for r in me if r[0] not in cited]

    # 전문을 불러 정규화한다 — 첫머리 90자로는 되풀이를 못 가른다
    turns = {}
    for it in cm.load():
        for k, (who, txt) in enumerate(it["turns"], start=1):
            turns["%s-T%03d" % (it["sid"], k)] = txt
    body = {r[0]: cm.norm(turns.get(r[0], "")) for r in out}   # 정확 중복용 — 서식·공백 지운 것
    raw = {r[0]: turns.get(r[0], "") for r in out}             # 되풀이용 — 🔴 원문

    # ① 정확 중복 — 브랜치 쌍둥이가 여기 걸린다
    exact = collections.defaultdict(list)
    for r in out:
        exact[body[r[0]]].append(r[0])
    rep_of, kind = {}, {}
    for txt, ids in exact.items():
        ids.sort()
        for i in ids[1:]:
            rep_of[i], kind[i] = ids[0], "쌍둥이"

    # ② 되풀이 — 남은 것끼리 글자 10-그램 자카드
    left = [r for r in out if r[0] not in rep_of]
    sh = {r[0]: shingles(raw[r[0]]) for r in left}
    sh = {k: v for k, v in sh.items() if len(v) >= 20}
    inv = collections.defaultdict(list)
    for tid, s in sh.items():
        for g in s:
            inv[g].append(tid)
    for tid in sorted(sh, key=lambda t: -len(sh[t])):
        if tid in rep_of:
            continue
        cand = collections.Counter()
        for g in sh[tid]:
            for o in inv[g]:
                if o != tid:
                    cand[o] += 1
        for o, _ in cand.most_common(40):
            if o in rep_of or o == tid:
                continue
            a, b = sh[tid], sh[o]
            if len(a & b) / len(a | b) >= TH:
                rep_of[o], kind[o] = tid, "되풀이"

    rows = []
    for r in out:
        tid = r[0]
        rows.append([tid, r[1], r[5], r[7],
                     kind.get(tid, ""), rep_of.get(tid, ""),
                     "" if tid in rep_of else "⭐", r[8]])
    rows.sort(key=lambda x: (x[2], x[0]))
    io.open(os.path.join(cm.OUT, "📇미인용 발화.tsv"), "w", encoding="utf-8").write(
        TAB.join(["턴ID", "세션", "날짜", "글자", "묶임", "대표", "남는것", "첫머리"]) + NL
        + NL.join(TAB.join(x) for x in rows))

    tw = sum(1 for t in kind.values() if t == "쌍둥이")
    rp = sum(1 for t in kind.values() if t == "되풀이")
    print("✅ 화자 발화 %d · 인용됨 %d · 미인용 %d" % (len(me), len(me) - len(out), len(out)))
    print("   🔴 뺀 것 — 집필 세션(윌슨) 화자 턴 %d" % skipped)
    print("   ① 브랜치 쌍둥이 %d  ② 되풀이 %d" % (tw, rp))
    print("   ⭐ 남는 것 %d" % (len(out) - tw - rp))
    print()
    print("   🔴 이 도구가 못 보는 것")
    print("     · 「복수」 판정 %d행은 어느 턴인지 몰라 후보를 전부 인용으로 쳤다 — 미인용은 이보다 많다"
          % sum(1 for r in qt if len(r) > 6 and r[6] == "복수"))
    print("     · 어절 3-그램 20개 미만 %d건은 되풀이 판정에서 뺐다 — 짧아서 못 잰다"
          % (len(out) - len(sh) - tw))
    print("     · 🔴 개념 되풀이는 못 잡는다.  최대 유사도 중앙값이 0.006 이다 —")
    print("       저자가 세션마다 다시 설명한 것은 **낱말이 달라** 지문으로 안 걸린다.")
    print("       걸리는 것은 붙여넣기 수준의 되풀이뿐이다.")


if __name__ == "__main__":
    main()
