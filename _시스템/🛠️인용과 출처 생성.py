# -*- coding: utf-8 -*-
r"""ATMS 와 자료 문서에서 인용문과 출처를 모은다.

   python "_시스템/🛠️인용과 출처 생성.py"
   → 📗v2/📑인용과 출처.md

   🔴 왜 있는가 — 2026-08-31 저자.
      *「전문 자료에는 꼭 각주 등을 달고 부록에 출처와 내용을 넣었으면 좋겠다」*
      🔴 *「내가 부록이라고 했지만… 부록이 아니고 인용문일 것이다」*
      ⭐ **부록은 읽는 것이고 인용문은 찾아보는 것이다.**  실용서 뒤에 붙는 것은 미주다.
      ⭐ `V208` 의 연장이다 — **이름을 썼으면 검색할 손잡이를 줘야 한다.**

   ⚠️ 손으로 적지 않는다.  `W109` 가 그 사고였다 —
      지도 안에 목차를 두 벌로 적어 두었다가 두 번 낡았다.

   ⭐ 모으는 곳 넷
      ⓪ 자료 문서의  > 인용 블록      — 🔴 인용된 원문이 본체다
      ① ATMS 노드의  출처:      — 볼트 문서 · 장부
      ② 자료 문서의  ## 참고 자료 아래 링크
      ③ 자료 문서 본문에 박힌 마크다운 링크

   🔴 각주 번호는 원고를 쓸 때 붙는다.  여기서는 **출처 키**를 준다.
"""
import os, io, re, sys, glob, collections

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

NL = chr(10)
BEG, END = "<!--생성 시작-->", "<!--생성 끝-->"
SRC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LINK = re.compile(r"\[([^\]]{2,120})\]\((https?://[^)\s]+)\)")


def atms_sources(p):
    """노드의 출처: 필드 → {출처: [노드id…]}"""
    t = io.open(p, encoding="utf-8").read()
    y = t[t.index("```yaml") + 7:]
    y = y[:y.index("```")]
    seg = y[y.index("노드:"):y.index("# ── 부 정의")] if "# ── 부 정의" in y else y[y.index("노드:"):]
    out = collections.OrderedDict()
    for b in re.split(r"\n  - id: ", seg)[1:]:
        nid = b.split(NL)[0].strip()
        m = re.search(r'^    출처: *"?([^"\n]+)"?', "  - id: " + b, re.M)
        if m:
            out.setdefault(m.group(1).strip(), []).append(nid)
    return out


def doc_links(paths):
    """자료 문서의 마크다운 링크 → {(제목, URL): [파일…]}"""
    out = collections.OrderedDict()
    for p in paths:
        t = io.open(p, encoding="utf-8", errors="replace").read()
        for title, url in LINK.findall(t):
            title = re.sub(r"\s+", " ", title).strip()
            out.setdefault((title, url), set()).add(os.path.basename(p))
    return out


def doc_quotes(paths):
    """자료 문서의 > 인용 블록 → [(인용문, 출처표시, 파일)]"""
    out = []
    for p in paths:
        base = os.path.basename(p).replace("🗂️자료 - ", "").replace(".md", "")
        buf = []
        for line in io.open(p, encoding="utf-8", errors="replace").read().split(NL):
            if line.startswith(">"):
                s = line.lstrip("> ").strip()
                if s:
                    buf.append(s)
            elif buf:
                q = " ".join(buf)
                m = re.search(r"<sub>([^<]{2,80})</sub>\s*$", q)
                who = m.group(1).strip() if m else ""
                q = re.sub(r"<sub>[^<]*</sub>\s*$", "", q).strip()
                q = re.sub(r"\*\*", "", q).strip()
                MARK = (chr(0x1f534), chr(0x2b50), chr(0x26a0))
                # 🔴 인용문은 기자의 표시가 안 들어간다.  들어가면 문서 자기 설명이다
                dirty = any(m in q for m in MARK) or "`V" in q or "`W" in q or "`B" in q
                if len(q) >= 25 and not dirty:
                    out.append((q, who, base))
                buf = []
    return out


