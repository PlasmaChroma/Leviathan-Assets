#!/usr/bin/env python3
"""Compose a review board from completed UI previews; no art is repainted."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[1]
fontpath=ROOT/'source/fonts/Rubik-VariableFont_wght.ttf'
def font(size):return ImageFont.truetype(str(fontpath),size)
im=Image.new('RGB',(1440,1060),'#0b111c');d=ImageDraw.Draw(im)
d.text((72,42),'VESPER',font=font(44),fill='#e9eff7')
d.text((73,100),'LEVIATHAN PRO  /  STEREO REVERB  /  HYBRID 03',font=font(15),fill='#a4b5cc')
d.text((1368,73),'20 HP',anchor='ra',font=font(17),fill='#b9c8db')
d.line((72,133,1368,133),fill='#263347',width=1)
for theme,x in [('dark',72),('light',768)]:
 p=Image.open(ROOT/f'preview/Vesper-assembled-{theme}-2x.png').convert('RGB')
 im.paste(p,(x,164))
 label='OBSIDIAN' if theme=='dark' else 'PEARL'
 d.text((x,950),label,font=font(18),fill='#e3eaf4')
 d.text((x,980),'Flowing graphite · recessed circuit windows' if theme=='dark' else 'Pearl titanium · the same continuous form',font=font(14),fill='#8c9fb9')
d.text((72,1030),'Fluid front surface · restrained inner detail · established stereo layout · display in demonstration state',font=font(12),fill='#7f93ac')
im.save(ROOT/'preview/Vesper-comparison.png',optimize=True)
print('Wrote preview/Vesper-comparison.png')
