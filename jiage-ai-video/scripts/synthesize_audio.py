"""Rebuild bundled 48 kHz WAVs using Python's standard library. No sample input."""
import argparse
from array import array
import html
import json
from math import exp, pi, sin, sqrt
from pathlib import Path
from random import Random
import sys
import wave

SR = 48000
TAU = 2 * pi

SFX = [
    ("pop-soft", "软弹出", "弹出点击", .24, "小标签弹入"),
    ("click-dry", "干短点击", "弹出点击", .12, "与可见 UI 点按同步"),
    ("click-double", "双触点", "弹出点击", .26, "两次确实发生的轻操作"),
    ("confirm-warm", "暖亮确认", "提示完成", .78, "选中、完成或通过"),
    ("confirm-low", "低音落定", "提示完成", .62, "黑金标题或数字落定"),
    ("sweep-short", "短划掠", "转场推镜", .48, "画面短推或卡片飞入"),
    ("sweep-long", "电流扫入", "转场推镜", 1.23, "真实场景切换前的扫入"),
    ("impact-desk", "毛毡式敲点", "重音敲击", .42, "暖调实体落点；为合成声"),
    ("impact-metal", "轻金属触击", "重音敲击", .51, "测评部件或硬质卡片"),
    ("paper-flick", "细碎翻页", "操作纸张", .34, "纸页或图卡翻动；为合成声"),
    ("paper-slide", "滑纸摩擦", "操作纸张", .58, "慢滑过的纸签；为合成声"),
    ("roll-ramp", "先快后慢滚动", "科技故障 / 运动纹理", 1.64, "数值滚动或轧进度，停止后留白"),
    ("glitch-tiny", "微型电子故障", "科技故障 / 运动纹理", .41, "确有数字扰动时"),
    ("bounce-play", "卡通弹跳", "趣味反应", .63, "角色小动作，不盖台词"),
    ("sparkle-reveal", "细闪揭晓", "闪光揭晓", 1.08, "低频率使用的重要揭晓"),
    ("sparkle-point", "单点高光", "闪光揭晓", .43, "短划亮或角标停定"),
]
BGM = [
    ("soft-peach", "Soft Peach", "奶油桃粉", 112, [48,45,41,43], [[60,64,67,71],[60,64,67,69],[60,64,65,69],[59,62,65,67]], "轻快木琴感，日常和轻知识"),
    ("quiet-brass", "Quiet Brass", "纪录片黑金", 92, [45,41,48,43], [[57,60,64,71],[57,60,64,65],[55,59,60,64],[55,59,62,69]], "低频脉冲与克制暖和弦，证据段少抢词"),
    ("blue-circuit", "Blue Circuit", "蓝紫立体拼贴", 120, [48,46,43,44], [[60,63,67,70],[58,62,65,69],[58,62,67,70],[60,63,67,68]], "电子拨奏与微弱滚动，轻科普"),
]

def hz(m): return 440 * 2 ** ((m - 69) / 12)
def env(t, length, rise=.012, tail=.04):
    if not 0 <= t < length:
        return 0.0
    return min(1, t / rise, (length - t) / min(tail, length * .48))
def pulse(t, f, length=.25, decay=9, overtone=.24):
    return env(t, length) * exp(-t * decay) * (sin(TAU*f*t) + overtone*sin(TAU*f*t*2.013))
def pan(m, p):
    return m*sqrt((1-p)*.5), m*sqrt((1+p)*.5)

