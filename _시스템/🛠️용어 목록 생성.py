# -*- coding: utf-8 -*-
r"""ATMS 에서 「읽을 수 있는」 가정·노드 목록을 만든다.

   python "_시스템/🛠️용어 목록 생성.py"
   → 📗v2/📇용어와 기호.md  의 <!--생성 시작--> ~ <!--생성 끝--> 사이

   🔴 왜 있는가 — 2026-08-30.
      가정 22 · 노드 95 가 id 로만 존재해서 저자가 「A6n 이 뭐냐」고 물었다.
      ⭐ 지도는 기계가 읽고, 이 목록은 사람이 읽는다.

   ⚠️ 산문은 건드리지 않는다. 표만 갈아 끼운다.
"""
import os, io, re, sys, glob, collections

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

BEG, END = "<!--생성 시작-->", "<!--생성 끝-->"
SRC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LST = lambda s: re.findall(r"[A-Za-z]\w*", s or "")


def parse(path):
    t = io.open(path, encoding="utf-8").read()
    y = t[t.index("```yaml") + 7:]
    y = y[:y.index("```")]
    y = re.sub(r"[ \t]+#[^\n]*", "", y)

    def flat(head, nxt):
        seg = y[y.index(head):]
        for h in nxt:
            if h in seg:
                seg = seg[:seg.index(h)]
        out = []
        for b in re.split(r"\n  - ", seg)[1:]:
            d = {}
            for line in ("  - " + b).split("\n"):
                m = re.match(r"\s+-?\s*([가-힣A-Za-z_]+):\s*(.*)$", line)
                if m:
                    d.setdefault(m.group(1), m.group(2).strip())
            out.append(d)
        return out

    A = collections.OrderedDict(
        (a["id"], a) for a in flat("가정:", ["나쁜집합:", "노드:", "배치:", "금지:"]) if a.get("id"))

    seg = y[y.index("노드:"):]
    for h in ("배치:", "금지:"):
        if h in seg:
            seg = seg[:seg.index(h)]
    N = collections.OrderedDict()
    for b in re.split(r"\n  - id: ", seg)[1:]:
        blk = "  - id: " + b
        nid = blk.split("id: ")[1].split("\n")[0].strip()
        top = blk[:blk.index("정당화:")] if "정당화:" in blk else blk
        g = lambda k: (re.search(r"^    " + k + r":\s*(.*)$", top, re.M) or [None, ""])[1].strip()
        asm = []
        for j in re.split(r"\n      - ", blk[blk.index("정당화:"):])[1:] if "정당화:" in blk else []:
            m = re.search(r"가정:\s*\[([^\]]*)\]", j)
            if m:
                asm.append(LST(m.group(1)))
        N[nid] = dict(s=g("문장").strip('"'), who=g("화자"), strength=g("강도"),
                      ver=g("판") or "v1", asm=asm)

    PL = {}
    if "배치:" in y:
        pseg = y[y.index("배치:"):]
        if "금지:" in pseg:
            pseg = pseg[:pseg.index("금지:")]
        for b in re.split(r"\n  - ", pseg)[1:]:
            d = {}
            for line in ("  - " + b).split("\n"):
                m = re.match(r"\s+-?\s*([가-힣A-Za-z_]+):\s*(.*)$", line)
                if m:
                    d.setdefault(m.group(1), m.group(2).strip())
            if d.get("장"):
                for x in LST(d.get("노드", "")):
                    PL[x] = (d["장"], d.get("역할", ""), d.get("제목", "").strip('"'))
    return A, N, PL


