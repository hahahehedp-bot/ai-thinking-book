# -*- coding: utf-8 -*-
r"""발화에 갈래 라벨을 붙인다.  한 발화가 여러 갈래에 걸릴 수 있다.

   🔴 왜 —  v2 는 공포·평균·편향·창발·문명·운명 여섯으로 짜는데
            `_발화/` 의 옛 갈래에는 「공포」와 「운명」이 아예 없다.
            그래서 그 둘이 가장 얇다.  <2026-08-31 실측 · 공포 27 · 운명 13>

   ⭐ 원본을 다시 쓰지 않는다.  라벨만 따로 붙인다.  저자 지시 2026-08-31 —
      「태그나 라벨 등의 형태로 관리하면 그게 색인에서 관리되면 어떤가」

   ⭐⭐ 라벨은 두 곳에서 온다
        확정  ATMS 의 노드가 그 턴을 근거로 삼고 그 노드가 어느 부에 배치됐는가
        후보  낱말 점수 — 판정이 아니라 읽을 순서다

   쓰기 —  python "🛠️발화 갈래 색인.py"
"""
import io, os, re, sys, glob, csv, collections

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ATMS = os.path.join(ROOT, "📗v2", "🧭논지 ATMS.md")
BAL = os.path.join(ROOT, "_발화")
OUT = os.path.join(ROOT, "_색인", "📇발화 갈래.tsv")
# ⭐ 하이쿠가 읽고 붙인 라벨이 있는 자리 — 없으면 그냥 건너뛴다
LAB = "C:/Users/summ1/AppData/Local/Temp/claude/G---------HAD/709a97d2-56fd-407c-8138-c83f903b7c76/scratchpad/labels"

# ⭐ 부 이름 → 갈래
BU = {"프롤로그": "공포", "제1부": "평균", "제2부": "편향",
      "제3부": "창발", "제4부": "문명", "에필로그": "운명"}

# 🔴 낱말은 판정이 아니라 정렬용이다.  가중치는 낱말이 그 갈래에만 쓰이는 정도다
KW = {
 # 🔴 저자는 「공포」라는 말을 거의 안 쓴다.  ASI · AGI · 엔트로피로 말한다  <2026-08-31 저자>
 "공포": [("ASI", 3), ("asi", 3), ("AGI", 3), ("agi", 3), ("초지능", 3), ("특이점", 3),
        ("엔트로피", 3), ("자의식", 3), ("지능 폭발", 3), ("자가 학습", 3), ("재귀", 2),
        ("일자리", 3), ("기본소득", 3), ("실직", 3), ("대체", 2), ("사라지", 2),
        ("공포", 2), ("두려", 2), ("불안", 2), ("생존", 2), ("위기", 1),
        ("배제", 2), ("먹여", 2), ("굶", 3), ("잉여", 3), ("노동", 1),
        ("종말", 2), ("디스토피아", 3), ("자동화", 2), ("로봇", 2), ("모델 붕괴", 2)],
 "평균": [("평균", 3), ("트랜스포머", 3), ("확률", 2), ("정렬", 2), ("그럴듯", 3),
        ("무난", 2), ("수렴", 2), ("통계", 2), ("학습 데이터", 2), ("모델 붕괴", 3),
        ("다음 말", 3), ("파라미터", 2), ("가중치", 2), ("흔한", 2)],
 "편향": [("편향", 3), ("치우", 2), ("독창", 2), ("주권", 2), ("다름", 2),
        ("나만", 2), ("삐뚤", 3), ("문제의식", 3), ("저항", 2), ("고유", 2),
        ("개똥", 3), ("호기심", 2), ("불편", 2)],
 "창발": [("창발", 3), ("던지", 3), ("모모", 3), ("김치찌개", 3), ("스케일링", 3),
        ("워즈니악", 3), ("왕복", 2), ("되묻", 2), ("컨텍스트", 2), ("프롬프트", 2),
        ("대화", 1), ("협업", 2), ("증폭", 2), ("실습", 2)],
 "문명": [("문명", 3), ("진보", 3), ("세종", 3), ("간디", 3), ("훈민정음", 3),
        ("역사", 2), ("집단", 2), ("교육", 1), ("전달", 2), ("시대", 1),
        ("인류", 2), ("루만", 2), ("커뮤니티", 2)],
 "운명": [("운명", 3), ("미래", 2), ("앞으로", 1), ("탐험", 3), ("개척", 3),
        ("남길", 2), ("남기고", 2), ("후손", 3), ("세대", 2), ("희망", 2),
        ("선택할", 2), ("어느 쪽", 2), ("구조선", 3), ("파이오니어", 3),
        ("신대륙", 3), ("천년", 3), ("백 년", 2), ("사상", 2), ("유산", 3),
        ("남는", 2), ("기억될", 3), ("가치를 극대화", 3)],
}
CUT = 5   # ⭐ 이 점수를 넘으면 후보로 올린다


