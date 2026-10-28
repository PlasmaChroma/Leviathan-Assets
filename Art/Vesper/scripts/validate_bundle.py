#!/usr/bin/env python3
"""Validate the deliverable's actual geometry, texture, SVG and asset contracts."""
import hashlib,json,math,re,sys,xml.etree.ElementTree as ET
from pathlib import Path
from collections import Counter
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
data=json.loads((ROOT/'layout/Vesper-layout.json').read_text())
errors=[];notes=[]
def check(value,message):
 if not value:errors.append(message)
components=data['components'];counts=Counter(c['kind'] for c in components)
check(counts=={'param':14,'input':12,'output':3,'light':3,'screw':4},f'Wrong inventory {counts}')
check(len({c['id'] for c in components})==len(components),'Duplicate IDs')
check(data['hp']==20 and data['panel']['width_px']==300 and data['panel']['height_px']==380,'Wrong Rack footprint')
for c in components:
 check(0<=c['x_px']-c['width_px']/2 and c['x_px']+c['width_px']/2<=300,f'{c["id"]} crosses a panel edge')
 check(0<=c['y_px']-c['height_px']/2 and c['y_px']+c['height_px']/2<=380,f'{c["id"]} crosses a panel edge')
 check(abs(c['x_mm']-c['x_px']*25.4/75)<1e-5 and abs(c['y_mm']-c['y_px']*25.4/75)<1e-5,f'{c["id"]} has inconsistent px/mm')
for i,a in enumerate(components):
 for b in components[i+1:]:
  distance=math.hypot(a['x_px']-b['x_px'],a['y_px']-b['y_px'])
  check(distance>=(a['width_px']+b['width_px'])/2,f'Overlapping logical controls {a["id"]}/{b["id"]}')
for theme in ['dark','light']:
 for scale in [1,2,4]:
  p=ROOT/f'res/vesper/Vesper-{theme}-{scale}x.png'
  with Image.open(p) as im:
   check(im.size==(300*scale,380*scale),f'Wrong texture dimensions {p.name}')
   check(im.mode in ('RGB','RGBA'),f'Indexed runtime background {p.name}')
   im.verify()
 p=ROOT/f'res/vesper/Vesper-labels-{theme}.svg'
 doc=ET.parse(p).getroot()
 check(doc.attrib.get('viewBox')=='0 0 300 380','Wrong SVG viewBox')
 tags=Counter(n.tag.rsplit('}',1)[-1] for n in doc.iter())
 check(tags.get('path',0)>100,'Labels have too few outlined paths')
 check(not any(tags.get(k,0) for k in ['text','image','filter','foreignObject']),'Unsupported node in runtime label SVG')
 for scale in [1,2,4]:
  with Image.open(ROOT/f'preview/Vesper-assembled-{theme}-{scale}x.png') as im:im.verify()
for asset in json.loads((ROOT/'source/PROVENANCE.json').read_text())['reused_assets']:
 p=ROOT/asset['path']
 check(hashlib.sha256(p.read_bytes()).hexdigest()==asset['sha256'],f'Original component altered: {p}')
check(all(not c.get('momentary',False) or c['id']=='REVERSE_PARAM' for c in components),'Unexpected momentary control')
bipolar={c['id'] for c in components if c.get('bipolar')}
check(bipolar=={'DEPTH_PARAM','TILT_PARAM','SIZE_CV_AMOUNT_PARAM','DEPTH_CV_AMOUNT_PARAM','TILT_CV_AMOUNT_PARAM','DECAY_CV_AMOUNT_PARAM'},'Bipolar inventory mismatch')
check(data['display']['rect_px']==[84,38,132,66],'Unexpected display geometry')
for name in ['VesperPanel.hpp','VesperEchoField.hpp','VesperLayout.hpp']:
 check((ROOT/'src/vesper'/name).is_file(),f'Missing header {name}')
for p in ROOT.rglob('*'):
 if p.is_file() and p.suffix in ('.hpp','.json','.csv','.md','.py','.html','.svg'):
  check(re.search(r'/workspace/scratch/[0-9a-f]{8,}/',p.read_text(errors='replace')) is None,f'Nonportable workspace path in {p.relative_to(ROOT)}')
print(json.dumps({'passed':not errors,'counts':dict(counts),'checked_original_assets':15,'errors':errors},indent=2))
sys.exit(1 if errors else 0)
