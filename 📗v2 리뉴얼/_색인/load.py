import os,re,glob,json,io,sys
SRC="/home/claude/ai-thinking-book"
SPLIT=re.compile(r"^(?:#{2,4}\s*)?\*{0,2}(👤|🤖|\d+\.\s*저자)[^\n]*$",re.M)
FMPAT=re.compile(r"\A﻿?---\r?\n(.*?)\r?\n---[ \t]*\r?\n",re.S)
lock=json.load(open(SRC+"/_색인/📇세션 번호.json",encoding="utf-8"))
out=[];sess=[]
for p in sorted(glob.glob(SRC+"/📜세션 - */*.md")):
    base=os.path.basename(p)
    if base.startswith(("🗺","🗂")): continue
    raw=open(p,encoding="utf-8").read()
    m=FMPAT.match(raw); h=m.group(1) if m else raw[:900]
    g=lambda k:(re.search(r"^"+k+r":\s*(.+)$",h,re.M) or [None,""])[1].strip() if re.search(r"^"+k+r":\s*(.+)$",h,re.M) else ""
    if g("type")=="기자산물": continue
    cid=g("conversation_id")[:8]
    if not cid or cid not in lock: print("skip",base,cid); continue
    sid=lock[cid]; plat="Gemini" if "Gemini" in p else "윌슨" if "윌슨" in p else "ChatGPT"
    parts=SPLIT.split(FMPAT.sub("",raw,count=1))
    turns=[("화자" if ("👤" in parts[i] or "저자" in parts[i]) else "청자",parts[i+1].strip()) for i in range(1,len(parts)-1,2)]
    sess.append(dict(sid=sid,title=base[:-3],date=g("date"),plat=plat,n=len(turns),folder=os.path.basename(os.path.dirname(p))))
    for k,(w,t) in enumerate(turns,1): out.append(dict(id=f"{sid}-T{k:03d}",sid=sid,k=k,who=w,text=t))
json.dump(out,open("turns.json","w",encoding="utf-8"),ensure_ascii=False)
json.dump(sess,open("sess.json","w",encoding="utf-8"),ensure_ascii=False)
a=[t for t in out if t["who"]=="화자"]
print(len(sess),len(out),len(a),sum(len(t["text"]) for t in a))
