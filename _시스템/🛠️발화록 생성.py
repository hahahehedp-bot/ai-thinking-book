# -*- coding: utf-8 -*-
r"""정본에서 저자 발화록(_발화/)을 다시 만든다.

   python "_시스템/🛠️발화록 생성.py"

   🔴 2026-08-30 신설.  옛 _발화 는 손으로 만든 선별본이라 낡아 있었다 —
      정본의 화자 발화 2,007 중 1,111 만 실려 있었고 제미나이는 하나도 없었다.
      그런데 머리에는 「추출」이라 적혀 있어 전수로 읽혔다.

   ⭐ 분류는 두 층이다.
      ⭐ 사람이 둔 자리 — 옛 _발화 의 배치를 그대로 잇는다
      ⚙️ 기자가 매긴 자리 — 지문으로 고른 것.  🔴 반드시 눈에 보이게 표시한다

   ⚠️ 이 도구는 「어느 주제인가」를 판정하지 못한다.  낱말 빈도로 고를 뿐이다.
"""
import os, io, re, sys, glob, json, math, collections, importlib.util

_h = os.path.join(os.path.dirname(os.path.abspath(__file__)), "🛠️발화 공통.py")
_s = importlib.util.spec_from_file_location("cm", _h)
cm = importlib.util.module_from_spec(_s); _s.loader.exec_module(cm)

OUT = os.path.join(cm.SRC, "_발화")
FM = re.compile(r"\A\ufeff?---\r?\n(.*?)\r?\n---[ \t]*\r?\n", re.S)
TOPIC = ["편향", "창발", "맥락", "효과", "도구", "생각던지기", "AI본질", "사상", "기타"]
PROJ = "생각던지기 프로젝트"
WORK = "원고 작업 세션"
WORD = re.compile(r"[가-힣]{2,}|[A-Za-z]{3,}")


def words(s):
    return [w for w in WORD.findall(s)]


