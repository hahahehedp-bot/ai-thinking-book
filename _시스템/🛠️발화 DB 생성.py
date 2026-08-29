r"""세션과 턴에 고유 번호를 붙여 DB로 만든다.

   python "_시스템/🛠️발화 DB 생성.py"
   → _색인/📇발화 DB.tsv    턴 하나에 한 줄
   → _색인/📇세션 목록.tsv  세션 하나에 한 줄
"""
import os, io, re, importlib.util

_h = os.path.join(os.path.dirname(os.path.abspath(__file__)), "🛠️발화 공통.py")
_s = importlib.util.spec_from_file_location("cm", _h)
cm = importlib.util.module_from_spec(_s)
_s.loader.exec_module(cm)

TAB = "\t"
NL = "\n"


def main():
    items = cm.load()
    rows, sess = [], []
    for it in items:
        me = sum(1 for w, _ in it["turns"] if w == "화자")
        for k, (who, txt) in enumerate(it["turns"], start=1):
            rows.append(["%s-T%03d" % (it["sid"], k), it["sid"], it["cid"], str(k), who,
                         it["date"], it["plat"], str(len(cm.norm(txt))),
                         re.sub(r"\s+", " ", re.sub(r"[*#>`]", "", txt))[:90]])
        sess.append([it["sid"], it["cid"], it["date"], it["plat"], it["title"],
                     str(len(it["turns"])), str(me), str(len(it["turns"]) - me), it["owner"]])

    io.open(os.path.join(cm.OUT, "📇발화 DB.tsv"), "w", encoding="utf-8").write(
        TAB.join(["턴ID", "세션", "대화ID", "순번", "화자", "날짜", "플랫폼", "글자", "첫머리"])
        + NL + NL.join(TAB.join(r) for r in rows))
    io.open(os.path.join(cm.OUT, "📇세션 목록.tsv"), "w", encoding="utf-8").write(
        TAB.join(["세션", "대화ID", "날짜", "플랫폼", "제목", "턴", "화자", "청자", "계정"])
        + NL + NL.join(TAB.join(s) for s in sess))

    print("✅ 세션 %d · 턴 %d" % (len(sess), len(rows)))
    print("   화자 %d · 청자 %d" % (sum(1 for r in rows if r[4] == "화자"),
                                    sum(1 for r in rows if r[4] == "청자")))
    print("   날짜 있는 세션 %d / %d" % (sum(1 for s in sess if s[2]), len(sess)))
    cm.audit([] if all(s[5] != "0" for s in sess)
             else ["턴 0으로 읽힌 세션 — "
                   + " ".join(s[0] for s in sess if s[5] == "0")])


if __name__ == "__main__":
    main()