def gensfx(folder, i, rec):
    key,title,kind,duration,use = rec
    result = []
    rng = Random(12531+i)
    prev = slow = 0.0
    for j in range(round(duration*SR)):
        t = j/SR
        n = rng.uniform(-1,1)
        slow += .08*(n-slow)
        high = n-prev
        prev = n
        p = 0.0
        if key == "pop-soft":
            x = sin(TAU*(260*t - 260*t*t)) * exp(-t*19) + .38*pulse(t,530,.14,23)
        elif key.startswith("click"):
            dt = t - (.104 if key=="click-double" and t >= .104 else 0)
            x = exp(-dt*82)*(.45*high + .45*sin(TAU*1350*dt)+.17*sin(TAU*2050*dt))
            x *= min(1,dt/.0018)
        elif key.startswith("confirm"):
            keys = [654,880] if key=="confirm-warm" else [300,402]
            x = .76*pulse(t,keys[0],.46,8) + .64*pulse(t-.115,keys[1],.50,8)
        elif key.startswith("sweep"):
            q=t/duration
            x = sin(pi*q)**2*(2.2*slow + .19*high + .26*sin(TAU*(100*t+470*t*t)))
            p = (.9*q-.45) if key=="sweep-long" else (.34*q-.17)
        elif key == "impact-desk":
            x = .68*sin(TAU*(108*t-33*t*t))*exp(-t*17)+ .5*slow*exp(-t*22)+.10*n*exp(-t*90)
        elif key == "impact-metal":
            x = sum(a*pulse(t,f,duration,k,.09) for a,f,k in [(1,1025,18),(.65,1391,12),(.45,2243,22),(.4,490,29)])
        elif key.startswith("paper"):
            a = (max(0,sin(TAU*(9 if key=="paper-flick" else 6)*t+.3))**2*.7+.12)
            x = (high*.45+1.1*slow)*a*sin(pi*t/duration)**1.5
        elif key == "roll-ramp":
            ph = (9*t+14*t*t-7.7*t*t*t)%1
            x = exp(-ph*19)*min(1,ph*100)*(.53*high+ .38*sin(TAU*760*t))*min(1, (duration-t)*3)
        elif key == "glitch-tiny":
            x = (sin(TAU*(690*t+340*t*t))+.24*high)*(1 if int(t/.039)%5 in (0,1,3) else .03)*exp(-t*6)
        elif key == "bounce-play":
            x = sum(a*sin(TAU*(f*d + 530*d*d))*env(d,.22)*exp(-max(0,d)*16)
                    for at,f,a in [(0,205,.8),(.159,290,.63),(.31,440,.36)] for d in [t-at])
        else:
            keys = [987,1175,1480,1976] if key=="sparkle-reveal" else [1180,1661]
            x = sum((.8/(1+k*.34))*pulse(t-k*.055,f,.48,10,.12) for k,f in enumerate(keys))
            p = .12*sin(t*4)
        result.append(pan(x*env(t,duration,.004,.038),p))
    peak = writewav(folder / (key + ".wav"), result, .63 if i != 6 else .60)
    return item(key,title,kind,duration,use,"sfx",peak)

def genbgm(folder, index, rec):
    key,title,style,bpm,roots,chords,use=rec
    beat=round(60*SR/bpm)
    frames=beat*32
    L=array("f",[0])*frames
    R=array("f",[0])*frames
    rng=Random(723+index)
    def add(at, length, p, fn, volume):
        l,r = pan(volume,p)
        start=round(at*beat)
        for j in range(round(length*SR)):
            k=(start+j)%frames
            x=fn(j/SR)
            L[k]+=x*l
            R[k]+=x*r
    for bar in range(8):
        pos=bar*4
        root=roots[bar%4]
        ch=chords[bar%4]
        for i,m in enumerate(ch):
            f=hz(m)
            length=beat/SR*3.82
            add(pos,length,(-.6+i*.36),lambda t,f=f: env(t,length,.16,.31)*(.82*sin(TAU*f*t)+.18*sin(TAU*(f+.61)*t)),.108 if index==1 else .073)
        for k in ([0,2.5],[0,2],[0,1.5,2.75])[index]:
            f=hz(root-12+(7 if k>2.6 else 0))
            add(pos+k,.46,0,lambda t,f=f:pulse(t,f,.46,6,.2),.29)
        for i,k in enumerate(([.5,1.75,3],[1,3.25],[.5,1.25,2.5,3.5])[index]):
            if bar in (3,7) and i == 1:
                continue
            m=ch[(i+bar+(1 if index==2 else 0))%4]+(12 if index==0 else 0)
            f=hz(m)
            add(pos+k,.43,(-.48 if i%2 else .43),lambda t,f=f:pulse(t,f,.43,10 if index!=1 else 6,.23),.15 if index!=1 else .105)
        for k in ([0,2.5],[0,2],[0,1.5,2.75])[index]:
            add(pos+k,.25,0,lambda t:env(t,.25,.003,.04)*sin(TAU*(82*t-78*t*t))*exp(-19*t),.22)
        for k in ([1,3],[1.5,3.5],[.75,1.75,2.5,3.75])[index]:
            add(pos+k,.1,.40,lambda t:env(t,.10,.003,.025)*exp(-40*t)*(rng.uniform(-1,1)*.7+sin(TAU*2189*t)*.3),.083 if index!=1 else .047)
    peak=writewav(folder / (key+".wav"), list(zip(L,R)),.53)
    data=item(key,title,style,frames/SR,use,"bgm",peak)
    data.update(bpm=bpm,bars=8,loop=True)
    return data