def main():
    items = cm.load()
    meta = {}
    for it in items:
        m = FM.match(it["raw"]); h = m.group(1) if m else ""
        pm = re.search(r"^project:\s*(.+)$", h, re.M)
        meta[it["sid"]] = dict(project=(pm.group(1).strip() if pm else ""),
                               plat=it["plat"], date=it["date"], title=it["title"])

    turns = []
    for it in items:
        for k, (who, txt) in enumerate(it["turns"], start=1):
            if who == "화자":
                # 🔴 정본의 턴 사이 구분선이 발화 꼬리에 붙어 온다.  털어낸다.
                ls = txt.strip().split(chr(10))
                while ls and (not ls[-1].strip() or set(ls[-1].strip()) <= set("-— ")):
                    ls.pop()
                body = chr(10).join(ls).strip()
                turns.append(dict(sid=it["sid"], tid="%s-T%03d" % (it["sid"], k),
                                  raw=body, norm=cm.norm(body)))

    # ── 사람이 정한 배치를 읽는다 ──
    # 🔴 옛 _발화 파일이 아니라 얼려 둔 지도를 읽는다.
    #    출력 폴더를 입력으로 삼으면 한 번 돌린 뒤 근거가 사라진다 — 2026-08-30에 실제로 겪었다.
    MAP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "🗂️발화 주제 배치.tsv")
    place = {}
    if os.path.exists(MAP):
        for ln in io.open(MAP, encoding="utf-8"):
            a = ln.rstrip(chr(10)).split(chr(9))
            if len(a) == 2 and a[0] != "턴ID":
                place[a[0]] = [x for x in a[1].split(",") if x in TOPIC]
    old = len(place)

    def old_of(tid):
        return place.get(tid, [])

    # ── 주제별 낱말 프로파일 (옛 배치에서 배운다) ──
    tf = {t: collections.Counter() for t in TOPIC}
    df = collections.Counter()
    for t in turns:
        ws = words(t["raw"])
        for o in old_of(t["tid"]):
            tf[o].update(ws)
        if old_of(t["tid"]):
            df.update(set(ws))
    tot = {t: sum(tf[t].values()) or 1 for t in TOPIC}
    grand = sum(tot.values())
    score_w = {}
    for t in TOPIC:
        if t == "기타":
            continue
        for w, n in tf[t].items():
            if n < 3 or df[w] < 3:
                continue
            p_t = n / tot[t]
            p_o = (sum(tf[u][w] for u in TOPIC if u != t) + 1) / (grand - tot[t] + 1)
            lo = math.log(p_t / p_o)
            if lo > 0.7:
                score_w.setdefault(w, {})[t] = lo

    def guess(txt):
        sc = collections.Counter()
        for w in words(txt):
            for t, v in score_w.get(w, {}).items():
                sc[t] += v
        if not sc:
            return "기타", 0.0
        t, v = sc.most_common(1)[0]
        return (t, v) if v >= 6 else ("기타", v)

    # ── 배정 ──
    buckets = collections.defaultdict(list)
    stat = collections.Counter()
    seen = set()
    for t in turns:
        m = meta[t["sid"]]
        if m["plat"] == "윌슨":
            f, mark = WORK, "⭐"
        elif m["project"] == "생각 던지기":
            f, mark = PROJ, "⭐"
        else:
            o = old_of(t["tid"])
            if o:
                for f in o:
                    buckets[f].append((t, "⭐"))
                stat["⭐"] += 1; seen.add(t["tid"]); continue
            f, _v = guess(t["raw"]); mark = "⚙️"
        buckets[f].append((t, mark))
        stat[mark] += 1; seen.add(t["tid"])

    # ── 쓴다 ──
    os.makedirs(OUT, exist_ok=True)
    written = 0
    for f in TOPIC + [PROJ, WORK]:
        rows = buckets.get(f, [])
        by = collections.defaultdict(list)
        for t, mk in rows:
            by[t["sid"]].append((t, mk))
        star = sum(1 for _, mk in rows if mk == "⭐")
        chars = sum(len(t["raw"]) for t, _ in rows)
        L = ["---", "tags:", "  - 자료/발화/AIThinking", "  - 생성물",
             "aliases:", "  - %s 발화 모음" % f, "status: 생성물", "---",
             "# 🗣️%s — 저자 발화 모음" % f, "",
             "> ⚠️ **생성물이다.** `_시스템/🛠️발화록 생성.py` 가 정본에서 만든다 — **손으로 고치지 않는다.**",
             "> 🔴 **표시** — ⭐ **사람이 둔 자리** · ⚙️ **기자가 낱말 빈도로 매긴 자리**<sub>판정이 아니다</sub>",
             ("> ⚠️ **여기의 ⚙️ 는 「기타로 판정한 것」이 아니라 「어느 주제인지 못 고른 것」이다.**"
              if f == "기타" else
              "> ⭐ **한 발화가 여러 주제에 겹쳐 실릴 수 있다** — 옛 판의 배치를 그대로 잇는다"),
             "> ⭐ **모든 발화에 턴ID가 붙는다** — `_색인/📇발화 DB.tsv` · 정본 `📜세션 - */` 로 곧장 간다", "",
             "| | |", "| :-- | --: |",
             "| **발화** | %s |" % format(len(rows), ","),
             "| **글자** | %s |" % format(chars, ","),
             "| **세션** | %d |" % len(by),
             "| ⭐ 사람이 둔 것 | %d |" % star,
             "| ⚙️ 기자가 매긴 것 | %d |" % (len(rows) - star), ""]
        for sid in sorted(by, key=lambda s: (meta[s]["date"], s)):
            m = meta[sid]
            L += ["", "## `%s` %s <sub>%s · %s</sub>" % (sid, m["title"], m["plat"], m["date"]), ""]
            for t, mk in by[sid]:
                body = "\n".join("> " + ln if ln.strip() else ">"
                                 for ln in t["raw"].split("\n"))
                L += ["%s **`%s`**" % (mk, t["tid"]), "", body, ""]
        L += ["", "## 참고 자료", "",
              "- 정본 — `📜세션 - ChatGPT/` · `📜세션 - Gemini/` · `📜세션 - 윌슨/`",
              "- 턴 색인 — `_색인/📇발화 DB.tsv`",
              "- 규격 — `_시스템/📐세션 색인 표준.md`"]
        io.open(os.path.join(OUT, "🗣️%s.md" % f), "w", encoding="utf-8", newline="").write("\n".join(L))
        written += 1
        print("✅ %-22s 발화 %4d (⭐%4d · ⚙️%4d) · %s자"
              % (f, len(rows), star, len(rows) - star, format(chars, ",")))

    print()
    print("📐 정본 화자 발화 %d / 실은 것 %d · 🔴 빠뜨린 것 %d"
          % (len(turns), len(seen), len(turns) - len(seen)))
    print("   겹쳐 실은 것까지 세면 %d 자리" % sum(len(v) for v in buckets.values()))
    print("   ⭐ 사람이 둔 것 %d · ⚙️ 기자가 매긴 것 %d" % (stat["⭐"], stat["⚙️"]))
    print("   파일 %d · 사람이 정한 배치 %d 턴을 `🗂️발화 주제 배치.tsv` 에서 읽었다" % (written, old))
    cm.audit()


if __name__ == "__main__":
    sys.exit(main())