def atms_labels():
    """턴ID → 확정 갈래들 · 노드들"""
    if not os.path.exists(ATMS):
        return {}, {}
    t = io.open(ATMS, encoding="utf-8").read()
    ev = {}
    for m in re.finditer(r"  - id: (\w+)\n(?:.*\n)*?        근거: \[(.*?)\]", t):
        for e in re.findall(r"S\d{3}-T\d{3}", m.group(2)):
            ev.setdefault(e, set()).add(m.group(1))
    i = t.index("# ── 배치")
    place, cur = {}, None
    for l in t[i:].split(chr(10)):
        m = re.match(r'  - 부: "(.*)"', l)
        if m:
            cur = m.group(1)
        m = re.match(r"    노드: \[(.*)\]", l)
        if m and cur:
            g = next((v for k, v in BU.items() if cur.startswith(k)), None)
            for x in m.group(1).split(", "):
                place.setdefault(x, set()).add(g)
    fixed, nodes = {}, {}
    for e, ns in ev.items():
        nodes[e] = sorted(ns)
        g = set()
        for n in ns:
            g |= place.get(n, set())
        fixed[e] = sorted(x for x in g if x)
    return fixed, nodes


def haiku():
    """하이쿠가 읽고 붙인 라벨.  낱말 점수는 정렬이고 이것은 읽고 낸 판정이다.
       🔴 다만 최종 판정은 아니다 — 사람이 읽고 노드로 올릴 때 확정된다"""
    out = {}
    for f in sorted(glob.glob(os.path.join(LAB, "c*.tsv"))):
        for l in io.open(f, encoding="utf-8"):
            p = l.rstrip(chr(10)).split(chr(9))
            if len(p) < 2 or not re.match(r"^S\d{3}-T\d{3}$", p[0]):
                continue
            g = [x for x in p[1].split(",") if x in KW]
            if g:
                out[p[0]] = (g, p[2] if len(p) > 2 else "")
    return out


def score(text):
    out = {}
    for g, ws in KW.items():
        s = sum(w * text.count(k) for k, w in ws)
        if s >= CUT:
            out[g] = s
    return out


def main():
    fixed, nodes = atms_labels()
    hk = haiku()
    turns = {}
    for f in sorted(glob.glob(os.path.join(BAL, "🗣️*.md"))):
        tid = None
        buf = []
        for l in io.open(f, encoding="utf-8"):
            m = re.search(r"\*\*`(S\d{3}-T\d{3})`\*\*", l)
            if m:
                if tid:
                    turns.setdefault(tid, set()).update(buf)
                tid, buf = m.group(1), []
            elif tid and l.startswith("> "):
                buf.append(l[2:].strip())
        if tid:
            turns.setdefault(tid, set()).update(buf)

    rows = []
    for tid in sorted(turns):
        txt = " ".join(turns[tid])
        sc = score(txt)
        fx = fixed.get(tid, [])
        cand = sorted([g for g in sc if g not in fx], key=lambda g: -sc[g])
        hg, hs = hk.get(tid, ([], ""))
        rows.append((tid, ",".join(fx), ",".join(hg), ",".join(cand),
                     max(sc.values()) if sc else 0, len(txt),
                     " ".join(nodes.get(tid, [])), hs or txt[:70]))
    rows.sort(key=lambda r: (-len(r[1]), -len(r[2]), -r[4]))
    with io.open(OUT, "w", encoding="utf-8", newline="") as fp:
        w = csv.writer(fp, delimiter="\t", lineterminator="\n")
        w.writerow(["턴ID", "확정갈래", "하이쿠갈래", "낱말후보", "점수", "글자", "노드", "요지"])
        w.writerows(rows)

    print("✅ 📇발화 갈래.tsv")
    print("   %-16s %d" % ("발화록의 턴", len(rows)))
    print("   %-16s %d" % ("확정 라벨이 붙은 턴", sum(1 for r in rows if r[1])))
    print("   %-16s %d" % ("후보만 붙은 턴", sum(1 for r in rows if not r[1] and r[2])))
    print("   🔴 %-14s %d" % ("아무 라벨도 없는 턴", sum(1 for r in rows if not r[1] and not r[2])))
    print()
    print("   %-16s %d" % ("하이쿠가 읽고 붙인 턴", sum(1 for r in rows if r[2])))
    print()
    print("   갈래별 — 확정 / 하이쿠 / 낱말후보")
    fc, hc, cc = collections.Counter(), collections.Counter(), collections.Counter()
    for r in rows:
        for g in filter(None, r[1].split(",")):
            fc[g] += 1
        for g in filter(None, r[2].split(",")):
            hc[g] += 1
        for g in filter(None, r[3].split(",")):
            cc[g] += 1
    for g in ["공포", "평균", "편향", "창발", "문명", "운명"]:
        print("   %-5s %5d / %5d / %5d" % (g, fc[g], hc[g], cc[g]))
    print()
    print("   ⭐ 겹치는 것 — 확정 갈래가 둘 이상인 턴 %d" % sum(1 for r in rows if "," in r[1]))


if __name__ == "__main__":
    main()
