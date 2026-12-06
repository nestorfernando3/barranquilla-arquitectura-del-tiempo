#!/usr/bin/python3
"""Build the three Barranquilla environment textures in shader channel order."""
from math import cos, pi, sin
from pathlib import Path
import random
import shutil
import subprocess
import tempfile

import numpy as np
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parents[2] / 'recorrido-narrativo/assets'
CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
PLAYWRIGHT = '/Users/nestor/.gemini/antigravity/brain/00ee6837-0c77-4036-a94d-ce2fdaad5e4d/scratch/pw/node_modules/playwright-core'
W = 4096
TAU = 2*pi


def smooth(t):
    t = np.clip(t, 0, 1)
    return t*t*(3-2*t)


def noise(x, y, nx, ny, seed):
    grid = np.random.default_rng(seed).uniform(-1, 1, (ny, nx)).astype('f')
    u, v = x*nx, y*ny
    i, j = np.floor(u).astype('i'), np.floor(v).astype('i')

    def quintic(t):
        return t**3*(10+t*(6*t-15))

    a, b = quintic(u-i.astype(u.dtype)), quintic(v-j.astype(v.dtype))
    left = grid[j%ny, i%nx]*(1-b) + grid[(j+1)%ny, i%nx]*b
    right = grid[j%ny, (i+1)%nx]*(1-b) + grid[(j+1)%ny, (i+1)%nx]*b
    return left*(1-a) + right*a


def fbm(x, y, nx, ny, seed, octaves=5):
    return sum(.52**k*noise(x,y,nx*2**k,ny*2**k,seed+k)
               for k in range(octaves))


def clouds():
    pixels = np.zeros((1024, W, 4), dtype='uint8')
    x = np.arange(W, dtype='f')[None, :] / W

    def plume(u, center, radius):
        return np.exp(-(np.sin(pi*(u-center))/(pi*radius))**2)

    for start in range(64, 960, 64):
        # Include upstream samples for the two directional shadow lengths.
        y = np.arange(start-24, start+64, dtype='f')[:, None] / 1024
        macro = fbm(x, y, 7, 3, 151, 3)
        u = x + .011*macro + .032*(y-.73)
        v = y + .019*noise(x, y, 17, 6, 93)
        deck = (1.05*plume(u, .29, .078) + .57*plume(u, .38, .052)
                + .81*plume(u, .635, .044) + .71*plume(u, .91, .055)
                + .39*plume(u, .73, .021))
        puff = fbm(u, v, 35, 9, 57, 5)
        base = .761 + .007*macro
        # Signed distance in height units. The weaker shoulders condense
        # only near the base, then break up into isolated scraps.
        depth = (.285*deck - .048 + .076*puff + .019*macro
                 - np.maximum(base-y, 0) - 5*np.maximum(y-base, 0))
        bank = smooth(depth/.044)
        near = np.roll(depth[16:-8], 12, axis=1)
        far = np.roll(depth[:-24], 30, axis=1)
        yy = y[24:]
        height = smooth((base[24:]-yy)/.19)
        light = smooth(.51 + .23*height + .16*puff[24:]
                       + 5*(depth[24:]-near) + 2*(depth[24:]-far))
        front = bank[24:]*(.88+.09*height)

        haze = fbm(x+.008*macro[24:], yy, 19, 16, 84, 4)
        distant = .36*smooth((.73*deck[24:]+.42*haze+.16
                               - abs(yy-.768)/.078)/.74)
        drift = .024*noise(x, yy, 7, 3, 220)
        silk = fbm(x+.12*yy, yy+drift, 12, 20, 206, 4)
        cirrus = (.32*(plume(x,.13,.075)+plume(x,.54,.09)+plume(x,.84,.058))
                  * smooth((silk+.24)/1.28)
                  * np.exp(-((yy-.28-drift)/.069)**2))
        back = distant*(1-front)
        high = cirrus*(1-front-back)
        alpha = front+back+high
        light = (front*light + .74*back + .96*high)/np.maximum(alpha, 1e-8)
        rows = pixels[start:start+64]
        for c, (shade, sun) in enumerate(zip((160,174,194), (255,251,242))):
            rows[:,:,c] = np.rint(shade+(sun-shade)*light)
        rows[:,:,3] = np.rint(255*alpha*smooth((1024*yy-80)/64)*smooth((920-1024*yy)/80))
    pixels[pixels[:,:,3] == 0] = 0
    pixels[:,-1] = pixels[:,0]
    return Image.fromarray(pixels)


