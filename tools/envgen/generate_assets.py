#!/usr/bin/python3
"""Generate the three narrative environment maps, in shader channel order."""
from pathlib import Path
from math import sin, cos, pi
import random

import numpy as np
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parents[2] / 'recorrido-narrativo/assets'
TAU = 2 * pi


def smooth(t):
    t = np.clip(t, 0, 1)
    return t*t*(3-2*t)


def noise(x, y, nx, ny, seed):
    """Bicubic-smoothed lattice values with an exactly periodic x lattice."""
    grid = np.random.default_rng(seed).uniform(-1, 1, (ny+1, nx))
    u, v = x*nx, np.clip(y*ny, 0, ny-1e-7)
    i, j = np.floor(u).astype(int), v.astype(int)
    a, b = smooth(u-i), smooth(v-j)
    left = grid[j, i % nx]*(1-b) + grid[j+1, i % nx]*b
    right = grid[j, (i+1) % nx]*(1-b) + grid[j+1, (i+1) % nx]*b
    return left*(1-a) + right*a


def clouds():
    y, x = np.ogrid[:512, :2048]
    x, y = x/2048, y/511
    warp = noise(x,y,12,5,13)
    u = x + .009*warp
    v = y + .044*noise(x,y,19,7,28)
    grain = sum(2**(-i-1)*noise(u,v,18*2**i,6*2**i,51+i) for i in range(6))
    u = u + .009*grain
    v = v + .051*grain
    rng = random.Random(804)
    density = np.zeros((512,2048))
    tone = np.zeros_like(density)
    for count,level,scale in [(9,.65,.62),(7,.84,1)]:
        for bank in range(count):
            center = (bank+rng.uniform(-.3,.3))/count
            base = level+rng.uniform(-.045,.045)
            for j in range(10):
                cx = center+rng.uniform(-.05,.05)*scale
                width = rng.uniform(.013,.038)*scale
                height = width*rng.uniform(1.8,3.2)
                cy = base+rng.uniform(-.055,.035)*scale
                if j == 0:
                    cx, cy = center, base+.023*scale
                    width, height = .073*scale, .065*scale
                dx = ((u-cx+.5)%1-.5)/width
                dy = (v-cy)/height
                dome = 1-dx**2-np.where(dy<0,dy**2,2*dy**2)
                puff = smooth((dome+.22)/.94)
                light = smooth(.64-.68*dy-.20*dx+.20*grain)
                tone = tone*(1-puff)+light*puff
                density += (1-density)*puff
    sweep = y+.052*np.sin(TAU*(2*x+.55*y))+.068*warp+.036*grain
    veil = smooth(.35+.8*noise(u,sweep,7,51,29))*np.exp(-((y-.27)/.13)**2)
    veil *= .30*smooth(.55+noise(x,y,7,4,91))
    alpha = (density+(1-density)*veil)*smooth(y*511/40)*smooth((1-y)*511/41)
    grad = sum((density-np.roll(density,dy,axis=0))/3 for dy in (4,14,28))
    light = np.clip(.83*tone+.17+.22*grad+.08*grain,0,1)
    light = density*light+(1-density)*.94
    palette = [(143,157,183),(219,216,209),(255,247,228)]
    rgb = [np.interp(light,[0,.55,1],channel) for channel in zip(*palette)]
    pixels = np.stack([*(np.rint(c/2)*2 for c in rgb),np.rint(alpha*85)*3],-1)
    pixels[pixels[:,:,3]==0] = 0
    return Image.fromarray(np.clip(pixels,0,255).astype('uint8'))


