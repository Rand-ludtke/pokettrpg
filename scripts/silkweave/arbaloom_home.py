"""Arbaloom's HOME art, drawn as vectors in the pose of its Gen 5 sprite (raised lime abdomen, ballista-arm front legs drawing
silk to a hanging lure), with the design bible's palette and shiny. Replaces the WAI painting, which looked like a pumpkin.

    python -B scripts/silkweave/arbaloom_home.py <out dir>      writes front, back, front_shiny and back_shiny .svg

Render each SVG at 1024x1080 on a transparent background (any browser), then wai_export.fit() makes the 192x192 PNG for
sprites/home, home-back, home-shiny and home-back-shiny.
"""
import math,sys
from pathlib import Path
NORMAL=dict(line='#2a2118',ab='#C4D866',abl='#E3F090',abd='#93AE4B',abdd='#6C8840',spot='#425B37',spotl='#5E7D49',
  leg='#DB9A42',legl='#F6C878',legd='#A86A30',tip='#3B2A22',tipl='#6B5040',silk='#F4FAF0',silkd='#8FA08C',eye='#FFE36B',iris='#2a1c14',lure='#A9BF58',lured='#6C8840')
SHINY=dict(line='#20142a',ab='#7A48B8',abl='#AE80E6',abd='#57308E',abdd='#402070',spot='#2C1450',spotl='#4C2C7C',
  leg='#E2502E',legl='#FF9468',legd='#A62C22',tip='#33181F',tipl='#6A3640',silk='#FFDC6E',silkd='#A87A1E',eye='#FFF0A0',iris='#2a1020',lure='#8A58C6',lured='#57308E')
