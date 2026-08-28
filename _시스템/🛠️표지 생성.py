r"""AI Thinking 표지 — 밝은 판
   python "_시스템/🛠️표지 생성.py"
   → 📕판본/cover.jpg

   그림은 이 책의 논지 그대로다.
   회색 점들이 종 모양으로 모인 것이 '평균'이고,
   그 바깥에 홀로 선 앰버 점 하나가 '편향'이다.
   점 하나가 분포 쪽으로 날아가고, 닿은 자리의 점들이 물든다 — 평균이 움직인 흔적.
"""
import os, math, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1600, 2400

PAPER   = (247, 245, 239)      # 따뜻한 종이
PAPER2  = (236, 232, 222)      # 아래쪽 살짝 어둡게
DOT     = (176, 179, 188)      # 평범한 점
DOT_MID = (150, 154, 165)      # 가운데 쪽
AMBER   = (214, 138, 20)       # 편향
AMBER_L = (240, 190, 110)      # 물든 점
INK     = (30, 32, 40)
GRAY    = (122, 126, 138)
RULE    = (206, 200, 188)

F = r"C:\Windows\Fonts"
def font(name, size):
    p = os.path.join(F, name)
    return ImageFont.truetype(p, size) if os.path.exists(p) else ImageFont.load_default(size)

bold, reg, light = "malgunbd.ttf", "malgun.ttf", "malgunsl.ttf"

img = Image.new("RGB", (W, H), PAPER)
d = ImageDraw.Draw(img)

# ── 배경 ── 위가 밝고 아래로 아주 조금 가라앉는다
for y in range(H):
    t = (y / H) ** 1.6
    d.line([(0, y), (W, y)], fill=tuple(int(PAPER[i] + (PAPER2[i] - PAPER[i]) * t) for i in range(3)))

# ── 분포 ── 평균은 편향들이 상쇄되어 생긴다. 점 하나하나가 개인이다
CX, SIG = 640, 168
BASE, STEP, R = 1852, 26, 5.4
cols = []
for x in range(150, 1160, STEP):
    dens = math.exp(-((x - CX) ** 2) / (2 * SIG ** 2))
    cols.append((x, int(dens * 21)))

for x, n in cols:
    for k in range(n):
        y = BASE - k * STEP
        moved = abs(x - CX) < SIG * 0.45 and k >= n - 3 and n > 7   # 던진 것이 닿아 물든 자리
        if moved:
            c = AMBER_L
        elif abs(x - CX) < SIG * 0.85:
            c = DOT_MID
        else:
            c = DOT
        d.ellipse([x - R, y - R, x + R, y + R], fill=c)

d.line([(140, BASE + 48), (1460, BASE + 48)], fill=RULE, width=3)

# ── 벗어난 점 하나 ── 편향. 여기서 던진다
OX, OY = 1318, 1268
glow = Image.new("L", (W, H), 0)
ImageDraw.Draw(glow).ellipse([OX - 62, OY - 62, OX + 62, OY + 62], fill=255)
glow = glow.filter(ImageFilter.GaussianBlur(34))
img = Image.composite(Image.new("RGB", (W, H), (250, 226, 186)), img, glow.point(lambda v: int(v * 0.55)))
d = ImageDraw.Draw(img)
d.ellipse([OX - 15, OY - 15, OX + 15, OY + 15], fill=AMBER)

# ── 궤적 ── 편향에서 평균으로
TX, TY = CX + 44, BASE - 19 * STEP
for i in range(52):
    t = i / 51
    ax = OX + (TX - OX) * t
    ay = OY + (TY - OY) * t - math.sin(t * math.pi) * 182
    if i % 2:
        continue
    rr = 5.4 - 2.7 * t
    col = tuple(int(AMBER[j] + (AMBER_L[j] - AMBER[j]) * (t ** 1.1)) for j in range(3))
    d.ellipse([ax - rr, ay - rr, ax + rr, ay + rr], fill=col)

# ── 글자 ──
f_ai   = font(bold, 172)
f_sub  = font(reg, 78)
f_line = font(light, 42)
f_name = font(reg, 48)
f_org  = font(light, 33)

def center(text, f, y, fill, spacing=0):
    if spacing:
        ws = [d.textlength(c, font=f) for c in text]
        x = (W - (sum(ws) + spacing * (len(text) - 1))) / 2
        for c, w in zip(text, ws):
            d.text((x, y), c, font=f, fill=fill); x += w + spacing
    else:
        d.text(((W - d.textlength(text, font=f)) / 2, y), text, font=f, fill=fill)

center("AI THINKING", f_ai, 292, INK, spacing=11)
center("생각 던지기", f_sub, 512, AMBER)

d.line([(W / 2 - 62, 672), (W / 2 + 62, 672)], fill=RULE, width=3)

center("인간의 편향을", f_line, 752, GRAY)
center("AI의 평균에 던진다", f_line, 820, GRAY)

center("유여름", f_name, 2108, INK)
center("KIGA lab", f_org, 2188, GRAY)

out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "📕판본")
os.makedirs(out, exist_ok=True)
img.save(os.path.join(out, "cover.jpg"), quality=95, optimize=True)
print(f"표지 생성 완료 · {W}×{H} · {out}")
