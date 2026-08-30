# -*- coding: utf-8 -*-
r"""폴더마다 세션 색인의 「표」를 만든다.  산문은 건드리지 않는다.

   python "_시스템/🛠️세션 색인 생성.py"

   🔴 규칙 4 — 표는 생성하고, 산문에는 수치를 적지 않는다.
      2026-08-30 실측: 색인의 「53·74·68」·「12건 DOM」이 전부 산문에 박힌 수치였다.
      표는 돌리면 다시 나오므로 안 낡는다.

   ⚠️ <!--생성 시작--> ~ <!--생성 끝--> 사이만 갈아 끼운다.  그 밖은 그대로 둔다.
"""
import os, io, re, sys, glob, collections, importlib.util

_h = os.path.join(os.path.dirname(os.path.abspath(__file__)), "🛠️발화 공통.py")
_s = importlib.util.spec_from_file_location("cm", _h)
cm = importlib.util.module_from_spec(_s); _s.loader.exec_module(cm)

BEG, END = "<!--생성 시작-->", "<!--생성 끝-->"
FM = re.compile(r"\A(\ufeff?---\r?\n.*?\r?\n---[ \t]*\r?\n)", re.S)
IDXPRE = ("\U0001F5FA", "\U0001F5C2")
EXC = '^excerpt: *"?\\[\\[([^\\]]+)\\]\\]"?'
UNR = '^  - ([0-9a-f]{8} \\u00b7 .+)$'
BACK = {}


def g(h, k):
    m = re.search(r"^" + k + r":\s*(.+)$", h, re.M)
    return m.group(1).strip().strip('"') if m else ""


def block(rows, plat, prod=(), unr=()):
    n = len(rows)
    days = sorted(r["date"] for r in rows if r["date"])
    out = [BEG, "",
           "> ⚠️ **아래 표는 생성물이다.** `_시스템/🛠️세션 색인 생성.py` 가 만든다 — **손으로 고치지 않는다.**",
           "> 🔴 **산문에 수치를 적지 않는다.** 수치는 표가 갖는다.", ""]
    out += ["## 한눈에", "",
            "| | |", "| :-- | --: |",
            "| **세션** | %d |" % n,
            "| **턴** | %d |" % sum(r["turns"] for r in rows),
            "| **글자** | %s |" % format(sum(r["chars"] for r in rows), ","),
            "| **기간** | %s ~ %s |" % (days[0] if days else "?", days[-1] if days else "?"), ""]

    for label, key in (("수집 방법별", "extraction"), ("소유 계정별", "owner"), ("분류별", "category")):
        c = collections.Counter(r[key] or "(없음)" for r in rows)
        out += ["## %s" % label, "", "| | 세션 | 턴 |", "| :-- | --: | --: |"]
        for k in sorted(c, key=lambda x: -c[x]):
            t = sum(r["turns"] for r in rows if (r[key] or "(없음)") == k)
            out.append("| **%s** | %d | %d |" % (k, c[k], t))
        out.append("")

    out += ["## 전체 목록", "",
            "| 세션 | 날짜 | 턴 | 글자 | 수집 | 계정 | 대화 |",
            "| :-- | :-- | --: | --: | :-- | :-- | :-- |"]
    for r in sorted(rows, key=lambda x: (x["date"], x["sid"])):
        out.append("| `%s` | %s | %d | %s | %s | %s | [[%s]] |"
                   % (r["sid"], r["date"], r["turns"], format(r["chars"], ","),
                      r["extraction"], r["owner"] or "—", r["name"]))
    if prod:
        out += ["", "## 이 폴더의 기자 산물", "",
                "> 🔴 **정본이 아니다** — 기자가 고른 발췌와 해설이다. 정본 검사와 발화 DB에서 뺀다.", "",
                "| 파일 | 전문은 어디에 |", "| :-- | :-- |"]
        for n, of in prod:
            out.append("| [[%s]] | %s |" % (n, ("[[%s]]" % BACK[n]) if n in BACK else "—"))
    if unr:
        out += ["", "## 번호를 안 받은 대화", "",
                "> ⚠️ **원본은 `4_Entry/제미나이 테이크아웃` 에 있다.** 지시문이거나 다른 프로젝트 소관이라 정본으로 안 들였다.", "",
                "| 대화 | 무엇 |", "| :-- | :-- |"]
        for line in unr:
            bits = [x.strip() for x in line.split("·")]
            out.append("| `%s` | %s |" % (bits[0], " · ".join(bits[1:])))
    out += ["", END]
    return "\n".join(out)