def coast(level, terms):
    def height(x):
        return level+sum(a*sin(TAU*k*x/W+p) for a,k,p in terms)
    points = ' '.join(f'{x},{height(x):.3f}' for x in range(0,W+1,4))
    return f'<polygon points="{points} 4096,512 0,512"/>'


def wrapped(x, geometry):
    return ''.join(f'<g transform="translate({x+d} 0)">{geometry}</g>'
                   for d in (-W,0,W))


def palm(base, crown, lean, rng):
    scale = (base-crown)/219
    coconut = abs(lean)>17
    path = [f'<path d="M-4.5 {base} C-2 {base-42} {lean-6} {crown+65} {lean-1.5} {crown+8} '
            f'l.4 -10h2l.6 10 C{lean-2} {crown+67} 4 {base-32} 4.5 {base}Z"/>']
    for j in range(14):
        side = (-1)**j
        if j<4:
            reach = side*rng.uniform(8,18)*(1+j*.22)
            lift = rng.uniform(49,65)
            end = -lift+rng.uniform(1,10)
            control = side*rng.uniform(3,10)
        elif j<10:
            reach = side*rng.uniform(44,79)*(1.12 if coconut else 1)
            lift = rng.uniform(32,65)
            end = rng.uniform(-18,14)
            control = reach*.54
        else:
            reach = side*rng.uniform(25,54)
            lift = rng.uniform(5,22)
            end = rng.uniform(22,47)
            control = reach*.83
        cx,cy,ex,ey = (n*scale for n in (control,-lift,reach,end))
        path.append(f'<path d="M{lean-1} {crown}q{cx} {cy-1} {ex+1} {ey} '
                    f'Q{lean+cx} {crown+cy+1} {lean+1} {crown}Z"/>')
        for k in range(28):
            t = (k+rng.uniform(.3,.9))/29
            x = lean+2*t*(1-t)*cx+t*t*ex
            y = crown+2*t*(1-t)*cy+t*t*ey
            tx,ty = (1-2*t)*cx+t*ex,(1-2*t)*cy+t*ey
            norm = (tx*tx+ty*ty)**.5
            tx,ty = tx/norm,ty/norm
            spread = (-1)**k*(1 if j<4 else .53)
            length = scale*(2+14*sin(pi*t)**.85)*rng.uniform(.82,1.16)
            dx = length*(.41*tx-spread*ty)
            dy = length*(.35*ty+spread*tx+(.40 if j<4 else .97))
            ax,ay = x+dx*.63,y+dy*.28-length*.16
            n = max(1,(dx*dx+dy*dy)**.5)
            wx,wy = 1.25*dy/n,-1.25*dx/n
            path.append(f'<path d="M{x:.2f} {y:.2f} Q{ax+wx:.2f} {ay+wy:.2f} '
                        f'{x+dx:.2f} {y+dy:.2f} Q{ax-wx:.2f} {ay-wy:.2f} {x:.2f} {y:.2f}Z"/>')
    return ''.join(path)


def skyline_svg():
    far = coast(384,[(3,2,pi/2),(2.5,5,-pi/2),(1.5,9,pi/2)])
    mid = coast(424,[(2,3,pi/2),(1.3,7,-pi/2),(.7,12,pi/2)])
    roofs = [
        (460,'M0 430v-27h6v-4h38v4h10v-7l18-8 18 8v5h8v-39h2l3-18v-5h-2v-1h2v-3h1v3h2v1h-2v5l4 18h2v23l14-16 14 16v-23h2l4-18v-5h-2v-1h2v-3h1v3h2v1h-2v5l3 18h2v68Z'),
        (1175,'M0 431v-26l17-9h16v-4l8-4h36l9 4v4h24l16 9 17-9h18v-5l9-4h42l9 4v5h19l17 9v26Z'),
        (1970,'M0 430v-30l12-9h27l12 9h9l12-10h21l13 10h9v-25h8v-12h7v-10h7v-9h3v-13h2v13h4v9h7v10h7v12h9v23h23v32Z'),
        (2760,'M0 427v-8h9v-19H4v-4l19-8h41l13-7 14 7h42l19 8v4h-5v27Z '
         + ' '.join(f'M{x} 400v19h11v-19Z' for x in range(16,139,17))),
        (3360,'M0 430v-28h39v-4h24v-70h3v-5h20v5h4v69h28v6h30v27Z')]
    for x, outline in roofs:
        mid += wrapped(x,f'<path d="{outline}"/>')
    rng = random.Random(361)
    palms = []
    for x, stems in [(250,[(-26,279),(20,247)]),(960,[(0,263),(44,251),(78,303)]),
                     (1740,[(0,244),(53,294)]),(2520,[(0,298),(43,253),(82,270)]),
                     (3820,[(0,252),(55,285)])]:
        for dx, crown in stems:
            palms.append(wrapped(x+dx,palm(rng.randrange(459,483),crown,rng.uniform(-30,33),rng)))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="4096" height="512" viewBox="0 0 4096 512">'
            f'<g fill="#d7dade" opacity=".40">{far}</g><g fill="#91969e" opacity=".66">{mid}</g>'
            f'<g fill="#5a6068" opacity=".82">{"".join(palms)}</g></svg>')