def item(key,title,category,duration,use,kind,peak):
    return dict(id=key,file=key+".wav",title=title,category=category,duration_seconds=round(duration,3),
                use=use,kind=kind,peak_sample=round(peak,6),sample_rate=SR,channels=2,sample_bits=16,
                provenance="procedural synthesis; no external samples")

def writewav(path, frames, target):
    peak=max(max(abs(x),abs(y)) for x,y in frames)
    gain=target/peak
    buf=array("h",(round(gain*v*32767) for frame in frames for v in frame))
    if sys.byteorder=="big": buf.byteswap()
    tmp=path.with_suffix(".part")
    with wave.open(str(tmp),"wb") as w:
        w.setparams((2,2,SR,0,"NONE","not compressed"))
        w.writeframes(buf.tobytes())
    tmp.replace(path)
    return round(target*32767)/32768

def audition_page(entries):
    parts=[]
    for k in ["bgm","sfx"]:
        cards = []
        for e in [v for v in entries if v["kind"]==k]:
            title=html.escape(e["title"]); category=html.escape(e["category"]); use=html.escape(e["use"]); file=e["file"]
            cards.append(f'<article><small>{category} · {e["duration_seconds"]:.2f}s</small><h2>{title}</h2><p>{use}</p><audio controls preload="none" src="{file}"></audio><a href="{file}" download>取用 WAV ↗</a></article>')
        group = "03 首 · 可循环短配乐" if k=="bgm" else "16 条 · 动作音效"
        parts.append(f'<h3>{group}</h3><section>{"".join(cards)}</section>')
    return """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>声音试听 · 佳哥的AI视频</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#111217;color:#fcf3e9;font:15px/1.45 system-ui,"Microsoft YaHei",sans-serif}main{max-width:1190px;margin:auto;padding:30px 24px}header{border-bottom:1px solid #343642;padding:12px 0 20px}header small,article small{letter-spacing:.08em;color:#f6a7cc}header h1{font-size:clamp(30px,5vw,52px);line-height:1;margin:8px 0 12px}h3{margin:25px 0 11px}section{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px}article{background:#22232b;border:1px solid #3a3b49;border-radius:13px;padding:15px;min-width:0}article h2{margin:8px 0 3px;font-size:20px}p{margin:0 0 12px;color:#d4ced6}audio{display:block;width:100%;height:40px}a{display:inline-block;margin-top:11px;color:#f8b8d9;text-underline-offset:4px}
</style></head><body><main><header><small>JIAGE AI VIDEO / 02</small><h1>声音试听间</h1><p>本地 WAV · 48 kHz / 16-bit / 立体声 · 不含第三方采样。先听作用，再决定加不加。</p></header>"""+"".join(parts)+"""</main><script>
document.querySelectorAll('audio').forEach(item=>item.addEventListener('play',()=>document.querySelectorAll('audio').forEach(other=>{if(other!==item)other.pause();})));
</script></body></html>"""

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True, help="new directory or an existing empty one")
    args=p.parse_args()
    folder=args.output
    if folder.exists() and (not folder.is_dir() or any(folder.iterdir())):
        p.error("output must be a new or empty directory; nothing was overwritten")
    folder.mkdir(parents=True,exist_ok=True)
    entries=[gensfx(folder,i,row) for i,row in enumerate(SFX)] + [genbgm(folder,i,row) for i,row in enumerate(BGM)]
    (folder/"catalog.json").write_text(json.dumps({"version":"1.0","items":entries},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    (folder/"index.html").write_text(audition_page(entries)+"\n",encoding="utf-8")
    print(f"{len(entries)} WAV files written to {folder}")

if __name__=="__main__":
    main()
