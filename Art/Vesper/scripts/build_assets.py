#!/usr/bin/env python3
"""Build VESPER's deterministic panel layers around the supplied raster art.

Pillow and fontTools are used for UI asset assembly and typography. Inkscape
renders existing vector controls; no generated artwork is painted or recolored.
"""
from __future__ import annotations
import argparse, base64, csv, hashlib, io, json, math, os, shutil, subprocess, tempfile
from pathlib import Path
from xml.sax.saxutils import escape
from PIL import Image, ImageDraw, ImageFont
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.svgPathPen import SVGPathPen

ROOT = Path(__file__).resolve().parents[1]
W, H = 300, 380
MM = 25.4 / 75
SCALE = 4
FONT = ROOT / 'source/fonts/Rubik-VariableFont_wght.ttf'
SVG_HEAD = '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" width="101.6mm" height="128.693333333mm" viewBox="0 0 300 380">'

def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')

def save_png(im, path, **kwargs):
    # Buffer before publishing so readers never see a partly-written image.
    buf=io.BytesIO()
    im.save(buf,format='PNG',**kwargs)
    encoded=buf.getvalue()
    temporary=path.with_suffix(path.suffix+'.building')
    assert temporary.write_bytes(encoded)==len(encoded)
    os.replace(temporary,path)


def svg_to_png(src, dst, width, height):
    dst.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(['inkscape', str(src), '--export-type=png', '--export-filename='+str(dst),
                    '--export-width='+str(width), '--export-height='+str(height)],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)

def font_paths(text, x, y, size, weight=500, tracking=0, fill='#fff', anchor='middle', gid=None):
    f = FONTS[weight]
    gs = f.getGlyphSet()
    cm = f.getBestCmap()
    units = f['head'].unitsPerEm
    scale = size / units
    glyphs = [cm.get(ord(ch), '.notdef') for ch in text]
    widths = [f['hmtx'][g][0] * scale for g in glyphs]
    total = sum(widths) + max(0, len(text)-1) * tracking
    at = x-total/2 if anchor == 'middle' else (x-total if anchor == 'end' else x)
    out = [f'<g fill="{fill}"'+(f' id="{gid}"' if gid else '')+f' aria-label="{escape(text)}">']
    for glyph, adv in zip(glyphs, widths):
        pen = SVGPathPen(gs)
        gs[glyph].draw(pen)
        d = pen.getCommands()
        if d:
            out.append(f'<path d="{d}" transform="translate({at:.5f},{y:.5f}) scale({scale:.7f},-{scale:.7f})"/>')
        at += adv + tracking
    out.append('</g>')
    return ''.join(out)

def text_node(t, fill):
    return (f'<text x="{t["x"]}" y="{t["y"]}" text-anchor="{t.get("anchor","middle")}" '
            f'font-family="Rubik" font-size="{t["size"]}" font-weight="{t.get("weight",500)}" '
            f'letter-spacing="{t.get("tracking",0)}" fill="{fill}">{escape(t["text"])}</text>')

def labels(theme, data, outlined=True):
    dark = theme == 'dark'
    colors = {'ink':'#e7eef7' if dark else '#172336',
              'muted':'#aec3d6' if dark else '#35485f',
              'cyan':'#77e8ed' if dark else '#09647a',
              'violet':'#c9b9f2' if dark else '#574077',
              'gold':'#e2c486' if dark else '#67552d'}
    parts = [SVG_HEAD]
    # Structural bays are authored in the raster from the exact layout guide.
    # These small vector brackets make the two stereo pairs unambiguous.
    parts += [f'<path d="M65.5 350v1.4h63v-1.4" fill="none" stroke="{colors["violet"]}" stroke-width="0.5"/>',
              f'<path d="M171.5 350v1.4h63v-1.4" fill="none" stroke="{colors["cyan"]}" stroke-width="0.5"/>']
    for i,t in enumerate(data['labels']):
        fill=colors[t.get('color','ink')]
        if outlined:
            parts.append(font_paths(t['text'],t['x'],t['y'],t['size'],t.get('weight',500),t.get('tracking',0),fill,t.get('anchor','middle'),f'label_{i}'))
        else:
            parts.append(text_node(t,fill))
    parts.append('</svg>')
    return ''.join(parts)