def main():
    ap = [p for p in glob.glob(os.path.join(SRC, "*", "*.md"))
          if os.path.basename(p) == "\U0001f9ed논지 ATMS.md"]
    if not ap:
        print("ATMS 를 못 찾았다")
        return 2
    A = atms_sources(ap[0])
    v2 = os.path.dirname(ap[0])
    docs = sorted(glob.glob(os.path.join(v2, "\U0001f5c2️자료 - *.md")))
    L = doc_links(docs)
    Q = doc_quotes(docs)
    out = os.path.join(v2, chr(0x1f4d1) + "인용과 출처.md")

    B = [BEG, "",
         "> ⚠️ **이 표들은 생성물이다.** `_시스템/🛠️출처 부록 생성.py` 가 만든다 — **손으로 고치지 않는다.**",
         "> 🔴 **모으는 곳 셋** — ATMS 노드의 `출처:` · 자료 문서의 링크 · 본문에 박힌 링크",
         "> ⭐ **각주 번호는 원고를 쓸 때 붙는다.** 여기서는 **키**를 준다 — 원고에서 `[^키]` 로 쓴다.", "",
         "## 인용문 <sub>%d</sub>" % len(Q), "",
         "🔴 **자료 문서에서 모은 것이다.** 원고에 앉힐 때 각주를 달고 여기를 가리킨다.", "",
         "| 키 | 인용 | 누가 |",
         "| :-- | :-- | :-- |"]
    for i, (q, who, base) in enumerate(Q, 1):
        B.append("| `q%02d` | %s | %s |" % (i, q[:200], who or ("<sub>%s</sub>" % base)))
    B += ["",
         "## 바깥 문헌 <sub>%d</sub>" % len(L), "",
         "| 키 | 무엇 | 어디에 쓰였나 |",
         "| :-- | :-- | :-- |"]
    seen, n = {}, 0
    for (title, url), files in L.items():
        n += 1
        key = "s%02d" % n
        seen[url] = key
        where = " · ".join(sorted(f.replace("🗂️자료 - ", "").replace(".md", "") for f in files))
        B.append("| `%s` | [%s](%s) | %s |" % (key, title, url, where))
    B.append("")

    B += ["## 볼트 안 근거 <sub>%d</sub>" % len(A), "",
          "🔴 **`형식: 문어` 가 붙은 것은 발화가 아니다** — 인용할 때 *「말했다」*가 아니라 *「썼다」*로 쓴다.", "",
          "| 어디 | 받치는 노드 |",
          "| :-- | :-- |"]
    for src, nodes in sorted(A.items()):
        B.append("| %s | %s |" % (src, " · ".join("`%s`" % x for x in nodes)))
    B += ["",
          "## 한눈에", "",
          "| | |", "| :-- | --: |",
          "| **인용문** | %d |" % len(Q),
          "| **바깥 문헌** | %d |" % len(L),
          "| **볼트 안 근거** | %d |" % len(A),
          "| **출처가 붙은 노드** | %d |" % sum(len(v) for v in A.values()),
          "", END]
    block = NL.join(B)

    if os.path.exists(out):
        old = io.open(out, encoding="utf-8").read()
        body = (old[:old.index(BEG)] + block + old[old.index(END) + len(END):]
                if BEG in old and END in old else old.rstrip() + NL + NL + block + NL)
    else:
        body = ("---" + NL + "tags:" + NL + "  - PKM/AIThinking/원고" + NL +
                "  - 생성물" + NL + "  - v2" + NL +
                "aliases:" + NL + "  - v2 인용과 출처" + NL + "  - 각주와 출처" + NL +
                "판: v2" + NL + "status: 생성물" + NL + "date: 2026-08-31" + NL + "---" + NL +
                "# 📑인용과 출처" + NL + NL +
                "> **전문 자료에는 각주를 달고 여기에 인용문과 출처를 모은다** <sub>2026-08-31 저자</sub>" + NL +
                ">" + NL +
                "> 🔴 **부록이 아니라 인용문이다** — 읽는 것이 아니라 **찾아보는 것**이다." + NL +
                ">" + NL +
                "> ⭐ **`V208`** — *「이름이 어렵게 하지 않는다. 어려운 설명이 어렵게 할 뿐이다」*" + NL +
                "> 🔴 **이름을 썼으면 검색할 손잡이를 줘야 한다.**" + NL + NL +
                block + NL + NL +
                "## 쓰는 법" + NL + NL +
                "⚠️ **여기는 사람이 쓴다.**" + NL)
    io.open(out, "w", encoding="utf-8", newline="").write(body)
    print("✅ %s" % os.path.basename(out))
    print("   인용문 %d · 바깥 문헌 %d · 볼트 안 근거 %d"
          % (len(Q), len(L), len(A)))
    if not docs:
        print("   ⚠️ 자료 문서가 없다 — 🗂️자료 - *.md")


if __name__ == "__main__":
    sys.exit(main())