CX=512
class Art:
    def __init__(s,p): s.p=p; s.o=[]; s.d=[]; s.n=0
    def add(s,x): s.o.append(x)
    def shape(s,path,base,shade,light,sh=(14,16),hl=None,w=8,extra='',soft=''):
        """cel-shaded closed path: shade everywhere, base shifted to the light, soft light blob, details, outline"""
        s.n+=1; i=f'c{s.n}'
        s.d.append(f'<clipPath id="{i}"><path d="{path}"/></clipPath>')
        s.add(f'<g clip-path="url(#{i})"><path d="{path}" fill="{shade}"/><path d="{path}" fill="{base}" transform="translate({-sh[0]},{-sh[1]})"/>{hl or ""}{extra}{soft}</g>')
        s.add(f'<path d="{path}" fill="none" stroke="{s.p["line"]}" stroke-width="{w}" stroke-linejoin="round"/>')
    def seg(s,a,b,wa,wm,wb,base,shade,light,w=7,bend=0):
        """one tapered, slightly swollen leg segment"""
        (x0,y0),(x1,y1)=a,b; L=math.hypot(x1-x0,y1-y0); ux,uy=(x1-x0)/L,(y1-y0)/L; nx,ny=-uy,ux
        P=lambda t,o:(x0+ux*L*t+nx*(o+bend*4*t*(1-t)),y0+uy*L*t+ny*(o+bend*4*t*(1-t)))
        f=lambda q:'%.1f,%.1f'%q
        path=f'M{f(P(0,wa))} C{f(P(.25,wm*1.15))} {f(P(.6,wm*1.05))} {f(P(1,wb))} Q{f(P(1+wb/L,0))} {f(P(1,-wb))} C{f(P(.6,-wm*1.05))} {f(P(.25,-wm*1.15))} {f(P(0,-wa))} Q{f(P(-wa/L,0))} {f(P(0,wa))}Z'
        side=1 if (nx*-.6+ny*-.8)>0 else -1
        hl=f'<path d="M{f(P(.16,side*wm*.45))} Q{f(P(.45,side*wm*.62))} {f(P(.8,side*wb*.45))}" stroke="{light}" stroke-width="{wm*.34:.1f}" stroke-linecap="round" fill="none"/>'
        s.shape(path,base,shade,light,(wm*.32,wm*.4),hl,w)
    def leg(s,pts,ws,claw=None,far=False):
        p=s.p
        for i in range(len(pts)-1):
            last=i==len(pts)-2
            s_w=ws[i]; e_w=ws[i+1]
            c=(p['tip'],'#1d1512' if p is NORMAL else '#1c0c14',p['tipl']) if last else ((p['legd'],p['legd'],p['leg']) if far else (p['leg'],p['legd'],p['legl']))
            s.seg(pts[i],pts[i+1],s_w*.8,s_w,e_w*.75 if not last else 3,*c)
    def pair(s,fn):
        for m in (False,True): fn((lambda q:(2*CX-q[0],q[1])) if m else (lambda q:q))
    def silk(s,a,b,w=7,sag=0):
        d=f'M{a[0]},{a[1]} Q{(a[0]+b[0])/2},{(a[1]+b[1])/2+sag} {b[0]},{b[1]}'
        s.add(f'<path d="{d}" stroke="{s.p["silkd"]}" stroke-width="{w+6}" fill="none" stroke-linecap="round"/><path d="{d}" stroke="{s.p["silk"]}" stroke-width="{w}" fill="none" stroke-linecap="round"/>')
    def lure(s,top,h=150):
        p=s.p;x,y=top
        path=f'M{x},{y-12} C{x+62},{y-10} {x+66},{y+34} {x+42},{y+72} C{x+28},{y+100} {x+10},{y+h-14} {x},{y+h} C{x-10},{y+h-14} {x-28},{y+100} {x-42},{y+72} C{x-66},{y+34} {x-62},{y-10} {x},{y-12}Z'
        wr=''.join(f'<path d="M{x-80},{y+k} Q{x},{y+k+34} {x+80},{y+k-14}" stroke="{p["silk"]}" stroke-width="8" fill="none"/>' for k in(16,52,88))
        s.shape(path,p['lure'],p['lured'],p['abl'],(14,8),None,9,wr)
    def abdomen(s,cy,rx,ry,back):
        p=s.p; t=cy-ry; b=cy+ry
        if not back:   # raised abdomen, narrow where it meets the waist
            path=f'M{CX},{t} C{CX+rx*.82},{t} {CX+rx*1.08},{cy-ry*.35} {CX+rx},{cy+ry*.12} C{CX+rx*.9},{cy+ry*.6} {CX+rx*.42},{b} {CX},{b} C{CX-rx*.42},{b} {CX-rx*.9},{cy+ry*.6} {CX-rx},{cy+ry*.12} C{CX-rx*1.08},{cy-ry*.35} {CX-rx*.82},{t} {CX},{t}Z'
        else:
            path=f'M{CX},{t} C{CX+rx*.62},{t} {CX+rx*1.0},{cy-ry*.42} {CX+rx},{cy+ry*.1} C{CX+rx},{cy+ry*.62} {CX+rx*.5},{b-14} {CX},{b} C{CX-rx*.5},{b-14} {CX-rx},{cy+ry*.62} {CX-rx},{cy+ry*.1} C{CX-rx*1.0},{cy-ry*.42} {CX-rx*.62},{t} {CX},{t}Z'
        hl=f'<ellipse cx="{CX-rx*.42}" cy="{cy-ry*.5}" rx="{rx*.34}" ry="{ry*.24}" fill="{p["abl"]}" transform="rotate(-28 {CX-rx*.42} {cy-ry*.5})"/><ellipse cx="{CX-rx*.5}" cy="{cy-ry*.6}" rx="{rx*.12}" ry="{ry*.07}" fill="#fff" opacity=".85" transform="rotate(-35 {CX-rx*.5} {cy-ry*.6})"/>'
        ex=''
        for m in(-1,1):
            sx=CX+m*rx*(.72 if back else .8); sy=cy-ry*.02
            ex+=f'<ellipse cx="{sx}" cy="{sy}" rx="{rx*.17}" ry="{ry*.2}" fill="{p["spot"]}" transform="rotate({m*-10} {sx} {sy})"/><ellipse cx="{sx-6}" cy="{sy-ry*.07}" rx="{rx*.07}" ry="{ry*.07}" fill="{p["spotl"]}"/>'
        # arrowhead silk-knot mark
        ay=cy-ry*(.52 if not back else .1); k=1.0 if back else .72
        A=lambda x,y:f'{CX+x*k:.0f},{ay+y*k:.0f}'
        ex+=f'<path d="M{A(0,78)} L{A(-66,-26)} L{A(-24,-8)} L{A(0,-52)} L{A(24,-8)} L{A(66,-26)}Z" fill="{p["spot"]}" stroke="{p["spot"]}" stroke-width="10" stroke-linejoin="round"/>'
        s.d.append(f'<radialGradient id="ag" gradientUnits="userSpaceOnUse" cx="{CX-rx*.35}" cy="{cy-ry*.4}" r="{ry*1.45}"><stop offset=".45" stop-color="{p["abdd"]}" stop-opacity="0"/><stop offset="1" stop-color="{p["abdd"]}" stop-opacity=".75"/></radialGradient>')
        ex+=f'<path d="M{CX+rx*.86},{cy-ry*.3} Q{CX+rx*.98},{cy+ry*.2} {CX+rx*.62},{cy+ry*.66}" stroke="{p["abl"]}" stroke-width="9" stroke-linecap="round" fill="none" opacity=".55"/>'
        s.shape(path,p['ab'],p['abd'],p['abl'],(rx*.17,ry*.13),hl,9,ex,f'<rect width="1024" height="1080" fill="url(#ag)"/>')
    def svg(s): return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1080" width="1024" height="1080"><defs>{"".join(s.d)}</defs>{"".join(s.o)}</svg>'

def legs_rear(a):
    a.pair(lambda m:a.leg([m(q) for q in[(455,632),(330,560),(276,760),(240,910),(212,1012)]],[24,27,22,17,11],far=True))
    a.pair(lambda m:a.leg([m(q) for q in[(462,652),(372,664),(354,830),(336,960),(316,1044)]],[24,27,22,17,11]))