def horizon():
    rng = random.Random(71)
    im = Image.new('RGBA',(4096,512))
    d = ImageDraw.Draw(im)
    def poly(points,color):
        for offset in (-2048,0,2048):
            d.polygon([(round(2*(x+offset)),round(2*y)) for x,y in points],fill=color)
    def box(x,y,w,h,c):
        poly([(x,y),(x+w,y),(x+w,y+h),(x,y+h)],c)
    far, mid, trim, front = '#8fb0a4','#4d5c66','#64747e','#222c32'
    depth = '#3f4c55'
    def stroke(points,color,width=1):
        for offset in (-2048,0,2048):
            d.line([(round(2*(x+offset)),round(2*y)) for x,y in points],
                   fill=color,width=max(1,round(2*width)))
    for level,color,seed in [(182,far,35),(194,'#76978d',41)]:
        xs = np.arange(2049)
        heights = level+sum(amp*noise(xs/2048,.5,n,1,seed+n)
                            for n,amp in [(11,7),(31,4),(82,2),(290,1.1)])
        poly(list(zip(xs,heights))+[(2048,256),(0,256)],color)
        if color==far:
            for k in range(1,10):
                mist = (143+k,176+k//2,164+k)
                poly(list(zip(xs,heights+k))+[(2048,256),(0,256)],mist)
    for x,y in [(304,186),(1910,188)]:
        hull = '#829d98'
        poly([(x-25,y-2),(x+25,y-2),(x+18,y+3),(x-19,y+3)],hull)
        box(x-17,y-8,33,6,hull)
        for dx in (-8,4):
            box(x+dx,y-17,2,10,hull)
            for j in range(15):
                px = x+dx+j*1.35
                py = y-17-2.3*np.sqrt(j)+1.4*sin(j*.5)
                poly([(px-2,py),(px,py-1.5),(px+4,py-1),(px+2,py+1)],
                     (145,166,159,110-6*j))
    box(0,211,2048,45,mid)
    for start,end,stories in [(10,275,2),(393,581,3),(626,925,4),(992,1270,3),
                               (1310,1502,2),(1590,1840,2),(1980,2040,2)]:
        x = start
        while x<end:
            w = rng.randrange(12,29)
            y = 202-5*rng.randint(1,stories)-rng.randrange(5)
            box(x,y,w,213-y,mid)
            if rng.random()<.45:
                poly([(x-1,y),(x+w*.38,y-6),(x+w+1,y)],depth)
            else:
                box(x-1,y-2,w+2,2,trim)
            for wx in range(x+3,x+w-2,5):
                box(wx,y+4,2,4,depth)
            x += w+rng.randrange(1,5)
    for x in (91,1382,1462):
        stroke([(x-3,173),(x,145),(x+3,173)],depth)
        stroke([(x,151),(x+31,134),(x,145)],mid,1.5)
        stroke([(x+30,135),(x+30,147)],trim,.6)
    for x in (409,1292):
        stroke([(x-5,200),(x-3,178),(x+3,178),(x+5,200)],mid,1.5)
        box(x-6,172,12,8,mid)
        poly([(x-7,172),(x,168),(x+7,172)],depth)
    # Rail and customs sheds with raised ventilation monitors.
    for x in (64,122,180,238,1330,1388,1446):
        poly([(x,212),(x,180),(x+28,165),(x+57,180),(x+57,212)],mid)
        box(x+17,161,22,7,trim)
        box(x+15,160,26,2,depth)
        for j in range(4):
            bay = x+8+12*j
            poly([(bay-3,199),(bay-3,189),(bay-2,186),(bay,185),
                  (bay+2,186),(bay+3,189),(bay+3,199)],depth)
    # San Nicolás, paired belfries flanking the nave.
    for x in (464,515):
        box(x,149,15,60,mid)
        box(x-2,146,19,5,trim)
        poly([(x-1,146),(x+7,119),(x+16,146)],mid)
        box(x+7,114,1,7,mid)
        box(x+5,116,5,1,mid)
        box(x,162,15,2,trim)
        box(x+5,154,5,10,trim)
    poly([(477,209),(477,169),(497,149),(517,169),(517,209)],mid)
    # García setbacks, Rex fin, Caja Agraria and SCADTA ribbon windows.
    for x,y,w in [(697,158,70),(705,145,54),(714,134,36),(724,124,16),
                  (817,176,76),(832,148,17),(838,138,5),(1054,133,66),
                  (1070,124,28),(1144,178,108)]:
        box(x,y,w,210-y,mid)
    box(816,181,66,4,trim)
    box(835,152,2,26,trim)
    for y in range(141,201,8):
        box(1058,y,57,2,trim)
    for x in range(711,759,8):
        box(x,161,2,39,trim)
    for y in (183,190,197):
        box(1149,y,97,2,trim)
    for x in range(1630,1780,47):
        box(x,180,49,30,mid)
        poly([(x-3,181),(x+6,172),(x+41,172),(x+52,181)],trim)
        for j in range(5):
            box(x+5+j*9,187,3,10,trim)
    for x in (46,338,388,606,931,1300,1518,1813,1972):
        for offset in rng.choice([(0,),(-11,9),(-15,0,13)]):
            h = rng.uniform(43,74)
            bend = rng.uniform(-10,10)
            def trunk(t):
                return x+offset+bend*t+2*sin(TAU*t),229-h*t
            poly([(trunk(t)[0]+side*(2.2-1.5*t),trunk(t)[1]) for side in (-1,1)
                  for t in (np.linspace(0,1,16) if side<0 else np.linspace(1,0,16))],front)
            cx,cy = trunk(1)
            for j in range(14):
                side = (-1)**j
                angle = np.deg2rad(77-(j//2)*15+rng.uniform(-5,5))
                length = rng.uniform(15,25)
                reach = side*length*cos(angle)
                def leaf(t):
                    return cx+reach*t+2*t*t,cy-length*sin(angle)*t-5*sin(pi*t)+3*t*t
                stroke([leaf(t) for t in np.linspace(0,1,16)],front,1)
                for t in np.linspace(.12,.94,13):
                    px,py = leaf(t)
                    blade = 3.5*sin(pi*t)
                    stroke([(px,py),(px+side*blade,py+blade*1.25)],front,.65)
    for x in (2032,274,641,973,1260,1583,1880):
        top = rng.uniform(180,198)
        fork = x+rng.uniform(-6,6)
        stroke([(x,227),(x-1,214),(fork,top+9)],front,3.5)
        for j in range(7):
            dx = rng.uniform(-26,26)
            cy = top+rng.uniform(-6,6)
            stroke([(fork,top+12),(fork+dx*.65,cy+6),(fork+dx,cy)],front,1.7)
            for k in range(4):
                cx = fork+dx+rng.uniform(-7,7)
                py = cy+rng.uniform(-2,2)
                w = rng.uniform(4,11)
                poly([(cx+w*cos(t)*rng.uniform(.85,1.15),py+3.4*sin(t)*rng.uniform(.7,1.3))
                      for t in np.arange(12)*TAU/12],front if j%3 else '#2d3940')
    poly([(x,225+3*sin(TAU*x/512)) for x in range(0,2049,4)]+[(2048,256),(0,256)],front)
    return im.resize((2048,256),Image.Resampling.LANCZOS)


def stone():
    y,x = np.mgrid[:1024,:1024]/1024
    radius = np.hypot(x-.5,y-.5)*1024
    warp = noise(x,y,7,9,7)
    grain = noise(x+.035*warp,y,25,33,22)
    vein = np.exp(-abs(grain+.42*warp)*17)
    tone = (12-25*smooth(radius/540)**3+3*warp+2*grain-2.8*vein
            +1.7*noise(x,y,159,170,31))
    field = Image.fromarray(np.uint8(np.clip(213+tone,0,255)))
    d = ImageDraw.Draw(field)
    rng = random.Random(198)
    for _ in range(13500):
        a,b = rng.randrange(1024),rng.randrange(1024)
        value = field.getpixel((a,b))+rng.choice([-10,-7,5,7,10])
        d.polygon([(a,b),(a+rng.randrange(1,5),b-1),(a+1,b+rng.randrange(1,4))],fill=value)
    # Supersampled engraving mask in quarter-tone relief.
    mask = Image.new('L',(2048,2048))
    pen = ImageDraw.Draw(mask)
    def polar(r,a):
        return (1024+2*r*cos(a),1024+2*r*sin(a))
    for r in (60,84,110,168,248,345,445):
        pen.ellipse((1024-2*r,1024-2*r,1024+2*r,1024+2*r),outline=19,width=2)
        for i in range(120 if r<120 else 72):
            a = TAU*i/(120 if r<120 else 72)
            pen.line([polar(r,a),polar(r-(5 if i%5==0 else 2),a)],fill=18,width=2)
    for i in range(8):
        a = TAU*i/8
        pen.line([polar(40,a),polar(730,a)],fill=10,width=2)
        tip = polar(51 if i%2==0 else 35,a)
        for side,value in [(-1,21),(1,9)]:
            pen.polygon([(1024,1024),polar(9,a+side*pi/4),tip],fill=value)
    intensity = np.asarray(field,dtype=float)-np.asarray(mask.resize(field.size,Image.Resampling.LANCZOS))
    return Image.fromarray(np.stack([intensity+6,intensity,intensity-12],-1).astype('uint8'))


if __name__ == '__main__':
    OUT.mkdir(parents=True,exist_ok=True)
    for name, build in [('caribbean-clouds',clouds),('barranquilla-horizon',horizon),('pedestal-stone',stone)]:
        build().save(OUT / (name+'.png'),optimize=True,compress_level=9)