def horizon():
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        html, png = root/'art.html', root/'shot.png'
        html.write_text('<style>*{margin:0;background:transparent;overflow:hidden}svg{display:block}</style>'+skyline_svg())
        node = shutil.which('node')
        captured = False
        if node and Path(PLAYWRIGHT).is_dir():
            script = """
const [modulePath, executablePath, url, path] = process.argv.slice(1);
(async () => {
  const browser = await require(modulePath).chromium.launch({executablePath});
  try {
    const page = await browser.newPage({viewport:{width:4096,height:512},deviceScaleFactor:1});
    await page.goto(url);
    await page.screenshot({path,omitBackground:true});
  } finally { await browser.close(); }
})().catch(e => {console.error(e);process.exitCode=1;});
"""
            result = subprocess.run([node,'-e',script,PLAYWRIGHT,CHROME,html.as_uri(),str(png)])
            captured = result.returncode == 0 and png.is_file()
        if not captured:
            subprocess.run([CHROME,'--headless=new','--default-background-color=00000000',
                            '--window-size=4096,512','--force-device-scale-factor=1','--hide-scrollbars',
                            f'--user-data-dir={root}/profile',f'--screenshot={png}',html.as_uri()],check=True)
        pixels = np.array(Image.open(png).convert('RGBA'))
    assert pixels.shape == (512,W,4)
    pixels[:,:,3] = np.rint(pixels[:,:,3]*smooth((511-np.arange(512)[:,None])/81))
    pixels[pixels[:,:,3]==0] = 0
    return Image.fromarray(pixels)


def stone():
    y,x = np.ogrid[:2048,:2048]
    x,y = (x+.5)/2048,(y+.5)/2048
    r = np.hypot(x-.5,y-.5)*2048
    warp = noise(x,y,8,7,28)
    flow = noise(x+.025*warp,y+.019*np.sin(TAU*x),13,63,41)
    tone = (226-12*smooth(r/1400)+1.3*warp+1.65*flow+
            1.55*noise(x,y,180,192,55)-1.4*np.exp(-12*abs(flow+.2*warp)))
    field = Image.fromarray(np.rint(tone).astype('uint8'))
    pen = ImageDraw.Draw(field)
    rng = random.Random(198)
    for _ in range(12000):
        a,b = rng.randrange(2048),rng.randrange(2048)
        pen.polygon([(a,b),(a+rng.randrange(1,5),b-1),(a+1,b+2)],
                    fill=field.getpixel((a,b))+rng.choice([-4,-3,3,4]))
    tone = np.asarray(field).astype('f')
    # Blend the outermost grain across the repeat boundary.
    margin = 8
    correction = (tone[:,0]-tone[:,-1])[:,None]*.5
    weight = smooth(1-np.arange(margin)/margin)
    tone[:,:margin] -= correction*weight
    tone[:,-margin:] += correction*weight[::-1]
    theta = np.arctan2(y-.5,x-.5)
    for radius in (146,158,475,846,858):
        tone -= 11*np.maximum(0,1-abs(r-radius)/1.15)
        tone += 2.5*np.maximum(0,1-abs(r-radius-1.45))
    tick = (theta*72/TAU+.5)%1-.5
    length = np.where(np.rint(theta*72/TAU).astype(int)%9==0,21,7)
    tone -= 11*smooth((846-r))*smooth(r-846+length)*np.maximum(0,1-abs(tick)*TAU*r/72)
    return Image.fromarray(np.rint(np.stack((tone+3,tone-3,tone-17),-1)).astype('uint8'))


if __name__ == '__main__':
    for name, build in [('caribbean-clouds',clouds),('pedestal-stone',stone),('barranquilla-horizon',horizon)]:
        build().save(OUT/(name+'.png'),optimize=True,compress_level=9)
