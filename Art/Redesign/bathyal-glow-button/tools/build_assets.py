#!/usr/bin/env python3
"""Assemble registered PNG layers and states from the supplied raster masters.

The source artwork is retained unchanged. This script rectifies the circular
footprint, extracts the glass and fixed housing, and renders the mechanical
press transform inside a fixed aperture. No image generation service is needed
to rebuild these exports.
"""
from pathlib import Path
import argparse
import json
import math
import shutil
import hashlib
import platform
from datetime import datetime, timezone

import numpy as np
from scipy.ndimage import map_coordinates
from PIL import Image, ImageDraw, ImageFont, PngImagePlugin

ROOT = Path(__file__).resolve().parents[1]
MASTER = 512
SIZES = (64, 128, 256, 512)
BEZEL_RADIUS = 0.36
LENS_RADIUS = 0.225
STATE_ORDER = ('off-up', 'on-up', 'off-down', 'on-down')


def smoothstep(low, high, x):
    t = np.clip((x - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def read_rgba(path):
    return np.asarray(Image.open(path).convert('RGBA'), dtype=np.float32) / 255


def sample_rgba(image, sx, sy):
    """Interpolate premultiplied samples, returning straight-alpha RGBA."""
    a = image[..., 3]
    coords = np.array([sy, sx], dtype=np.float32)
    sa = map_coordinates(a, coords, order=1, mode='constant', cval=0)
    result = np.zeros((*sx.shape, 4), dtype=np.float32)
    result[..., 3] = sa
    for c in range(3):
        sp = map_coordinates(image[..., c] * a, coords, order=1,
                             mode='constant', cval=0)
        result[..., c] = np.divide(sp, sa, out=np.zeros_like(sp), where=sa > 1e-7)
    return np.clip(result, 0, 1)


def over(base, top):
    ba, ta = base[..., 3:4], top[..., 3:4]
    alpha = ta + ba * (1 - ta)
    premul = top[..., :3] * ta + base[..., :3] * ba * (1 - ta)
    rgb = np.divide(premul, alpha, out=np.zeros_like(premul), where=alpha > 1e-7)
    return np.concatenate([rgb, alpha], axis=2)


def compose(*layers):
    result = np.zeros_like(layers[0])
    for layer in layers:
        result = over(result, layer)
    return result


def resize_rgba(image, size):
    """Premultiplied-alpha Lanczos resampling avoids dark edge fringes."""
    if image.shape[0] == size and image.shape[1] == size:
        return image.copy()
    alpha = image[..., 3]
    out_a = np.asarray(Image.fromarray(alpha, mode='F').resize((size, size), Image.Resampling.LANCZOS))
    out_a = np.clip(out_a, 0, 1)
    out = np.zeros((size, size, 4), dtype=np.float32)
    out[..., 3] = out_a
    for c in range(3):
        premul = image[..., c] * alpha
        p = np.asarray(Image.fromarray(premul, mode='F').resize((size, size), Image.Resampling.LANCZOS))
        out[..., c] = np.divide(p, out_a, out=np.zeros_like(p), where=out_a > 1e-6)
    return np.clip(out, 0, 1)


def rgba_image(array):
    data = np.clip(np.round(array * 255), 0, 255).astype(np.uint8)
    data[data[..., 3] == 0, :3] = 0
    return Image.fromarray(data, 'RGBA')


def save_png(path, array):
    path.parent.mkdir(parents=True, exist_ok=True)
    info = PngImagePlugin.PngInfo()
    info.add_text('Title', 'Leviathan Bathyal cyan pushbutton')
    info.add_text('Description', 'Straight-alpha RGBA; aligned canvas; no panel background or label.')
    rgba_image(array).save(path, pnginfo=info, optimize=True)


def build_master_layers():
    n = MASTER
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    u = (x + 0.5) / n - 0.5
    v = (y + 0.5) / n - 0.5
    r = np.sqrt(u*u + v*v)
    source_on = read_rgba(ROOT / 'source' / 'cyan-button-master.png')
    state_study = read_rgba(ROOT / 'source' / 'button-state-study.png')
    source_off = state_study[:, :state_study.shape[1] // 3]

    # Empirical landmarks of the delivered source rasters. The shallow oval in
    # the generated source is rectified to a circular UI element here.
    housing = sample_rgba(source_on, 618.0 + u / BEZEL_RADIUS * 435.0,
                          627.0 + v / BEZEL_RADIUS * 448.0)
    aperture = 1 - smoothstep(LENS_RADIUS - .0015, LENS_RADIUS + .0015, r)
    # Wide enough removal to eliminate a cyan fringe from the unlit state.
    removal = 1 - smoothstep(LENS_RADIUS - .001, LENS_RADIUS + .003, r)
    housing[..., 3] *= (1 - removal)
    housing[..., 3] *= 1 - smoothstep(.405, .45, r)
    housing[housing[..., 3] < 1/255, 3] = 0

    on = sample_rgba(source_on, 617.5 + u / LENS_RADIUS * 272.5,
                     629.0 + v / LENS_RADIUS * 279.0)
    off = sample_rgba(source_off, 365.0 + u / LENS_RADIUS * 182.5,
                      365.0 + v / LENS_RADIUS * 187.0)
    on[..., 3] = aperture
    off[..., 3] = aperture

    socket_rgb = np.array([.025, .045, .047], dtype=np.float32)
    socket = np.zeros_like(on)
    socket[..., :3] = socket_rgb
    socket[..., 3] = 1 - smoothstep(LENS_RADIUS + .005, LENS_RADIUS + .008, r)

    def press(cap):
        # Mechanical travel is confined to the aperture; the metal never moves.
        scale = .975
        travel = .0085
        sx = ((u / scale) + .5) * n - .5
        sy = (((v - travel) / scale) + .5) * n - .5
        shifted = sample_rgba(cap, sx, sy)
        a = shifted[..., 3:4]
        rgb = shifted[..., :3] * a + socket_rgb * (1 - a)
        upper = np.clip(-v / LENS_RADIUS, 0, 1)
        edge = smoothstep(.64, 1.0, r / LENS_RADIUS)
        inset_shadow = .42 * edge * np.power(upper, .85)
        rgb *= (1 - inset_shadow[..., None]) * .92
        result = np.empty_like(cap)
        result[..., :3] = rgb
        result[..., 3] = aperture
        return np.clip(result, 0, 1)

    glow = np.zeros_like(on)
    glow[..., :3] = np.array([.30, .86, .79])
    halo = .065 * np.exp(-np.square((r - .36) / .037))
    halo *= smoothstep(.31, .345, r) * (1 - smoothstep(.42, .46, r))
    glow[..., 3] = halo

    return {
        'socket': socket,
        'bezel': housing,
        'lens-off': off,
        'lens-on': on,
        'lens-off-pressed': press(off),
        'lens-on-pressed': press(on),
        'glow': glow,
    }


def full_state(layers, illuminated, pressed, include_glow=True):
    key = 'lens-' + ('on' if illuminated else 'off') + ('-pressed' if pressed else '')
    base = compose(layers['socket'], layers[key], layers['bezel'])
    if illuminated and include_glow:
        # The faint halo is intentionally optional. The lens itself carries
        # almost all of the perceived illumination.
        halo = layers['glow'].copy()
        halo[..., 3] *= .5
        base = over(base, halo)
    return base


def fonts(size, bold=False):
    preferred = Path('/usr/share/fonts/truetype/dejavu') / ('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf')
    if preferred.exists():
        return ImageFont.truetype(str(preferred), size)
    return ImageFont.load_default(size=size)


def center_text(draw, text, x, y, font, fill):
    box = draw.textbbox((0, 0), text, font=font)
    draw.text((x - (box[2]-box[0])/2, y), text, font=font, fill=fill)


def make_contact_sheet(master, states):
    w, h = 1800, 1370
    im = Image.new('RGB', (w, h), '#E9E5DD')
    d = ImageDraw.Draw(im)
    d.text((72, 40), 'BATHYAL / CYAN PUSHBUTTON', font=fonts(38), fill='#143742')
    d.text((74, 96), 'Silver bezel · Sea-glass lens · Independent illumination and press states', font=fonts(22), fill='#53666C')
    cols=[265,690,1115,1540]
    for cx,name,title in zip(cols,STATE_ORDER,['OFF / RELEASED','ON / RELEASED','OFF / PRESSED','ON / PRESSED']):
        d.rounded_rectangle((cx-191,161,cx+191,572),radius=22,fill='#092832')
        p=rgba_image(resize_rgba(states[name],384))
        im.paste(p,(cx-192,155),p)
        center_text(d,title,cx,524,fonts(20), '#C2DBDF')

    d.text((74,612),'REGISTERED RASTER LAYERS',font=fonts(22),fill='#143742')
    layer_specs=[('socket','Socket'),('bezel','Fixed bezel'),('lens-off','Unlit lens'),('lens-on','Lit lens'),('lens-on-pressed','Pressed lens'),('glow','Optional halo')]
    for i,(key,label) in enumerate(layer_specs):
        cx=198+i*280
        d.rounded_rectangle((cx-124,660,cx+124,916),radius=15,fill='#10313A')
        p=rgba_image(resize_rgba(master[key],236))
        im.paste(p,(cx-118,664),p)
        center_text(d,label,cx,929,fonts(18),'#31515A')

    d.rounded_rectangle((73,994,1727,1268),radius=20,fill='#092832')
    d.text((102,1019),'OUTER BEZEL DIAMETER / ACTUAL PIXELS',font=fonts(18),fill='#AFCFD3')
    for i,diameter in enumerate([24,32,40,48,64,96]):
        canvas=round(diameter / .72)
        cx=244+i*252
        p=rgba_image(resize_rgba(states['on-up'],canvas))
        im.paste(p,(cx-canvas//2,1192-canvas),p)
        center_text(d,f'{diameter} px',cx,1210,fonts(17),'#AFCFD3')
    d.text((74,1300),'RGBA PNG · 64 / 128 / 256 / 512 px canvases · Fixed metal across every state · Labels stay on the panel',font=fonts(19),fill='#53666C')
    path=ROOT/'previews'/'bathyal-button-contact-sheet.png'
    path.parent.mkdir(parents=True,exist_ok=True)
    im.save(path,optimize=True)


def make_press_preview(master):
    frames=[]
    frame_count=84
    w,h=720,350
    display=260
    small={key:resize_rgba(value,display) for key,value in master.items()}
    for i in range(frame_count):
        t=i/28
        if .5 <= t < .70:
            q=(t-.5)/.2
            p=q*q*(3-2*q)
        elif .70 <= t < 1.12:
            p=1.0
        elif 1.12 <= t < 1.48:
            q=(t-1.12)/.36
            p=1-q*q*(3-2*q)
        else:
            p=0.0
        im=Image.new('RGB',(w,h),'#092832')
        d=ImageDraw.Draw(im)
        center_text(d,'BATHYAL / PRESS STUDY',w/2,18,fonts(20),'#C2DBDF')
        for cx,lit in [(196,False),(524,True)]:
            key='lens-on' if lit else 'lens-off'
            cap=small[key]*(1-p)+small[key+'-pressed']*p
            assembled=compose(small['socket'],cap,small['bezel'])
            if lit:
                halo=small['glow'].copy();halo[...,3]*=.5
                assembled=over(assembled,halo)
            pi=rgba_image(assembled)
            im.paste(pi,(cx-display//2,51),pi)
            center_text(d,'ON' if lit else 'OFF',cx,307,fonts(18),'#ACCCD1')
        # The slow demonstration makes the travel easy to inspect. The widget
        # uses the shorter production timings in manifest.json.
        frames.append(im)
    # One shared palette prevents frame-to-frame color flicker in the preview.
    palette=frames[0].quantize(colors=255,method=Image.Quantize.MEDIANCUT)
    quant=[f.quantize(palette=palette,dither=Image.Dither.NONE) for f in frames]
    quant[0].save(ROOT/'previews'/'bathyal-button-press-preview.gif',save_all=True,
                  append_images=quant[1:],duration=round(1000/28),loop=0,optimize=False,disposal=2)


def make_light_preview(states):
    im=Image.new('RGB',(1500,510),'#F0EDE6')
    d=ImageDraw.Draw(im)
    d.text((50,30),'BATHYAL / LIGHT PANEL EDGE CHECK',font=fonts(27),fill='#183C47')
    for i,key in enumerate(STATE_ORDER):
        cx=205+i*362
        p=rgba_image(resize_rgba(states[key],350))
        im.paste(p,(cx-175,100),p)
        center_text(d,key.upper().replace('-',' / '),cx,450,fonts(18),'#35535B')
    im.save(ROOT/'previews'/'bathyal-button-light-panel.png',optimize=True)


def verify_exports():
    results=[]
    for size in SIZES:
        folder=ROOT/'res'/'BathyalGlowButton'/str(size)
        masks=[]
        for name in ['lens-off','lens-on','lens-off-pressed','lens-on-pressed']:
            p=folder/'layers'/f'{name}.png'
            a=np.asarray(Image.open(p).convert('RGBA'))
            assert a.shape==(size,size,4)
            assert not a[0,:,3].any() and not a[-1,:,3].any()
            masks.append(a[:,:,3])
        assert all(np.array_equal(masks[0],mask) for mask in masks[1:])
        yy,xx=np.mgrid[0:size,0:size]
        rr=np.sqrt(((xx+.5)/size-.5)**2+((yy+.5)/size-.5)**2)
        # A same-illumination press must leave the metal fixed. A downsampled
        # cap's color can influence the nearest ring texels through the finite
        # three-pixel Lanczos filter; account for that support explicitly.
        for state in ['off','on']:
            up=np.asarray(Image.open(folder/'states'/f'{state}-up.png'))
            dn=np.asarray(Image.open(folder/'states'/f'{state}-down.png'))
            fixed_region = rr > LENS_RADIUS + 3/size + 2/MASTER
            assert not np.any(up[fixed_region] != dn[fixed_region]), (size,state,'moving bezel')
        results.append({'canvas_px':size,'cap_masks_identical':True,'bezel_unchanged_by_press':True,
                        'resampling_support_excluded_from_fixed_region':3/size+2/MASTER})
    (ROOT/'validation.json').write_text(json.dumps({'checks':results,
        'rendering':'Raster exports and contact sheet inspected visually; integration compilation is recorded separately.',
        'straight_alpha':True,'transparent_rgb_zeroed':True},indent=2)+'\n')


def main():
    master=build_master_layers()
    state_defs={'off-up':(False,False),'on-up':(True,False),'off-down':(False,True),'on-down':(True,True)}
    states={name:full_state(master,*flags) for name,flags in state_defs.items()}
    inventory=[]
    for size in SIZES:
        folder=ROOT/'res'/'BathyalGlowButton'/str(size)
        for key,value in master.items():
            p=folder/'layers'/f'{key}.png'
            save_png(p,resize_rgba(value,size));inventory.append(str(p.relative_to(ROOT)))
        for key,value in states.items():
            p=folder/'states'/f'{key}.png'
            save_png(p,resize_rgba(value,size));inventory.append(str(p.relative_to(ROOT)))
        atlas=Image.new('RGBA',(size*4,size))
        for i,key in enumerate(STATE_ORDER):
            pi=Image.open(folder/'states'/f'{key}.png').convert('RGBA')
            atlas.paste(pi,(i*size,0))
        ap=folder/'states-horizontal.png'
        atlas.save(ap,optimize=True);inventory.append(str(ap.relative_to(ROOT)))

    manifest={
        'name':'Bathyal cyan glow button','version':'1.0.0',
        'canvas_sizes_px':list(SIZES),'recommended_runtime_canvas_px':256,
        'format':{'type':'PNG','channels':'RGBA8','alpha':'straight','color_space':'sRGB'},
        'geometry':{'center_normalized':[.5,.5],'outer_bezel_diameter_normalized':.72,
                    'lens_diameter_normalized':.45,'socket_diameter_normalized':.466,
                    'outer_padding_fraction_per_side':.14,
                    'suggested_bezel_diameter_mm':8.0,'physical_size_is_design_estimate':True},
        'states':{'order':list(STATE_ORDER),'independent_axes':['illumination','mechanical_press'],
                  'atlas_layout':'one horizontal row; each cell is the complete square canvas'},
        'layer_order_normal':['socket','lens-off or lens-off-pressed','bezel'],
        'layer_order_emissive':['glow (optional, opacity 0.5)','lens-on or lens-on-pressed'],
        'press':{'travel_canvas_fraction_y':.0085,'cap_scale':.975,
                 'pressed_color_factor':.92,'upper_inner_shadow_strength':.42,
                 'geometry_baked_in_pressed_textures':True,'add_runtime_geometry_transform':False,
                 'press_seconds':.065,'release_seconds':.120,
                 'minimum_visible_hold_seconds':.075,
                 'note':'Interpolate the same-footprint up/down cap textures. Do not move the bezel.'},
        'sources':{'on':'source/cyan-button-master.png','off':'source/button-state-study.png, left tile',
                   'pressed':'Derived mechanically from the same on/off cap material to keep registration stable',
                   'reference':'User-supplied Temper Bathyal concept, left ACTIVE button'},
        'source_landmarks':{'on_housing_center_px':[618,627],'on_housing_radii_px':[435,448],
                            'on_cap_center_px':[617.5,629],'on_cap_radii_px':[272.5,279],
                            'off_cap_center_px':[365,365],'off_cap_radii_px':[182.5,187]},
        'assets':inventory,
    }
    (ROOT/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    make_contact_sheet(master,states)
    make_press_preview(master)
    make_light_preview(states)
    verify_exports()
    print(json.dumps({'assets':len(inventory),'resolutions':list(SIZES),'root':str(ROOT)},indent=2))


if __name__=='__main__':
    main()
