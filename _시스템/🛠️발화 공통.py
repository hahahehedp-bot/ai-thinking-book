r"""세션 파일을 읽어 턴 목록으로 펴는 공통 모듈.

   🔴 세션 번호는 한 번 붙이면 바꾸지 않는다.  _색인/📇세션 번호.json 이 지킨다.
      원고·색인·장부가 이 번호로 서로를 가리키므로, 바뀌면 전부 깨진다.
"""
import os, sys, io, re, glob, json

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

SRC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(SRC, "_색인")
LOCK = os.path.join(OUT, "📇세션 번호.json")

# 🔴 규칙 3 — 건너뛴 것을 이름으로 찍는다.
#    볼트 규약 — 「도구를 만들면 그 도구가 못 보는 것부터 재다」
#    ⚠️ load() 를 부른 뒤 audit() 를 반드시 부른다.
SCAN = {"정본": 0, "읽음": 0, "건너뜀": [], "고아": []}

SPLIT = re.compile(r"^(?:#{2,4}\s*)?\*{0,2}(👤|🤖|\d+\.\s*저자)[^\n]*$", re.M)
# ⚠️ 정본 형식이 하나가 아니다 — 제미나이 01~06 은 「## NN. 저자」 꼴의 저자 발화 발췌본이다.
#    2026-08-26 이전에는 이 형식을 못 읽어 여섯 세션의 턴이 0으로 잡혔다.
FMPAT = re.compile(r"\A﻿?---\r?\n(.*?)\r?\n---[ \t]*\r?\n", re.S)


def head(raw):
    """프론트매터 블록만 잘라 준다.  파일마다 길이가 달라 글자 수로 자르면 안 된다."""
    m = FMPAT.match(raw)
    return m.group(1) if m else raw[:900]


def norm(s):
    """서식과 공백을 지운다.  지문 대조에 쓴다."""
    s = re.sub(r"<sub>.*?</sub>", "", s)
    s = re.sub(r"[*`~_>#\[\]]|\(…\)|…", "", s)
    return re.sub(r"\s+", "", s)


def load():
    lock = json.load(io.open(LOCK, encoding="utf-8")) if os.path.exists(LOCK) else {}
    items = []
    SCAN["정본"] = 0
    SCAN["건너뜀"] = []
    for p in sorted(glob.glob(os.path.join(SRC, "📜세션 - */*.md"))):
        base = os.path.basename(p)
        if base.startswith(("🗺", "🗂")):   # 색인은 정본이 아니다
            continue
        SCAN["정본"] += 1
        raw = io.open(p, encoding="utf-8").read()
        h = head(raw)

        def g(k):
            m = re.search(r"^" + k + r":\s*(.+)$", h, re.M)
            return m.group(1).strip() if m else ""

        if g("type") == "기자산물":
            # 🔴 정본 폴더에 섞인 기자 산물 — 발췌·해설이라 정본으로 세지 않는다
            SCAN["건너뜀"].append((base, "기자 산물"))
            continue
        cid = g("conversation_id")[:8]
        if not cid:
            # 🔴 예전에는 여기서 조용히 버렸다 — 그래서 「07_짧은 대화 묶음」이
            #    모든 생성물에서 빠졌는데 어느 출력도 그걸 말하지 않았다.
            SCAN["건너뜀"].append((base, "conversation_id 없음"))
            continue
        date = g("date")
        if not date:
            # ⭐ 날짜가 없으면 대화 ID에서 뽑는다 — 앞 8자가 16진수 유닉스 타임스탬프다
            try:
                import datetime
                date = datetime.datetime.utcfromtimestamp(int(cid, 16)).strftime("%Y-%m-%d")
            except Exception:
                date = ""
        items.append(dict(path=p, raw=raw, cid=cid, date=date, owner=g("owner"),
                          title=os.path.basename(p)[:-3],
                          plat=("Gemini" if "Gemini" in p else
                                "윌슨" if "윌슨" in p else "ChatGPT")))   # 🔴 윌슨(집필 세션)을 ChatGPT로 세던 버그 · 2026-08-26
    items.sort(key=lambda x: (x["date"], x["cid"]))     # 🔴 날짜순으로 번호를 준다
    nxt = max([int(v[1:]) for v in lock.values()], default=0)
    for it in items:
        if it["cid"] not in lock:
            nxt += 1
            lock[it["cid"]] = "S%03d" % nxt
        it["sid"] = lock[it["cid"]]
        parts = SPLIT.split(FMPAT.sub("", it["raw"], count=1))
        it["turns"] = [("화자" if ("👤" in parts[i] or "저자" in parts[i]) else "청자",
                        parts[i + 1].strip())
                       for i in range(1, len(parts) - 1, 2)]
    os.makedirs(OUT, exist_ok=True)
    json.dump(lock, io.open(LOCK, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    seen = {it["cid"] for it in items}
    # 🔴 묶음 — 한 파일에 여러 대화가 든 것.  프론트매터의 conversation_ids 로 편다.
    #    2026-08-30: 이걸 안 세어 「고아 번호」 셋을 잘못 보고했다.  검사기와 값이 달랐다.
    for p2 in sorted(glob.glob(os.path.join(SRC, "📜세션 - */*.md"))):
        h2 = head(io.open(p2, encoding="utf-8").read())
        if "conversation_ids:" in h2:
            seen |= set(re.findall(r"^  - ([0-9a-f]{8})\s*$", h2, re.M))
    SCAN["읽음"] = len(items)
    SCAN["고아"] = sorted((v, k) for k, v in lock.items() if k not in seen)
    return items


def audit(extra=None):
    """🔴 파일 수와 처리된 수를 대조해 찍는다 — 생성기는 끝에 반드시 이걸 부른다.

       ⚠️ 「건너뜀 0」이 안 찍힐는 도구는 자기가 못 본 것을 모른다.
    """
    print("📐 읽음 %d / 정본 %d · 건너뜀 %d"
          % (SCAN["읽음"], SCAN["정본"], len(SCAN["건너뜀"])))
    for name, why in SCAN["건너뜀"]:
        print("   %s %s — %s" % ("⚠️" if why == "기자 산물" else "🔴", name, why))
    if SCAN["고아"]:
        print("   🔴 번호만 있고 파일이 없다 %d — %s"
              % (len(SCAN["고아"]), " ".join(s for s, _ in SCAN["고아"])))
    for line in (extra or []):
        print("   🔴 %s" % line)


def flat(items):
    """(세션, 대화ID, 순번, 화자, 원문, 정규화) 목록"""
    out = []
    for it in items:
        for k, (who, txt) in enumerate(it["turns"], start=1):
            out.append((it["sid"], it["cid"], k, who, txt, norm(txt)))
    return out