def main():
    ap = [p for p in glob.glob(os.path.join(SRC, "*", "*.md"))
          if os.path.basename(p) == "🧭논지 ATMS.md"]
    # 🔴 「ATMS 가 이름에 들었으면 지도」로 찾다가 정본 `80_ATMS JTMS 의미.md` 를 물었다
    #    2026-08-31.  ⚠️ 새 파일이 도구가 보는 것을 바꾼다 — 이름을 못 박는다
    if not ap:
        print("ATMS 를 못 찾았다")
        return 2
    A, N, PL = parse(ap[0])
    out = os.path.join(os.path.dirname(ap[0]), "📇용어와 기호.md")

    stand = collections.Counter()
    for n in N.values():
        for one in n["asm"]:
            for x in one:
                stand[x] += 1

    L = [BEG, "",
         "> ⚠️ **아래 표는 생성물이다.** `_시스템/🛠️용어 목록 생성.py` 가 `🧭논지 ATMS.md` 에서 만든다 — **손으로 고치지 않는다.**",
         "> ⭐ **지도는 기계가 읽고 이 목록은 사람이 읽는다.** 같은 것을 두 벌로 적지 않기 위해 생성한다.", "",
         "## 가정 — 짝으로 선다", "",
         "🔴 **`n` 이 붙은 것이 반대편이다.** 짝은 함께 참일 수 없다.", "",
         "| id | 가정 | 화자 | 쟁점 | 딛고 선 노드 |",
         "| :-- | :-- | :-- | :-- | --: |"]
    done = set()
    for aid, a in A.items():
        if aid in done:
            continue
        mate = a.get("짝", "")
        for x in (aid, mate):
            if x and x in A:
                done.add(x)
                L.append("| **`%s`** | %s | %s | %s | %d |"
                         % (x, A[x].get("문장", "").strip('"'), A[x].get("화자", "—"),
                            A[x].get("쟁점", "") or "—", stand.get(x, 0)))
        L.append("| | | | | |")
    while L and L[-1] == "| | | | | |":
        L.pop()

    L += ["", "## 노드 — 이 저작이 세우는 주장", "",
          "⭐ **`P##` 은 v1 의 기둥에서 이어받은 것, `V##` 는 v2 에서 새로 난 것이다.**", ""]
    for tag, title in (("v2", "v2 에서 새로 난 것"), ("v1", "v1 에서 이어받은 것")):
        rows = [(k, n) for k, n in N.items() if n["ver"] == tag]
        L += ["### %s <sub>%d</sub>" % (title, len(rows)), "",
              "| id | 주장 | 화자 | 딛고 선 가정 | 장 |",
              "| :-- | :-- | :-- | :-- | :-- |"]
        for k, n in rows:
            asm = " 또는 ".join("+".join(o) if o else "—" for o in n["asm"]) or "—"
            ch = PL.get(k)
            L.append("| %s`%s` | %s | %s | %s | %s |"
                     % ("🔴 " if n["strength"] == "핵심" else "", k, n["s"], n["who"] or "—",
                        asm, ("%s장 %s" % (ch[0], ch[1])) if ch else "—"))
        L.append("")

    L += ["## 한눈에", "",
          "| | |", "| :-- | --: |",
          "| **가정** | %d <sub>짝 %d쌍</sub> |" % (len(A), len(A) // 2),
          "| **노드** | %d <sub>v1 %d · v2 %d</sub> |"
          % (len(N), sum(1 for n in N.values() if n["ver"] == "v1"),
             sum(1 for n in N.values() if n["ver"] != "v1")),
          "| **핵심 노드** | %d |" % sum(1 for n in N.values() if n["strength"] == "핵심"),
          "| **어느 노드도 안 딛는 가정** | %d |" % sum(1 for a in A if not stand.get(a)),
          "", END]
    block = "\n".join(L)

    if os.path.exists(out):
        old = io.open(out, encoding="utf-8").read()
        if BEG in old and END in old:
            body = old[:old.index(BEG)] + block + old[old.index(END) + len(END):]
        else:
            body = old.rstrip() + "\n\n" + block + "\n"
    else:
        body = ("---\ntags:\n  - PKM/AIThinking/용어\n  - 생성물\n  - v2\n"
                "aliases:\n  - v2 용어와 기호\n  - 가정 목록\nmoc_order: 1\n판: v2\n"
                "status: 생성물\n---\n# 📇용어와 기호\n\n"
                "> **id 만 있고 읽을 수 있는 목록이 없어서 만들었다.**\n\n" + block + "\n")
    io.open(out, "w", encoding="utf-8", newline="").write(body)
    print("✅ %s" % os.path.basename(out))
    print("   가정 %d · 노드 %d · 배치된 노드 %d" % (len(A), len(N), len(PL)))
    empty = [a for a in A if not stand.get(a)]
    if empty:
        print("   🔴 어느 노드도 안 딛는 가정 %d — %s" % (len(empty), " ".join(empty)))


if __name__ == "__main__":
    sys.exit(main())
