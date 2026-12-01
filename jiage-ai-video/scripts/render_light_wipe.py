"""Render an original two-second alpha light wipe with Pillow and FFmpeg."""
import argparse
from math import sin, pi
from pathlib import Path
import subprocess
from PIL import Image, ImageDraw

FPS, N = 30, 60

def eased(t):
    t = max(0.0, min(1.0, t))
    return t*t*(3-2*t)

def frame(w, h, frame_no, color):
    t = frame_no/FPS
    out = Image.new("RGBA", (w,h))
    draw = ImageDraw.Draw(out)
    x = int(w*(-.5 + 3.55*eased((t-.18)/1.72)))
    tilt = int(w*.24)
    edge = int(w*1.65)
    ink = (29,17,31)
    def band(x1,x2,c):
        draw.polygon([(x1-tilt,0),(x2-tilt,0),(x2+tilt,h),(x1+tilt,h)],fill=c)
    band(x-edge,x+int(w*.16), (*color,99))
    band(x-edge+int(w*.026),x+int(w*.12), (*ink,255))
    band(x-int(w*.115),x+int(w*.117), (65,40,62,255))
    band(x+int(w*.04),x+int(w*.112), (*color,255))
    band(x+int(w*.095),x+int(w*.111), (255,240,232,255))
    # A few short strokes confined to the same moving plate, never acting as a logo.
    f=sin(pi*max(0,min(1,t/1.65)))**2
    if t>.18 and t<1.56:
        for top,fraction in [(.29,.23),(.32,.18),(.74,.26)]:
            y=int(h*top)
            xx=x+int(tilt*(2*top-1))
            draw.line([(xx-int(w*fraction),y),(xx-int(w*.12),y)],fill=(*color,255 if frame_no == 30 else round(f*224)),width=max(2,w//320))
    # Keep the first and final few frames transparent. Frame 30 is explicitly full coverage.
    if frame_no == 0 or frame_no >= 55:
        return Image.new("RGBA",(w,h))
    return out

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--output",required=True,type=Path)
    a.add_argument("--width",type=int,default=1080)
    a.add_argument("--height",type=int,default=1920)
    a.add_argument("--color",default="f6a7cc",help="accent color as 6 hex digits")
    a.add_argument("--ffmpeg",default="ffmpeg")
    args=a.parse_args()
    w,h=args.width,args.height
    if w%2 or h%2 or not (320<=w<=3840 and 320<=h<=3840): a.error("Use even dimensions 320–3840")
    try:
        value=bytes.fromhex(args.color.lstrip("#"))
        if len(value)!=3: raise ValueError
        color=tuple(value)
    except ValueError:
        a.error("color must have exactly 6 hex digits")
    out=args.output
    if out.suffix.lower()!=".mov" or out.exists(): a.error("choose a new .mov file")
    out.parent.mkdir(parents=True,exist_ok=True)
    temp=out.with_name(out.stem+".partial.mov")
    cmd=[args.ffmpeg,"-hide_banner","-loglevel","error","-n","-f","rawvideo","-pixel_format","rgba",
         "-video_size",f"{w}x{h}","-framerate",str(FPS),"-i","pipe:0","-an","-vf","format=yuva444p10le",
         "-c:v","prores_ks","-profile:v","4","-alpha_bits","16","-threads","4",str(temp)]
    try:
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
            for f in range(N):
                proc.stdin.write(frame(w,h,f,color).tobytes())
            proc.stdin.close()
            if proc.wait(): raise RuntimeError("FFmpeg did not finish successfully")
        temp.replace(out)
    finally:
        if temp.exists(): temp.unlink()
    print(out)

if __name__=="__main__":
    main()