def composite_at(canvas, asset, cx, cy, width, height=None, angle=0):
    height = width if height is None else height
    im = asset.resize((round(width*SCALE),round(height*SCALE)),Image.Resampling.LANCZOS)
    if angle:
        # Existing rotating SVG caps are UI components, not generated artwork.
        im = im.rotate(-angle,Image.Resampling.BICUBIC,expand=False)
    canvas.alpha_composite(im,(round((cx-width/2)*SCALE),round((cy-height/2)*SCALE)))

def ui_arc(draw, cx,cy,radius,start,end,color,width):
    n=max(2,int(abs(end-start)*0.7))
    points=[]
    for i in range(n+1):
        a=math.radians(start+(end-start)*i/n-90)
        points.append(((cx+radius*math.sin(a+math.pi/2))*SCALE,(cy-radius*math.cos(a+math.pi/2))*SCALE))
    # Simpler standard polar angle with zero up, positive clockwise.
    points=[((cx+radius*math.sin(math.radians(start+(end-start)*i/n)))*SCALE,
             (cy-radius*math.cos(math.radians(start+(end-start)*i/n)))*SCALE) for i in range(n+1)]
    draw.line(points,fill=color,width=max(1,round(width*SCALE)),joint='curve')

def render_controls(data, cached):
    im=Image.new('RGBA',(W*SCALE,H*SCALE))
    d=ImageDraw.Draw(im)
    for c in data['components']:
        x,y=c['x_px'],c['y_px']
        typ=c['widget']
        v=c.get('preview_normalized',.5)
        if typ=='LeviathanHaloKnob2':
            composite_at(im,cached['HaloKnob2Back.svg'],x,y,46)
            d=ImageDraw.Draw(im)
            for k in range(25):
                a=-149.4+k*298.8/25
                col=(34,217,231,255) if k/24<=v else (119,75,173,230)
                ui_arc(d,x,y,20.05,a+1.2,a+9.7,col,2.1)
            composite_at(im,cached['HaloKnobCenter.svg'],x,y,46,angle=-149.4+298.8*v)
        elif typ=='Eclipse2Knob':
            composite_at(im,cached['Eclipse2KnobShadow.svg'],x,y,34)
            d=ImageDraw.Draw(im)
            for k in range(25):
                a=math.radians(-149.4+k*298.8/24)
                xx=x+14.4*math.sin(a); yy=y-14.4*math.cos(a)
                active=(min(.5,v)<=k/24<=max(.5,v)) if c.get('bipolar') else k/24<=v
                r=.60*SCALE
                d.ellipse((xx*SCALE-r,yy*SCALE-r,xx*SCALE+r,yy*SCALE+r),fill=(237,193,85,255) if active else (111,94,56,175))
            # Runtime cap scales its authored 40-unit SVG to .70 of the 34px box.
            composite_at(im,cached['Eclipse2Knob.svg'],x,y,23.8,angle=-149.4+298.8*v)
        elif typ=='BipolarDarkTinyClockworkGearKnob':
            composite_at(im,cached['gear_knob_shadow.svg'],x,y,24)
            composite_at(im,cached['gear_knob_tiny_dark.svg'],x,y,24,angle=-144+288*v)
            d=ImageDraw.Draw(im)
            ui_arc(d,x,y,11.1,0,(-144+288*v),(230,178,79,240),.6)
        elif typ in ('Magitek2InputJack','Magitek2OutputJack'):
            f='magitek2_'+('input' if c['kind']=='input' else 'output')+'_shadow_340.png'
            composite_at(im,cached[f],x,y,32.5)
        elif typ=='GoldButton':
            r=12*SCALE
            d.ellipse((x*SCALE-r,y*SCALE-r,x*SCALE+r,y*SCALE+r),fill=(4,8,12,255),outline=(97,83,49,255),width=round(1.2*SCALE))
            composite_at(im,cached['gold_button.svg'],x,y,20.8)
        elif c['kind']=='light':
            r=3.1*SCALE
            d.ellipse((x*SCALE-r,y*SCALE-r,x*SCALE+r,y*SCALE+r),fill=(1,5,10,255),outline=(57,66,74,255),width=2)
            r=1.65*SCALE
            d.ellipse((x*SCALE-r,y*SCALE-r,x*SCALE+r,y*SCALE+r),fill=tuple(c.get('preview_rgba',[75,223,231,255])))
        elif typ=='CyanOrbScrew':
            composite_at(im,cached['cyan_underlay.png'],x,y,13.5)
            composite_at(im,cached['cyan_orb.png'],x,y,13.5)
        d=ImageDraw.Draw(im)
    # Authentic narrow Leviathan wordmark, separate from background art.
    bx,by,bw,bh=data['branding']['logo_rect_px']
    composite_at(im,cached['Leviathan_Logo.png'],bx+bw/2,by+bh/2,bw,bh)
    return im

