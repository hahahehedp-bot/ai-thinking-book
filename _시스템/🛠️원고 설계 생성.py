# -*- coding: utf-8 -*-
r"""ATMS 에서 「사람이 보는」 원고 설계도를 만든다.

   python "_시스템/🛠️원고 설계 생성.py"
   → 📗v2/🧭원고 설계.md

   🔴 왜 있는가 — 2026-08-30.
      배치는 ATMS 의 `배치:` 블록이 정본이다.  그런데 그건 기계가 읽는 꼴이라
      저자가 「보면서 상의할」 수 없다.  ⭐ 정본은 하나로 두고 읽는 판을 따로 낸다.

   ⚠️ <!--생성 시작--> ~ <!--생성 끝--> 사이만 갈아 끼운다.  산문은 그대로 둔다.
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
NLX = chr(10)
QQ = chr(34)


def parse(path):
    t = io.open(path, encoding="utf-8").read()
    y = t[t.index("```yaml") + 7:]
    y = y[:y.index("```")]
    y = re.sub(r"[ \t]+#[^\n]*", "", y)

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
        N[nid] = dict(s=g("문장").strip('"'), who=g("화자"), st=g("강도"),
                      ver=g("판") or "v1",
                      ev=sorted(set(re.findall(r"S\d{3}-T\d{3}", blk))))
    PL = []
    if "배치:" in y:
        ps = y[y.index("배치:"):]
        if "금지:" in ps:
            ps = ps[:ps.index("금지:")]
        for b in re.split(r"\n  - ", ps)[1:]:
            d = {}
            for line in ("  - " + b).split("\n"):
                m = re.match(r"\s+-?\s*([가-힣A-Za-z_]+):\s*(.*)$", line)
                if m:
                    d.setdefault(m.group(1), m.group(2).strip().strip('"'))
            if d.get("장"):
                PL.append(d)
    BU = {}
    if "부정의:" in y:
        bs = y[y.index("부정의:"):]
        for h in ("배치:", "# ── 배치"):
            if h in bs:
                bs = bs[:bs.index(h)]
        for b in re.split(r"\n  - ", bs)[1:]:
            d = {}
            for line in ("  - " + b).split(NLX):
                m = re.match(r"\s+-?\s*([가-힣A-Za-z_]+):\s*(.*)$", line)
                if m:
                    d.setdefault(m.group(1), m.group(2).strip().strip(QQ))
            if d.get("부"):
                BU[d["부"]] = d
    q = re.search(r'^핵심물음: *"?([^"\n]*)"?', y, re.M)
    return N, PL, (q.group(1).strip() if q else ""), BU


def main():
    ap = [p for p in glob.glob(os.path.join(SRC, "*", "*.md"))
          if os.path.basename(p) == "🧭논지 ATMS.md"]
    # 🔴 「ATMS 가 이름에 들었으면 지도」로 찾다가 정본 `80_ATMS JTMS 의미.md` 를 물었다
    #    2026-08-31.  ⚠️ 새 파일이 도구가 보는 것을 바꾼다 — 이름을 못 박는다
    if not ap:
        print("ATMS 를 못 찾았다")
        return 2
    N, PL, Q, BU = parse(ap[0])
    out = os.path.join(os.path.dirname(ap[0]), "🧭원고 설계.md")

    L = [BEG, "",
         "> ⚠️ **이 표들은 생성물이다.** `_시스템/🛠️원고 설계 생성.py` 가 `🧭논지 ATMS.md` 에서 만든다 — **손으로 고치지 않는다.**",
         "> 🔴 **배치의 정본은 ATMS 의 `배치:` 블록이다.** 여기는 **읽는 판**이다.", "",
         "## 이 책이 묻는 것", "",
         "> # **%s**" % Q, ""]

    parts = collections.OrderedDict()
    for c in PL:
        parts.setdefault(c.get("부", "?"), []).append(c)

    if BU:
        L += ["## 부 — 무엇을 묻고 누가 주체인가 <sub>S097</sub>", "",
              "| 부 | 묻는 것 | 주체 | 일어나는 일 | 노드 |",
              "| :-- | :-- | :-- | :-- | --: |"]
        for part, cs in parts.items():
            d = BU.get(part, {})
            n = sum(len(LST(c.get("노드", ""))) for c in cs)
            L.append("| **%s** | %s | %s | %s | %d |"
                     % (part.split("·")[-1].strip(), d.get("질문", "—"),
                        d.get("주체", "—"), d.get("현상", "—"), n))
        L += ["",
              "> ⭐ **평균에서 태어난 AI 가 인간의 편향을 만나 창발을 일으키고, 그 창발이 다시 인류의 평균을 이동시킨다.**",
              "> <sub>잼마 · `S097-T002` — 저자가 「와」로 받았다</sub>", ""]

    L += ["## 한눈에", "",
          "| 부 | 기 | 승 | 전 | 결 | 노드 |",
          "| :-- | :-- | :-- | :-- | :-- | --: |"]
    for part, cs in parts.items():
        row = {c.get("역할", ""): c for c in cs}
        n = sum(len(LST(c.get("노드", ""))) for c in cs)
        L.append("| **%s** | %s | %s | %s | %s | %d |"
                 % (part.split("·")[-1].strip(),
                    *[row.get(r, {}).get("제목", "—") for r in ("기", "승", "전", "결")], n))
    L.append("")

    for part, cs in parts.items():
        L += ["", "---", "", "## %s" % part, ""]
        for c in cs:
            ids = LST(c.get("노드", ""))
            core = [i for i in ids if N.get(i, {}).get("st") == "핵심"]
            ev = sorted(set(e for i in ids for e in N.get(i, {}).get("ev", [])))
            v2 = [i for i in ids if N.get(i, {}).get("ver") == "v2"]
            L += ["### %s장 · %s — %s" % (c["장"], c.get("역할", ""), c.get("제목", "")), ""]
            if c.get("요점"):
                L += ["> **%s**" % c["요점"], ""]
            main = LST(c.get("본문", ""))
            L += ["<sub>본문 %d · 받침 %d · 근거 턴 %d</sub>" % (len(main), len(ids) - len(main), len(ev)), ""]
            if main:
                L += ["**본문에 앉는 문장**", "", "| | |", "| :-- | :-- |"]
                for i in main:
                    d = N.get(i)
                    L.append("| **`%s`** | %s |" % (i, d["s"] if d else "🔴 **노드에 없다**"))
                L.append("")
            rest = [i for i in ids if i not in main]
            if rest:
                L += ["<details><summary>받치는 것 %d</summary>" % len(rest), "", "| | |", "| :-- | :-- |"]
                for i in rest:
                    d = N.get(i)
                    L.append("| %s`%s` | %s |"
                             % ("🔴 " if d and d["st"] == "핵심" else "", i,
                                d["s"] if d else "🔴 **노드에 없다**"))
                L += ["", "</details>", ""]

    # 눈에 걸리는 것
    warn = []
    for c in PL:
        ids = LST(c.get("노드", ""))
        core = [i for i in ids if N.get(i, {}).get("st") == "핵심"]
        main = LST(c.get("본문", ""))
        if not c.get("요점"):
            warn.append("🔴 %s장 「%s」 — **요점이 없다**" % (c["장"], c.get("제목", "")))
        if not main:
            warn.append("🔴 %s장 「%s」 — **본문에 앉을 것을 안 골랐다**" % (c["장"], c.get("제목", "")))
        else:
            # \U0001f534 \ubcf8\ubb38\uc740 \ub2e4\uc12f\uae4c\uc9c0\ub2e4.
            # \u2b50 \ub2e4\ub9cc \ud504\ub85c\ub85c\uadf8\uc640 \uc5d0\ud544\ub85c\uadf8\ub294 \uc5ec\uc12f — \uc5f4\uace0\u00b7\ub4a4\uc9d1\uace0\u00b7\ub2e4\uc2dc \ubb3b\uace0\u00b7\ubcf4\uc5ec\uc8fc\uace0\u00b7\uc57d\uc18d\ud574\uc57c \ud55c\ub2e4
            #    28_\ubd80\ub85d B \u00b7 B85
            cap = 6 if c.get("부", "").strip(chr(34)) in ("프롤로그", "에필로그") else 5
            if len(main) > cap:
                warn.append("🔴 %s장 「%s」 — 본문 **%d개**. 🔴 **%d을 넘기지 않는다**"
                            % (c["장"], c.get("제목", ""), len(main), cap))
        for x in main:
            if x not in ids:
                warn.append("🔴 %s장 — 본문 `%s` 가 그 장의 노드에 없다" % (c["장"], x))
        if c.get("역할") in ("전", "결") and len(core) == 0:
            warn.append("⚠️ %s장 「%s」 <%s> — **핵심 노드가 없다**" % (c["장"], c.get("제목", ""), c.get("역할")))
        if len(ids) <= 3:
            warn.append("⚠️ %s장 「%s」 — 노드 **%d개**. 받칠 것이 적다" % (c["장"], c.get("제목", ""), len(ids)))
    L += ["", "---", "", "## 🔴 눈에 걸리는 것", ""]
    L += ["- " + w for w in warn] if warn else ["**없다.**"]
    L += ["", END]
    block = "\n".join(L)

    if os.path.exists(out):
        old = io.open(out, encoding="utf-8").read()
        body = (old[:old.index(BEG)] + block + old[old.index(END) + len(END):]
                if BEG in old and END in old else old.rstrip() + "\n\n" + block + "\n")
    else:
        body = ("---\ntags:\n  - PKM/AIThinking/원고\n  - 지도노트\n  - 생성물\n  - v2\n"
                "aliases:\n  - v2 원고 설계\n  - 책의 뼈대\nmoc_order: 0.5\n판: v2\n"
                "status: 생성물\n---\n# 🧭원고 설계 — v2 의 뼈대\n\n"
                "> **보면서 상의하려고 만든 판이다.**\n\n" + block + "\n\n"
                "## 상의할 것\n\n⚠️ **여기는 사람이 쓴다.**\n")
    io.open(out, "w", encoding="utf-8", newline="").write(body)
    print("✅ %s" % os.path.basename(out))
    mains = sum(len(LST(c.get("본문", ""))) for c in PL)
    print("   🔴 본문에 앉는 문장 %d — 이것이 책이다" % mains)
    print("   부 %d · 장 %d · 배치된 노드 %d · 요점 %d"
          % (len(parts), len(PL), sum(len(LST(c.get("노드", ""))) for c in PL),
             sum(1 for c in PL if c.get("요점"))))
    for w in warn:
        print("   " + w)


if __name__ == "__main__":
    sys.exit(main())