TIP=(44,150)
def arms(a):
    a.pair(lambda m:a.leg([m(q) for q in[(452,600),(334,486),(206,352),(104,226),TIP]],[31,34,30,24,15]))
def front(p):
    a=Art(p); legs_rear(a); a.abdomen(300,178,262,False); arms(a)
    lure=(CX,868)
    a.silk((TIP[0]+4,TIP[1]+8),lure); a.silk((1024-TIP[0]-4,TIP[1]+8),lure)
    # second pair: hooked, gripping the drawn silk
    a.pair(lambda m:a.leg([m(q) for q in[(446,642),(352,590),(330,650),(372,722)]],[24,25,17,12]))
    a.silk((CX,730),lure)
    # head: angular armoured shield
    h=f'M{CX},528 C{CX+58},524 {CX+104},548 {CX+122},590 C{CX+126},636 {CX+92},690 {CX+50},722 L{CX},736 L{CX-50},722 C{CX-92},690 {CX-126},636 {CX-122},590 C{CX-104},548 {CX-58},524 {CX},528Z'
    for m in(-1,1):   # fangs under the head
        a.shape(f'M{CX+m*46},700 C{CX+m*56},744 {CX+m*40},776 {CX+m*12},790 C{CX+m*22},758 {CX+m*12},738 {CX+m*8},712Z',p['tip'],'#1d1512',p['tipl'],(5,5),None,7)
    ex=f'<path d="M{CX-124},600 L{CX-30},648 L{CX},668 L{CX+30},648 L{CX+124},600 L{CX+124},560 L{CX},622 L{CX-124},560Z" fill="{p["legd"]}" opacity=".55"/>'
    ex+=f'<ellipse cx="{CX-46}" cy="556" rx="40" ry="13" fill="{p["legl"]}" transform="rotate(-14 {CX-46} 556)"/>'
    a.shape(h,p['leg'],p['legd'],p['legl'],(14,16),None,10,ex)
    for m in(-1,1):   # narrow calculating eyes under a sharp brow
        a.add(f'<path d="M{CX+m*20},664 Q{CX+m*56},676 {CX+m*98},622 Q{CX+m*58},628 {CX+m*20},646Z" fill="{p["eye"]}" stroke="{p["line"]}" stroke-width="8" stroke-linejoin="round"/>')
        a.add(f'<ellipse cx="{CX+m*50}" cy="650" rx="9" ry="13" fill="{p["iris"]}"/><circle cx="{CX+m*50-3}" cy="645" r="4" fill="#fff"/>')
        a.add(f'<path d="M{CX+m*12},646 L{CX+m*108},604" stroke="{p["line"]}" stroke-width="15" stroke-linecap="round"/>')
        for x,y,r in((16,592,9),(42,584,8),(68,580,7)):
            a.add(f'<circle cx="{CX+m*x}" cy="{y}" r="{r}" fill="{p["line"]}"/><circle cx="{CX+m*x-2.5}" cy="{y-3}" r="2.6" fill="#fff"/>')
    a.lure(lure); return a.svg()
def back(p):
    a=Art(p); lure=(CX,892)
    a.silk((TIP[0]+4,TIP[1]+8),lure); a.silk((1024-TIP[0]-4,TIP[1]+8),lure); a.lure(lure)
    a.pair(lambda m:a.leg([m(q) for q in[(455,372),(330,470),(290,600)]],[24,25,14],far=True))
    a.pair(lambda m:a.leg([m(q) for q in[(452,350),(330,322),(206,274),(108,204),TIP]],[31,34,30,24,15]))
    h=f'M{CX},262 C{CX+70},260 {CX+112},290 {CX+118},340 L{CX+90},430 L{CX-90},430 L{CX-118},340 C{CX-112},290 {CX-70},260 {CX},262Z'
    a.shape(h,p['leg'],p['legd'],p['legl'],(12,14),f'<ellipse cx="{CX-46}" cy="296" rx="38" ry="13" fill="{p["legl"]}" transform="rotate(-14 {CX-46} 296)"/>',10)
    a.pair(lambda m:a.leg([m(q) for q in[(420,520),(292,500),(240,740),(208,900),(182,1002)]],[24,27,22,17,11],far=True))
    a.pair(lambda m:a.leg([m(q) for q in[(430,600),(326,630),(318,830),(302,956),(282,1044)]],[24,27,22,17,11]))
    a.abdomen(592,196,250,True)
    a.shape(f'M{CX-34},822 Q{CX},812 {CX+34},822 L{CX+16},866 Q{CX},876 {CX-16},866Z',p['tip'],'#1d1512',p['tipl'],(5,5),None,8)
    a.silk((CX,870),(CX,890)); return a.svg()
if __name__=='__main__':
    out=Path(sys.argv[1]); out.mkdir(exist_ok=True,parents=True)
    for n,s in dict(front=front(NORMAL),back=back(NORMAL),front_shiny=front(SHINY),back_shiny=back(SHINY)).items(): (out/f'{n}.svg').write_text(s)