def render_field(canvas, data, t=1.65, reverse=False):
    """Illustrative sample using the runtime contour geometry and stereo palette."""
    x,y,w,h=data['display']['rect_px']; cx=x+w/2; cy=y+h/2
    layer=Image.new('RGBA',canvas.size);d=ImageDraw.Draw(layer)
    d.ellipse(((cx-w*.489)*SCALE,(cy-h*.478)*SCALE,(cx+w*.489)*SCALE,(cy+h*.478)*SCALE),fill=(2,7,13,255))
    for i in range(1,4):
        rx=w*(.12+.095*i);ry=h*(.105+.083*i)
        d.ellipse(((cx-rx)*SCALE,(cy-ry)*SCALE,(cx+rx)*SCALE,(cy+ry)*SCALE),outline=(50,82,103,25),width=2)
    values={c['id']:c.get('preview_normalized',.5) for c in data['components'] if c['kind']=='param'}
    size=values['SIZE_PARAM'];depth=2*values['DEPTH_PARAM']-1
    rx=w*(.315+.115*size);ry=h*(.285+.125*size)
    for ring,radius in enumerate([.20,.37,.54,.72,.90,1.]):
        strength=.78*(1-ring*.11)
        for half in range(2):
            pts=[]
            for j in range(33):
                i=(16+half*32+j)%64;a=i*2*math.pi/64
                hm0=math.cos(2*a);hm1=math.sin(3*a)
                motion=math.sin(t)*hm0+math.cos(t)*hm1
                rr=max(0,min(1,radius+depth*.11*radius*(1-radius)*motion))
                wall=.97+.018*hm0-.012*hm1
                pts.append(((cx+math.cos(a)*rx*rr*wall)*SCALE,(cy+math.sin(a)*ry*rr*wall)*SCALE))
            raw=math.sqrt(strength)*(.08+.78*math.sqrt(.5 if half==0 else .37))
            opacity=.95*math.sqrt(raw) if ring<5 else .11
            rgb=(26,214,250) if half==0 else (161,94,255)
            if ring<5:d.line(pts,fill=rgb+(int(opacity*30),),width=round(3*SCALE),joint='curve')
            d.line(pts,fill=rgb+(int(opacity*255),),width=round(.85*SCALE),joint='curve')
    for xx,color in [(cx-w*.014,(161,232,255,190)),(cx+w*.014,(194,164,255,155)),(x+w*.12,(31,224,255,135)),(x+w*.88,(171,102,255,123))]:
        r=1.3*SCALE
        d.ellipse((xx*SCALE-r,cy*SCALE-r,xx*SCALE+r,cy*SCALE+r),fill=color)
    canvas.alpha_composite(layer)


