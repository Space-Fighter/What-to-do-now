# Draws the DayGoof mascot and the app icon as SVG files: python docs/logo/make.py
import math,os,re
Y,D,O='#FFC928','#33261D','#F29F05'
def hand(x,y,rot,flip=1):
    # a floppy mitten: palm with three round fingers and a thumb
    f=''.join(f'<line x1="0" y1="0" x2="{a}" y2="{b}" stroke="{Y}" stroke-width="{w}" stroke-linecap="round"/>' for a,b,w in ((-52,92,50),(2,112,52),(56,92,50),(92,8,44)))
    return f'<g transform="translate({x} {y}) rotate({rot}) scale({flip} 1)"><circle r="62" fill="{Y}"/>{f}</g>'
def eye(x,y,r,h,m):
    t=''.join(f'<line x1="{x+math.sin(a)*r*.80:.1f}" y1="{y-math.cos(a)*r*.80:.1f}" x2="{x+math.sin(a)*r*.68:.1f}" y2="{y-math.cos(a)*r*.68:.1f}" stroke="{D}" stroke-width="{r*.09:.1f}" stroke-linecap="round"/>' for a in [i*math.pi/2 for i in range(4)])
    p=lambda a,l:(x+math.sin(math.radians(a))*r*l,y-math.cos(math.radians(a))*r*l)
    (a,b),(c,d)=p(h,.36),p(m,.56)
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="#fff"/>{t}<path d="M{a:.1f} {b:.1f}L{x} {y}L{c:.1f} {d:.1f}" fill="none" stroke="{D}" stroke-width="{r*.17:.1f}" stroke-linecap="round" stroke-linejoin="round"/><circle cx="{x}" cy="{y}" r="{r*.2:.1f}" fill="{D}"/>'
G=f'''<g transform="rotate(-9 512 512)">
<g stroke="{D}" stroke-width="26" stroke-linecap="round"><line x1="512" y1="232" x2="512" y2="176"/></g><circle cx="512" cy="160" r="30" fill="{D}"/>
<g transform="rotate(-36 512 540)"><path d="M400 214a112 104 0 0 1 224 0z" fill="{O}"/><rect x="497" y="205" width="30" height="50" fill="{D}"/></g>
<g transform="rotate(36 512 540)"><path d="M400 214a112 104 0 0 1 224 0z" fill="{O}"/><rect x="497" y="205" width="30" height="50" fill="{D}"/></g>
<path d="M250 640Q170 640 150 700" stroke="{Y}" stroke-width="66" fill="none" stroke-linecap="round"/><path d="M774 640Q860 640 880 560" stroke="{Y}" stroke-width="66" fill="none" stroke-linecap="round"/>
{hand(146,706,14,-1)}{hand(884,540,190,-1)}
<circle cx="512" cy="540" r="308" fill="{Y}"/>
{eye(392,476,82,-60,20)}{eye(620,432,122,60,-35)}
<path d="M322 634C430 676 610 664 724 584C744 572 760 586 757 610C742 730 640 794 530 790C420 786 336 730 306 660C298 640 306 628 322 634Z" fill="{D}"/>
<path d="M452 716C500 690 560 690 606 706L612 800C612 880 572 912 530 912C486 912 450 878 450 800Z" fill="#F4677B"/><path d="M530 744V830" stroke="#D84C63" stroke-width="14" stroke-linecap="round"/>
</g>'''
H=re.sub(r'<path d="M250 640.*?\n','',G); H=re.sub(r'<g transform="translate\(146.*?\n','',H)
svg=lambda bg,s,G=G,dy=0:f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024">{bg}<g transform="translate(512 {512+dy}) scale({s}) translate(-512 -530)">{G}</g></svg>'
BG='<rect width="1024" height="1024" fill="#123A4A"/>'
for n,b,s,g in (('mascot','',1,G),('icon',BG,1.02,H),('icon-front','',.72,H)): open(os.path.join(os.path.dirname(os.path.abspath(__file__)),f'{n}.svg'),'w').write(svg(b,s,g))