def main():
    items = {it["path"]: it for it in cm.load()}
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    made = 0
    for d in sorted(glob.glob(os.path.join(root, "\U0001F4DC*"))):
        if not os.path.isdir(d):
            continue
        dn = os.path.basename(d)
        plat = dn.split("-")[-1].strip()
        rows, skipped = [], []
        for p in sorted(glob.glob(os.path.join(d, "*.md"))):
            b = os.path.basename(p)
            if b.startswith(IDXPRE):
                continue
            raw = io.open(p, encoding="utf-8").read()
            h = FM.match(raw)
            h = h.group(1) if h else ""
            it = items.get(p)
            if not it:
                skipped.append(b)
                continue
            rows.append(dict(sid=it["sid"], name=b[:-3], date=it["date"],
                             turns=len(it["turns"]), chars=len(raw),
                             extraction=g(h, "extraction") or "?",
                             owner=g(h, "owner"), category=g(h, "category")))

        prod, unr = [], []
        for q in sorted(glob.glob(os.path.join(d, "*.md"))):
            bb = os.path.basename(q)
            if bb.startswith(IDXPRE):
                continue
            rr = io.open(q, encoding="utf-8").read()
            hh = FM.match(rr)
            hh = hh.group(1) if hh else ""
            mx = re.search(EXC, hh, re.M)
            if mx:
                BACK[mx.group(1)] = bb[:-3]
            if g(hh, "type") == "기자산물":
                mm = None
                prod.append((bb[:-3], ""))
            unr += re.findall(UNR, hh, re.M)
        cand = [p for p in glob.glob(os.path.join(d, "*.md"))
                if os.path.basename(p).startswith(IDXPRE)]
        ip = cand[0] if cand else os.path.join(d, "\U0001F5FA\uFE0F%s 색인.md" % dn[1:])
        old = io.open(ip, encoding="utf-8").read() if os.path.exists(ip) else ""
        new = block(rows, plat, prod, unr)

        if BEG in old and END in old:
            body = old[:old.index(BEG)] + new + old[old.index(END) + len(END):]
        elif old:
            m = FM.match(old)
            head = old[:m.end()] if m else ""
            rest = old[m.end():] if m else old
            # 첫 제목 줄은 살리고, 그 아래 산문은 「수집 경위」부터 보존한다
            cut = rest.find("\n## ")
            title = rest[:cut] if cut > 0 else rest
            prose = rest[cut:] if cut > 0 else ""
            body = head + title.rstrip() + "\n\n" + new + "\n" + prose
        else:
            body = ("---\ntags:\n  - PKM/AIThinking/지도노트\n  - 자료/세션\n"
                    "type: resource\naliases:\n  - %s 색인\nmoc_order: 0.26\n---\n"
                    "# \U0001F5FA\uFE0F%s 색인\n\n%s\n\n## 수집 경위\n\n"
                    "⚠️ **여기는 사람이 쓴다.** 🔴 **수치는 적지 않는다** — 위 표가 갖는다.\n"
                    % (plat, dn[1:], new))
        io.open(ip, "w", encoding="utf-8", newline="").write(body)
        made += 1
        print("✅ %-22s 세션 %3d · 턴 %5d   → %s" % (dn, len(rows), sum(r["turns"] for r in rows),
                                                    os.path.basename(ip)))
        for b in skipped:
            print("   ⚠️ 정본 표에서 뺌 — %s (기자 산물)" % b)
    print()
    cm.audit()


if __name__ == "__main__":
    sys.exit(main())