def generate(data):
    global FONTS
    base=TTFont(FONT)
    FONTS={weight:instantiateVariableFont(base,{'wght':weight},inplace=False) for weight in [400,500,600]}
    cache=ROOT/'preview/component-cache'
    cache.mkdir(parents=True,exist_ok=True)
    cached={}
    for p in sorted((ROOT/'res/icon').iterdir()):
        if p.suffix=='.svg':
            out=cache/(p.stem+'.png')
            if not out.exists(): svg_to_png(p,out,256,256)
            cached[p.name]=Image.open(out).convert('RGBA')
        elif p.suffix=='.png': cached[p.name]=Image.open(p).convert('RGBA')
    control=render_controls(data,cached)
    save_png(control,ROOT/'preview/Vesper-controls-overlay-4x.png')
    for theme,original in [('dark','obsidian'),('light','pearl')]:
        art=Image.open(ROOT/f'source/Vesper-{original}-generated.png').convert('RGB')
        for scale in [1,2,4]:
            save_png(art.resize((W*scale,H*scale),Image.Resampling.LANCZOS),ROOT/f'res/vesper/Vesper-{theme}-{scale}x.png',optimize=True)
        label_svg=ROOT/f'res/vesper/Vesper-labels-{theme}.svg'
        write(label_svg,labels(theme,data))
        svg_to_png(label_svg,ROOT/f'preview/Vesper-labels-{theme}-4x.png',W*SCALE,H*SCALE)
        label=Image.open(ROOT/f'preview/Vesper-labels-{theme}-4x.png').convert('RGBA')
        baseim=art.resize((W*SCALE,H*SCALE),Image.Resampling.LANCZOS).convert('RGBA')
        panel=baseim.copy(); panel.alpha_composite(label)
        save_png(panel.convert('RGB'),ROOT/f'preview/Vesper-panel-{theme}.png')
        assembled=baseim.copy(); render_field(assembled,data); assembled.alpha_composite(control); assembled.alpha_composite(label)
        save_png(assembled.convert('RGB'),ROOT/f'preview/Vesper-assembled-{theme}-4x.png',optimize=True)
        for scale in [1,2]:
            save_png(assembled.resize((W*scale,H*scale),Image.Resampling.LANCZOS).convert('RGB'),ROOT/f'preview/Vesper-assembled-{theme}-{scale}x.png',optimize=True)
        master=[SVG_HEAD,f'<image x="0" y="0" width="300" height="380" href="Vesper-{original}-generated.png"/>',
                labels(theme,data,outlined=False).split('>',1)[1].rsplit('</svg>',1)[0],
                '<g id="components" style="display:none">']
        for c in data['components']:
            master.append(f'<circle id="{c["id"]}" cx="{c["x_px"]}" cy="{c["y_px"]}" r="1"/>')
        xx,yy,ww,hh=data['display']['rect_px']
        master.append(f'<rect id="ECHO_FIELD" x="{xx}" y="{yy}" width="{ww}" height="{hh}"/>')
        master.append('</g></svg>')
        write(ROOT/f'source/Vesper-editable-{theme}.svg',''.join(master))
    # Export the center-coordinate layout as a simple handoff CSV.
    with (ROOT/'layout/Vesper-layout.csv').open('w',newline='',encoding='utf-8') as f:
        cols=['id','kind','label','x_px','y_px','x_mm','y_mm','width_px','height_px','widget','bipolar']
        writer=csv.DictWriter(f,cols,extrasaction='ignore');writer.writeheader()
        for c in data['components']:
            row=dict(c,x_mm=round(c['x_px']*MM,6),y_mm=round(c['y_px']*MM,6));writer.writerow(row)
    # Stable data-only C++ anchors; no persistent processor IDs are introduced.
    hp=['#pragma once','#include <rack.hpp>','namespace vesper_ui { namespace layout {',
        'constexpr float WIDTH = 300.f;','constexpr float HEIGHT = 380.f;','constexpr int HP = 20;']
    for c in data['components']:
        hp.append(f'inline rack::math::Vec {c["id"]}() {{ return rack::math::Vec({c["x_px"]}.f, {c["y_px"]}.f); }}')
    def cppfloat(v):
        s=format(float(v),'.10g')
        return (s if '.' in s or 'e' in s else s+'.0')+'f'
    ex,ey,ew,eh=data['display']['rect_px']
    bx,by,bw,bh=data['branding']['logo_rect_px']
    hp += ['inline rack::math::Rect echoField() { return {{'+cppfloat(ex)+','+cppfloat(ey)+'},{'+cppfloat(ew)+','+cppfloat(eh)+'}}; }',
           'inline rack::math::Rect brandingLogo() { return {{'+cppfloat(bx)+','+cppfloat(by)+'},{'+cppfloat(bw)+','+cppfloat(bh)+'}}; }',
           '}} // namespace vesper_ui::layout','']
    write(ROOT/'src/vesper/VesperLayout.hpp','\n'.join(hp))
    # Placement preview adds explicit hit bounds, useful without a running Rack.
    placement=Image.open(ROOT/'preview/Vesper-assembled-dark-4x.png').convert('RGBA')
    pd=ImageDraw.Draw(placement)
    for c in data['components']:
        x,y=c['x_px'],c['y_px']; w,h=c['width_px'],c['height_px']
        pd.rectangle(((x-w/2)*SCALE,(y-h/2)*SCALE,(x+w/2)*SCALE,(y+h/2)*SCALE),outline=(255,88,96,200),width=2)
        pd.line(((x-2)*SCALE,y*SCALE,(x+2)*SCALE,y*SCALE),fill=(255,240,100,255),width=2)
        pd.line((x*SCALE,(y-2)*SCALE,x*SCALE,(y+2)*SCALE),fill=(255,240,100,255),width=2)
    save_png(placement,ROOT/'preview/Vesper-placement-map.png')

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.parse_args()
    data=json.loads((ROOT/'layout/Vesper-layout.json').read_text())
    generate(data)
    print('Built VESPER texture exports, outlined labels, authentic-control previews, CSV, and C++ anchors.')
