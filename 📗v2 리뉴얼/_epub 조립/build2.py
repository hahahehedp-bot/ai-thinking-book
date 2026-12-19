# book.md(build.py의 결과)를 받아: 근거와 출처를 책 끝으로 옮기고, 인용에 화자 표시를 단다 → book2.md
import re
L=open("book.md",encoding="utf-8").read().split("\n")
out=[];app=[];cur=None;chap=title=None;moved=[]
def close():
    global cur
    if cur is not None:
        while out and out[-1].strip()=="": out.pop()
        out.extend(["",f"[이 장의 근거와 출처는 책 끝에 모았다.](#src-{chap}){{.srclink}}",""])
        app.extend(cur+[""]); cur=None
for l in L:
    if l.startswith("# "):
        close()
        m=re.match(r"# (.*?) \{#([\w-]+)( \.part)?\}$",l); assert m,l
        title,chap=m.group(1),m.group(2); out.append(l); continue
    if l.strip()=="## 근거와 출처":
        assert cur is None,chap
        cur=[f"## {title} {{#src-{chap}}}",""]; moved.append(chap); continue
    if cur is not None:
        assert not l.startswith("## "),(chap,l); cur.append(l); continue
    if l.strip()=="## 용어 풀이": l="## 용어 풀이 {.glossary .unnumbered .unlisted}"
    out.append(l)
close()
txt="\n".join(out)
a="장 끝마다 「근거와 출처」 표를 두고,"; b="기자가 장마다 끝에 「근거와 출처」를 두고,"
assert txt.count(a)==1 and txt.count(b)==1
txt=txt.replace(a,"책 끝에 장별로 「근거와 출처」 표를 모으고,").replace(b,"기자가 책 끝에 장마다 「근거와 출처」를 두고,")
txt+="\n\n# 근거와 출처 {#sources}\n\n장마다 기자가 기댄 근거를 여기에 모았다. 본문의 각 장 끝에서 이곳으로 넘어올 수 있다.\n\n"+"\n".join(app)
L=txt.split("\n"); res=[]; i=0; ns=nl=no=0
while i<len(L):
    if L[i].startswith(">"):
        j=i
        while j<len(L) and L[j].startswith(">"): j+=1
        blk=L[i:j]
        _url={}
        def _un(m): _url[m.group(1)]=m.group(2); return "`"+m.group(1)+"`"
        blk=[re.sub(r"\[`(S\d+-T\d+)`\]\((\S+?)\)",_un,x) for x in blk]
        s="\n".join(blk)
        if "🗣️" in s or "<sub>잼마" in s:
            cls="listener"; nl+=1; blk=[x.replace("🗣️ ","").replace("🗣️","") for x in blk]
        elif re.search(r"<sub>`S\d+-T\d+",s): cls="speaker"; ns+=1
        else: cls=None; no+=1
        if cls:
            def _ref(m):
                t=m.group(1).replace("`","").strip()
                t=re.sub(r"^잼마\s*·\s*","",t)
                t=t.replace("&","&amp;").replace('"',"&quot;").replace("<","&lt;")
                k=re.search(r"S\d+-T\d+",t)
                u=_url.get(k.group(0)) if k else None
                if u: return f'<span class="ref"><a class="reflink" data-ref="{t}" href="{u}"></a></span>'
                return f'<span class="ref" data-ref="{t}"></span>'
            blk=[re.sub(r"<sub>([^<]*S\d+-T\d+[^<]*)</sub>",_ref,x) for x in blk]
        if cls:
            ci=[k for k,x in enumerate(blk) if x[1:].strip() and not x[1:].strip().startswith('<span class="ref"')]
            def _op(x):
                m=re.match(r"^(>\s*)",x); return x[:m.end()]+"\u201c"+x[m.end():]
            def _cl(x):
                m=re.search(r'\s*(<span class="ref".*)?$',x.rstrip()); 
                return x.rstrip()[:m.start()]+"\u201d"+x.rstrip()[m.start():]
            def _in(x): return x.replace("\u201c","\u2018").replace("\u201d","\u2019")
            blk=[_in(x) for x in blk]
            for n,k in enumerate(ci):
                if n==0 or not blk[k-1][1:].strip(): blk[k]=_op(blk[k])
            blk[ci[-1]]=_cl(blk[ci[-1]])
        res+= ([f"::: {cls}"]+blk+[":::"]) if cls else blk
        i=j
    else: res.append(L[i]); i+=1
open("book2.md","w",encoding="utf-8").write("\n".join(res))
print("moved",len(moved),"speaker",ns,"listener",nl,"other",no)
