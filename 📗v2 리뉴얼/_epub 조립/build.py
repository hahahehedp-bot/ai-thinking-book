import glob,re,os
S="/home/user/r6/"
files=sorted(glob.glob(S+"[0-9][0-9]_*.md"))
order=files
def cid(name):
    m=re.match(r"(\d+)장",name)
    if m: return "ch"+m.group(1)
    return {"프롤로그":"prologue","에필로그":"epilogue","일러두기":"notes","3부에 들어가며":"part3open","이 책이 만들어진 방식":"making","A4 한 장":"onepage"}.get(name)
out=[];lastpart=None;pn=0
for f in order:
    t=open(f,encoding="utf-8").read()
    fm=re.match(r"---\n(.*?)\n---\n",t,re.S)
    part=re.search(r"^part:\s*(.+)$",fm.group(1),re.M).group(1).strip()
    body=t[fm.end():]
    if re.match(r"\d부",part) and part!=lastpart:
        pn+=1; out.append(f"# {part} {{#part{pn} .part}}\n")
        pt=re.search(r'^부의 논지:\s*"(.+)"$',fm.group(1),re.M)
        if pt: out.append(f"::: {{.thesis .partthesis}}\n[핵심 논지]{{.tlabel}}\n\n{pt.group(1)}\n:::\n")
    lastpart=part
    h=re.search(r"^# (.+)$",body,re.M)
    key=h.group(1).split(" — ")[0].strip()
    if key=="책 끝에": key=h.group(1).split(" — ")[1].strip()
    body=body.replace(h.group(0),f"{h.group(0)} {{#{cid(key)}}}",1)
    def link(m):
        n=m.group(1); c=cid(n)
        return f"[{n}](#{c})" if c else n
    body=re.sub(r"\[\[([^\]|]+)\]\]",link,body)
    body=re.sub(r"^\*\*핵심 논지\*\* (.+)$",lambda m:f"::: thesis\n[핵심 논지]{{.tlabel}}\n\n{m.group(1)}\n:::",body,count=1,flags=re.M)
    out.append(body.strip()+"\n")
open("book.md","w",encoding="utf-8").write("\n\n".join(out))

# 저자 인용: 전체를 감싼 굵은 표시를 벗기고 안쪽 강조만 남긴다 (같은 기호는 겹쳐 쓸 수 없어서)
src=open("book.md",encoding="utf-8").read().split("\n")
kept=0;un=0
for i,l in enumerate(src):
    if not l.startswith("> **"): continue
    m=re.match(r"^> \*\*(.*)\*\*(\s*<sub>.*</sub>\s*)?$",l)
    if not m: un+=1; continue
    inner=m.group(1); k=inner.find("**")
    if k!=-1 and (k+2>=len(inner) or inner[k+2].isspace()): un+=1; continue
    src[i]="> "+inner+(m.group(2) or ""); kept+=1
open("book.md","w",encoding="utf-8").write("\n".join(src))
print("unwrapped",kept,"left",un)
