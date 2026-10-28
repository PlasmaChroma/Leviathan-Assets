#!/usr/bin/env python3
"""Build an offline VESPER panel/animation review from the bundle's real assets.

Run from a delivered bundle:
  python3 scripts/build_preview.py
Or pass --bundle and --output explicitly. No network or image-editing dependency.
The JavaScript EchoMotion/contour renderer mirrors VesperEchoField.hpp; synthetic
level envelopes stand in for a host processor's audio telemetry in this demo.
"""
from __future__ import annotations
import argparse
import base64
import json
from pathlib import Path


def data_url(path: Path) -> str:
    mime = 'image/svg+xml' if path.suffix == '.svg' else 'image/png'
    return f'data:{mime};base64,' + base64.b64encode(path.read_bytes()).decode('ascii')


def build(bundle: Path, destination: Path):
    layout = json.loads((bundle / 'layout/Vesper-layout.json').read_text())
    assets = {}
    for key, rel in {
        'dark': 'res/vesper/Vesper-dark-2x.png',
        'light': 'res/vesper/Vesper-light-2x.png',
        'labels_dark': 'res/vesper/Vesper-labels-dark.svg',
        'labels_light': 'res/vesper/Vesper-labels-light.svg',
    }.items():
        assets[key] = data_url(bundle / rel)
    for filename in ['HaloKnob2Back', 'HaloKnobCenter', 'Eclipse2Knob',
                     'Eclipse2KnobShadow', 'gear_knob_tiny_dark',
                     'gear_knob_shadow', 'gold_button']:
        assets[filename] = data_url(bundle / f'preview/component-cache/{filename}.png')
    for filename in ['cyan_orb', 'cyan_underlay', 'Leviathan_Logo',
                     'magitek2_input_shadow_340', 'magitek2_output_shadow_340']:
        assets[filename] = data_url(bundle / f'res/icon/{filename}.png')
    html = TEMPLATE.replace('__LAYOUT__', json.dumps(layout, separators=(',', ':')))
    html = html.replace('__ASSETS__', json.dumps(assets, separators=(',', ':')))
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(html, encoding='utf-8')
    print(f'Built {destination} ({destination.stat().st_size:,} bytes)')


TEMPLATE = r'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="dark light">
<title>VESPER — Leviathan Pro · Interactive panel study</title>
<style>
:root{--page:#070c12;--card:#101923;--border:#263541;--text:#e9f0f6;--soft:#a6b7c6;--quiet:#6f879a;--cyan:#69dbe4;--violet:#b59aee;--gold:#e5c27c;--field:#101b25}
*{box-sizing:border-box}html{min-height:100%;background:var(--page)}body{margin:0;background:radial-gradient(ellipse at 27% 22%,#112a3540 0,transparent 55%),var(--page);color:var(--text);font:14px/1.5 ui-sans-serif,system-ui,-apple-system,"Segoe UI",sans-serif;transition:background .22s,color .22s}body.pearl{--page:#e6eaf0;--card:#f5f6f8;--border:#c9d1da;--text:#172637;--soft:#4c6274;--quiet:#62778a;--cyan:#087386;--violet:#7952a7;--gold:#8b6624;--field:#e8edf2}
button,input,select{font:inherit}button,select{color:inherit}button{cursor:pointer}button:focus-visible,input:focus-visible,select:focus-visible{outline:2px solid var(--cyan);outline-offset:4px}button:disabled{cursor:wait}.shell{max-width:1060px;margin:auto;padding:34px 28px 25px}header{display:flex;justify-content:space-between;gap:24px;align-items:center;margin:0 0 23px}.eyebrow{font-size:10px;letter-spacing:2.4px;font-weight:650;color:var(--cyan);text-transform:uppercase}.heading{font-size:15px;color:var(--soft);letter-spacing:.04em;margin-top:6px}.stamp{font-size:10px;color:var(--quiet);letter-spacing:1.6px;text-transform:uppercase;text-align:right;white-space:nowrap}.study{display:grid;grid-template-columns:minmax(300px,600px) minmax(264px,1fr);gap:36px;align-items:start}.panel-wrap{position:relative;width:100%;max-width:600px}.panel{position:relative;width:100%;aspect-ratio:300/380;box-shadow:0 14px 48px #0005,0 0 0 1px #84949e38;background:#03080c;border-radius:3px;overflow:hidden;touch-action:none;user-select:none}.panel>img,.panel>canvas{position:absolute;inset:0;display:block;width:100%;height:100%}.panel>.labels{pointer-events:none}.panel canvas{cursor:default}.panel-note{margin:14px 2px 0;color:var(--quiet);font-size:11px;line-height:1.6}.aside{padding-top:1px}h1{font-size:29px;letter-spacing:-.6px;font-weight:520;line-height:1.18;margin:0 0 11px}.intro{color:var(--soft);font-size:13px;line-height:1.7;margin:0 0 23px}.card{border:1px solid var(--border);border-radius:12px;background:var(--card);padding:17px;margin-top:14px}.card-title{font-size:9px;text-transform:uppercase;letter-spacing:1.7px;color:var(--quiet);font-weight:650;margin-bottom:12px}.seg{display:flex;padding:3px;border:1px solid var(--border);border-radius:9px;background:var(--page);gap:3px}.seg button{flex:1;border:0;background:transparent;border-radius:6px;padding:8px 6px;color:var(--soft);font-size:12px;font-weight:550;transition:.16s}.seg button[aria-pressed=true]{background:var(--field);color:var(--text);box-shadow:0 1px 4px #0002}.swatch{display:inline-block;width:8px;height:8px;vertical-align:1px;border-radius:50%;margin-right:6px;background:#172633;border:1px solid #7892a6}.swatch.light{background:#e1e5e9;border-color:#a7b2bc}.demo-options{display:grid;grid-template-columns:repeat(3,1fr);gap:5px}.demo-options button{background:var(--field);color:var(--soft);border:1px solid transparent;border-radius:7px;padding:8px 3px;font-size:11px}.demo-options button[aria-pressed=true]{color:var(--cyan);border-color:var(--cyan)}.sliders{margin-top:17px}.slider-row{margin-top:13px}.slider-head{display:flex;justify-content:space-between;align-items:baseline;font-size:12px}.slider-head output{font-variant-numeric:tabular-nums;color:var(--cyan);font-size:11px;min-width:62px;text-align:right}.slider-row small{font-size:10px;color:var(--quiet);display:block;margin-top:1px}input[type=range]{width:100%;height:18px;margin:6px 0 0;accent-color:var(--cyan);cursor:ew-resize;background:transparent}.reverse-row{display:flex;align-items:center;justify-content:space-between;border-top:1px solid var(--border);padding-top:12px;margin-top:12px;gap:10px}.reverse-label{font-size:12px}.reverse-label small{display:block;font-size:10px;color:var(--quiet)}.reverse-button{background:transparent;border:1px solid var(--border);border-radius:8px;padding:7px 11px;min-width:82px;font-size:11px}.reverse-button[aria-pressed=true]{color:var(--gold);border-color:var(--gold);background:#b88d3711}.footer-actions{display:flex;align-items:center;justify-content:space-between;margin-top:15px;gap:10px}.pause{background:var(--field);color:var(--text);border:1px solid var(--border);border-radius:7px;padding:7px 11px;font-size:11px;min-width:83px}.reduced{display:flex;gap:5px;align-items:center;color:var(--soft);font-size:10px}.reduced input{accent-color:var(--cyan);margin:0}.key{display:flex;flex-wrap:wrap;gap:12px;margin:12px 0 0;font-size:10px;color:var(--quiet)}.key i{display:inline-block;width:6px;height:6px;border-radius:50%;background:#33d6fa;margin-right:5px}.key i.violet{background:#a46cff}.key i.white{background:#b6eaff}.disclosure{font-size:10px;color:var(--quiet);line-height:1.65;margin:17px 0 0}.disclosure strong{display:block;color:var(--soft);font-weight:550}.status{display:flex;align-items:center;gap:6px;font-size:10px;letter-spacing:.3px;color:var(--soft);margin-top:17px}.status-dot{width:5px;height:5px;background:var(--cyan);border-radius:50%}.status.paused .status-dot{background:var(--quiet)}.bottom{margin-top:25px;border-top:1px solid var(--border);padding-top:13px;display:flex;justify-content:space-between;font-size:9px;letter-spacing:1px;color:var(--quiet);text-transform:uppercase}.loading{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;background:#070d14;color:#b1c6d5;font-size:12px;letter-spacing:1px}.loading.hidden{display:none}
@media(max-width:800px){.shell{padding:23px 18px}.study{grid-template-columns:minmax(280px,600px);justify-content:center;gap:28px}.aside{max-width:600px;width:100%}.aside h1{font-size:25px}.settings{display:grid;grid-template-columns:1fr 1fr;gap:14px}.settings .card{margin-top:0}.aside .intro{max-width:530px}.disclosure{margin-top:12px}.card.source{align-self:start}.bottom{margin-top:24px}.stamp{font-size:8px}.panel-wrap{margin:auto}}
@media(max-width:440px){.shell{padding:19px 12px}.settings{display:block}.settings .card{margin-top:12px}.stamp{display:none}.heading{font-size:12px}header{margin-bottom:17px}.panel-note{font-size:10px}.bottom{font-size:8px}.seg button{font-size:11px}}
@media(prefers-reduced-motion:reduce){body,button{transition:none}}
</style>
</head>
<body>
<main class="shell">
<header><div><div class="eyebrow">Leviathan Pro</div><div class="heading">VESPER / Interactive panel study</div></div><div class="stamp">Original instrument design<br>20 HP · Two finishes</div></header>
<div class="study">
<section class="panel-wrap" aria-label="Interactive VESPER panel">
 <div class="panel" id="panel"><img id="background" alt="Sculpted VESPER panel"><canvas id="panelCanvas" width="1200" height="1520" aria-label="Animated Echo Field and VESPER controls"></canvas><img id="labels" class="labels" alt="VESPER control labels"><div id="loading" class="loading">Preparing Echo Field…</div></div>
 <p class="panel-note">Drag Size, Decay, Pre-delay, Speed, or Depth on the panel. The gold button reverses contour travel. Sliders provide the same controls.</p>
</section>
<aside class="aside">
<h1>A space that<br>answers back.</h1>
<p class="intro">Follow each impulse into a luminous chamber. Size opens the field; Decay lets its traces linger. Motion bends the paths between the stereo returns.</p>
<div class="settings">
 <div class="card source"><div class="card-title">Panel finish</div><div class="seg"><button type="button" id="theme-dark" aria-pressed="true"><span class="swatch"></span>Obsidian</button><button type="button" id="theme-light" aria-pressed="false"><span class="swatch light"></span>Pearl</button></div>
 <div class="card-title" style="margin-top:19px">Synthetic stereo input</div><div class="demo-options"><button id="demo-plucks" aria-pressed="true">Plucks</button><button id="demo-swell" aria-pressed="false">Swell</button><button id="demo-silence" aria-pressed="false">Silence</button></div>
 <div class="slider-row"><div class="slider-head"><label for="stereo-balance">Input balance</label><output id="balance-value" for="stereo-balance">Stereo</output></div><input id="stereo-balance" type="range" min="-1" max="1" step="0.01" value="0" aria-label="Synthetic stereo input balance"><small>Left only ← Stereo → Right only</small></div>
 <div class="key"><span><i class="white"></i>Inner: L/R input</span><span><i></i>Left return</span><span><i class="violet"></i>Right return</span></div>
 </div>
 <div class="card"><div class="card-title">Explore the Echo Field</div><div id="sliders" class="sliders"></div>
 <div class="reverse-row"><div class="reverse-label">Reverse<small>Change the direction of travel</small></div><button class="reverse-button" id="reverse" aria-pressed="false">Forward</button></div>
 <div class="footer-actions"><button class="pause" id="pause">Ⅱ Pause</button><label class="reduced"><input id="reduced" type="checkbox">Reduced motion</label></div>
 </div>
</div>
<div id="status" class="status"><span class="status-dot"></span><span id="status-text">Live visual demonstration</span></div>
<p class="disclosure"><strong>Visual demonstration · no audio processing</strong>Independent synthetic left/right levels drive the same bounded contour model supplied for Rack. The two inner lights show the stereo inputs; the outer lights show the returns. This is a qualitative view of energy and controls, not a measured acoustic field. Slider ranges are preview mappings.</p>
</aside>
</div>
<footer class="bottom"><span>VESPER · Working title</span><span>Original Leviathan control assets</span></footer>
</main>
<script>
'use strict';
const LAYOUT=__LAYOUT__;
const ASSET_URLS=__ASSETS__;
const $=id=>document.getElementById(id), TAU=Math.PI*2;
const clamp=(v,a=0,b=1)=>Number.isFinite(v)?Math.min(b,Math.max(a,v)):a;
const stereoRms=(l,r)=>Math.sqrt(.5*(clamp(l)*clamp(l)+clamp(r)*clamp(r)));
const approach=(v,t,dt,rise,fall)=>t+(v-t)*Math.exp(-dt/(t>v?rise:fall));
const params=Object.fromEntries(LAYOUT.components.filter(c=>c.kind==='param').map(c=>[c.id,c.preview_normalized??.5]));
const interactive=['SIZE_PARAM','DECAY_PARAM','PREDELAY_PARAM','SPEED_PARAM','DEPTH_PARAM'];
const sliderConfig=[['SIZE_PARAM','Size','Chamber extent'],['DECAY_PARAM','Decay','Persistence of the traces'],['PREDELAY_PARAM','Pre-delay','Time before a contour is released'],['SPEED_PARAM','Speed','Rate of contour modulation'],['DEPTH_PARAM','Depth','Signed modulation character']];
let theme='dark', demo='plucks', reverse=false, paused=false, inputBalance=0;
let reduced=window.matchMedia?.('(prefers-reduced-motion: reduce)').matches??false;
let assets={}, ready=false, pressed=false, dragging=null;
let simTime=0, dryL=0, dryR=0, wetL=0, wetR=0, nextPluck=0, onsetSerial=0, onsetStrength=0;
let historyL=new Float64Array(360), historyR=new Float64Array(360), historyIndex=0;
let lastFrame=0, accumulator=0;
const canvas=$('panelCanvas'),ctx=canvas.getContext('2d');

// Direct bounded port of echo_detail::EchoMotion from VesperEchoField.hpp.
class EchoMotion{
 constructor(){this.rings=Array.from({length:12},()=>({position:0,strength:0,age:0,active:false}));this.pending=Array.from({length:16},()=>({remaining:0,strength:0,active:false}));this.view={size01:.5,decay01:.5,depthSigned:0,speedHz:0,predelaySeconds:0,reverse:false};this.inputLeft=0;this.inputRight=0;this.input=0;this.left=0;this.right=0;this.phase=0;this.sourceClock=0;this.lastOnset=0;this.nextRing=0;this.nextPending=0;this.inputWasActive=false;}
 clearMotion(){this.rings.forEach(r=>Object.assign(r,{position:0,strength:0,age:0,active:false}));this.pending.forEach(p=>Object.assign(p,{remaining:0,strength:0,active:false}));this.sourceClock=0;this.inputWasActive=false;}
 queue(strength,seconds){const p=this.pending[this.nextPending++%16];p.remaining=clamp(seconds,0,60);p.strength=clamp(strength);p.active=p.strength>.001;}
 emit(strength){const r=this.rings[this.nextRing++%12];Object.assign(r,{position:this.view.reverse?1:0,strength:clamp(strength),age:0,active:true});}
 advance(s,dt,fresh,reducedMotion){
  dt=clamp(dt,0,.1);const v=this.view;
  v.size01=approach(v.size01,clamp(s.size01),dt,.12,.12);v.decay01=approach(v.decay01,clamp(s.decay01),dt,.12,.12);v.depthSigned=approach(v.depthSigned,clamp(s.depthSigned,-1,1),dt,.12,.12);v.speedHz=clamp(s.speedHz,0,100000);v.predelaySeconds=clamp(s.predelaySeconds,0,60);v.reverse=s.reverse;
  const inL=fresh?clamp(s.inputLeftRms01):0,inR=fresh?clamp(s.inputRightRms01):0,input=stereoRms(inL,inR),L=fresh?clamp(s.wetLeftRms01):0,R=fresh?clamp(s.wetRightRms01):0;
  this.inputLeft=approach(this.inputLeft,inL,dt,.025,.16);this.inputRight=approach(this.inputRight,inR,dt,.025,.16);this.left=approach(this.left,L,dt,.045,.24);this.right=approach(this.right,R,dt,.045,.24);
  for(const key of ['inputLeft','inputRight','left','right'])if(this[key]<.00001)this[key]=0;
  this.input=stereoRms(this.inputLeft,this.inputRight);
  const newOnset=s.onsetSerial!==this.lastOnset;this.lastOnset=s.onsetSerial;
  if(reducedMotion){this.clearMotion();return;}
  this.phase+=dt*Math.min(v.speedHz,6);this.phase-=Math.floor(this.phase);
  if(!fresh){this.pending.forEach(p=>p.active=false);this.inputWasActive=false;}else{
   const activeInput=input>.0015,measuredRise=activeInput&&!this.inputWasActive;this.sourceClock+=dt;
   const cadence=.25+.25*v.size01;
   if(newOnset||measuredRise||(activeInput&&this.sourceClock>=cadence)){const strength=newOnset?Math.max(clamp(s.onsetStrength01),input):input;if(strength>.001)this.queue(strength,v.predelaySeconds);this.sourceClock=0;}
   this.inputWasActive=activeInput;
  }
  for(const p of this.pending){if(!p.active)continue;p.remaining-=dt;if(p.remaining<=0){this.emit(p.strength);p.active=false;}}
  const travel=.32+.78*v.size01,tau=.22+2.6*v.decay01,attenuation=Math.exp(-dt/(fresh?tau:.12));
  for(const r of this.rings){if(!r.active)continue;r.age+=dt;r.strength*=attenuation;r.position+=(v.reverse?-1:1)*dt/travel;r.position-=2*Math.floor(r.position*.5);if(r.strength<.001||r.age>12)r.active=false;}
 }
}
let motion=new EchoMotion();
const speedHz=()=>.03*Math.pow(2/.03,params.SPEED_PARAM);
const preSeconds=()=>.6*params.PREDELAY_PARAM;
function historyAt(history,seconds){const off=seconds*30,whole=Math.floor(off),f=off-whole;const n=history.length;return history[(historyIndex-whole+n*2)%n]*(1-f)+history[(historyIndex-whole-1+n*2)%n]*f;}
function step(dt){
 simTime+=dt;
 const gainL=clamp(1-inputBalance),gainR=clamp(1+inputBalance);
 if(demo==='plucks'){
  if(simTime+1e-9>=nextPluck){dryL=.65;dryR=.51;onsetSerial++;onsetStrength=stereoRms(dryL*gainL,dryR*gainR);nextPluck=simTime+1.35;}
  dryL*=Math.exp(-16*dt);dryR*=Math.exp(-13*dt);
 }else if(demo==='swell'){
  const old=stereoRms(dryL*gainL,dryR*gainR);dryL=.53*Math.pow(.5+.5*Math.sin(simTime*.95-.7),2);dryR=.44*Math.pow(.5+.5*Math.sin(simTime*.95+.2),2);
  const input=stereoRms(dryL*gainL,dryR*gainR);if(old<=.0015&&input>.0015){onsetSerial++;onsetStrength=input;}
 }else{dryL=0;dryR=0;}
 const inputLeft=dryL*gainL,inputRight=dryR*gainR;
 historyIndex=(historyIndex+1)%historyL.length;historyL[historyIndex]=inputLeft;historyR[historyIndex]=inputRight;
 const pd=preSeconds(),decay=.22+2.6*params.DECAY_PARAM;
 wetL=approach(wetL,historyAt(historyL,pd)*.90,dt,.045,decay);
 wetR=approach(wetR,historyAt(historyR,pd+.04)*.76,dt,.055,decay*1.07);
 if(wetL<1e-7)wetL=0;if(wetR<1e-7)wetR=0;
 motion.advance({size01:params.SIZE_PARAM,decay01:params.DECAY_PARAM,depthSigned:params.DEPTH_PARAM*2-1,speedHz:speedHz(),predelaySeconds:pd,inputLeftRms01:inputLeft,inputRightRms01:inputRight,wetLeftRms01:wetL,wetRightRms01:wetR,onsetSerial,onsetStrength01:onsetStrength,reverse},dt,true,reduced);
}
function ellipse(x,y,rx,ry,fill,stroke,width=1){ctx.beginPath();ctx.ellipse(x,y,rx,ry,0,0,TAU);if(fill){ctx.fillStyle=fill;ctx.fill();}if(stroke){ctx.strokeStyle=stroke;ctx.lineWidth=width;ctx.stroke();}}
function imageAt(key,x,y,w,h=w,angle=0){const im=assets[key];if(!im)return;ctx.save();ctx.translate(x,y);if(angle)ctx.rotate(angle*Math.PI/180);ctx.drawImage(im,-w/2,-h/2,w,h);ctx.restore();}
function arc(x,y,r,a,b,color,width){ctx.save();ctx.lineCap='butt';ctx.beginPath();ctx.arc(x,y,r,(a-90)*Math.PI/180,(b-90)*Math.PI/180,b<a);ctx.strokeStyle=color;ctx.lineWidth=width;ctx.stroke();ctx.restore();}
function field(){
 const [x,y,w,h]=LAYOUT.display.rect_px;ctx.save();ctx.translate(x,y);ctx.beginPath();ctx.rect(0,0,w,h);ctx.clip();
 const gradient=ctx.createLinearGradient(0,0,0,h);gradient.addColorStop(0,'rgb(2,7,13)');gradient.addColorStop(1,'rgb(5,10,19)');
 ellipse(w*.5,h*.5,w*.489,h*.478,gradient,theme==='light'?'rgba(72,120,135,.55)':'rgba(60,95,113,.45)',.6);
 for(let i=1;i<=3;i++)ellipse(w*.5,h*.5,w*(.12+.095*i),h*(.105+.083*i),null,'rgba(50,82,103,.098)',.45);
 const l=Math.sqrt(motion.left),r=Math.sqrt(motion.right),wet=Math.max(l,r),inputL=Math.sqrt(motion.inputLeft),inputR=Math.sqrt(motion.inputRight),v=motion.view,scale=Math.min(w/126,h/70);
 function pointAt(index,radius,warp){const a=TAU*index/64,u=[Math.cos(a),Math.sin(a)],hm=[Math.cos(2*a),Math.sin(3*a)],p=reduced?0:motion.phase*TAU;const movement=Math.sin(p)*hm[0]+Math.cos(p)*hm[1];const rr=clamp(radius+warp*radius*(1-radius)*movement),wall=.97+.018*hm[0]-.012*hm[1];return [w*.5+u[0]*w*(.315+.115*v.size01)*rr*wall,h*.5+u[1]*h*(.285+.125*v.size01)*rr*wall];}
 function contour(radius,warp,left,right,glow,width){
  for(let half=0;half<2;half++){const signalAlpha=clamp(half===0?left:right);if(signalAlpha<=.0005)continue;const alpha=glow?.95*Math.sqrt(signalAlpha):signalAlpha;const rgb=half===0?'26,214,250':'161,94,255';ctx.beginPath();for(let j=0;j<=32;j++){const i=(16+half*32+j)%64,p=pointAt(i,radius,warp);if(j===0)ctx.moveTo(...p);else ctx.lineTo(...p);}if(glow){ctx.strokeStyle=`rgba(${rgb},${alpha*.12})`;ctx.lineWidth=width*3.8;ctx.stroke();}ctx.strokeStyle=`rgba(${rgb},${alpha})`;ctx.lineWidth=width;ctx.stroke();}
 }
 contour(1,0,.11,.11,false,.65*scale);
 if(reduced){for(let i=1;i<=3;i++)contour(.22+.21*i,v.depthSigned*.06,l*.42,r*.42,true,.8*scale);}else{
  for(const ring of motion.rings){if(!ring.active)continue;const radius=ring.position<=1?ring.position:2-ring.position,amplitude=Math.sqrt(ring.strength);contour(radius,v.depthSigned*.11,amplitude*(.08+.78*l),amplitude*(.08+.78*r),true,(.65+.3*amplitude)*scale);}
  if(wet>.003)contour(.91,v.depthSigned*.045,l*.24,r*.24,true,.8*scale);
 }
 function meter(x,y,radius,rgb,alpha){if(alpha<=.0005)return;ellipse(x,y,radius*2.2,radius*2.2,`rgba(${rgb},${alpha*.12})`);ellipse(x,y,radius,radius,`rgba(${rgb},${alpha})`);}
 meter(w*.47,h*.5,(.85+1.25*inputL)*scale,'51,224,255',inputL*.8);meter(w*.53,h*.5,(.85+1.25*inputR)*scale,'176,110,255',inputR*.8);meter(w*.12,h*.5,1.3*scale,'31,224,255',l*.8);meter(w*.88,h*.5,1.3*scale,'171,102,255',r*.8);ctx.restore();
}
function controls(){
 for(const c of LAYOUT.components){const x=c.x_px,y=c.y_px,type=c.widget,v=params[c.id]??c.preview_normalized??.5;
  if(type==='LeviathanHaloKnob2'){imageAt('HaloKnob2Back',x,y,c.width_px);for(let k=0;k<25;k++){const a=-149.4+k*298.8/25;arc(x,y,20.05,a+1.2,a+9.7,k/24<=v?'#22d9e7':'rgba(119,75,173,.90)',2.1);}imageAt('HaloKnobCenter',x,y,c.width_px,c.height_px,-149.4+298.8*v);}
  else if(type==='Eclipse2Knob'){imageAt('Eclipse2KnobShadow',x,y,34);for(let k=0;k<25;k++){const a=(-149.4+k*298.8/24)*Math.PI/180,active=c.bipolar?(Math.min(.5,v)<=k/24&&k/24<=Math.max(.5,v)):k/24<=v;ellipse(x+14.4*Math.sin(a),y-14.4*Math.cos(a),.60,.60,active?'rgb(237,193,85)':'rgba(111,94,56,.69)');}imageAt('Eclipse2Knob',x,y,23.8,23.8,-149.4+298.8*v);}
  else if(type==='BipolarDarkTinyClockworkGearKnob'){imageAt('gear_knob_shadow',x,y,24);imageAt('gear_knob_tiny_dark',x,y,24,24,-144+288*v);arc(x,y,11.1,0,-144+288*v,'rgba(230,178,79,.94)',.6);}
  else if(type==='Magitek2InputJack'||type==='Magitek2OutputJack')imageAt(c.kind==='input'?'magitek2_input_shadow_340':'magitek2_output_shadow_340',x,y,32.5);
  else if(type==='GoldButton'){ellipse(x,y,12,12,'#04080c','#615331',1.2);imageAt('gold_button',x,y,pressed?19.4:20.8);}
  else if(c.kind==='light'){
   ellipse(x,y,3.1,3.1,'#01050a','#39424a',.5);let color='rgba(79,65,97,.55)';
   if(c.id==='REVERSE_LIGHT')color=reverse?'rgba(240,199,124,.97)':'rgba(60,52,38,.55)';
   if(c.id==='SPEED_LIGHT')color=`rgba(58,224,228,${reduced?.4:.27+.73*(.5+.5*Math.sin(motion.phase*TAU))})`;
   if(c.id==='CV_LIGHT')color=`rgba(230,187,88,${.1+.9*Math.sqrt(Math.max(motion.left,motion.right))})`;
   ellipse(x,y,1.65,1.65,color);
  }else if(type==='CyanOrbScrew'){imageAt('cyan_underlay',x,y,13.5);imageAt('cyan_orb',x,y,13.5);}
 }
 const [logoX,logoY,logoW,logoH]=LAYOUT.branding?.logo_rect_px??[91,368-56*119/697,112,112*119/697];
 imageAt('Leviathan_Logo',logoX+logoW*.5,logoY+logoH*.5,logoW,logoH);
}
function render(){if(!ready)return;ctx.setTransform(4,0,0,4,0,0);ctx.clearRect(0,0,300,380);ctx.lineCap='round';ctx.lineJoin='round';field();controls();}
function valueText(id){const v=params[id];if(id==='PREDELAY_PARAM')return `${Math.round(preSeconds()*1000)} ms`;if(id==='SPEED_PARAM')return `${speedHz().toFixed(2)} Hz`;if(id==='DEPTH_PARAM')return `${v>=.5?'+':''}${Math.round((v*2-1)*100)}%`;return `${Math.round(v*100)}%`;}
function syncSliders(){for(const id of interactive){const input=$('slider-'+id),out=$('out-'+id);if(input)input.value=params[id];if(out)out.textContent=valueText(id);}params.REVERSE_PARAM=reverse?1:0;$('reverse').textContent=reverse?'Reverse':'Forward';$('reverse').setAttribute('aria-pressed',String(reverse));}
function setParameter(id,value){if(!interactive.includes(id))throw new Error('Supported visualization parameter IDs: '+interactive.join(', '));params[id]=clamp(Number(value));syncSliders();render();}
function setTheme(value){if(!['dark','light'].includes(value))throw new Error('Theme must be dark or light');theme=value;document.body.classList.toggle('pearl',theme==='light');$('background').src=ASSET_URLS[theme];$('labels').src=ASSET_URLS['labels_'+theme];for(const t of ['dark','light'])$('theme-'+t).setAttribute('aria-pressed',String(t===theme));render();}
function setDemo(value){if(!['plucks','swell','silence'].includes(value))throw new Error('Unknown demo source');demo=value;if(value==='plucks')nextPluck=simTime;for(const d of ['plucks','swell','silence'])$('demo-'+d).setAttribute('aria-pressed',String(d===demo));render();}
function setInputBalance(value){inputBalance=clamp(Number(value),-1,1);$('stereo-balance').value=inputBalance;$('balance-value').textContent=Math.abs(inputBalance)<.005?'Stereo':Math.abs(inputBalance)>=.995?(inputBalance<0?'Left only':'Right only'):`${Math.round(Math.abs(inputBalance)*100)}% ${inputBalance<0?'L':'R'}`;render();}
function setReverse(value){reverse=!!value;motion.view.reverse=reverse;syncSliders();render();}
function setReducedMotion(value){reduced=!!value;$('reduced').checked=reduced;motion.clearMotion();render();}
function setPaused(value){paused=!!value;accumulator=0;lastFrame=0;$('pause').textContent=paused?'▶ Resume':'Ⅱ Pause';$('status').classList.toggle('paused',paused);$('status-text').textContent=paused?'Visual demonstration paused':'Live visual demonstration';}
function reset(){simTime=0;dryL=0;dryR=0;wetL=0;wetR=0;nextPluck=0;onsetSerial=0;onsetStrength=0;historyL.fill(0);historyR.fill(0);historyIndex=0;motion=new EchoMotion();motion.view.reverse=reverse;motion.view.size01=params.SIZE_PARAM;motion.view.decay01=params.DECAY_PARAM;motion.view.depthSigned=params.DEPTH_PARAM*2-1;accumulator=0;render();}
function advance(seconds){setPaused(true);let left=clamp(Number(seconds),0,120);while(left>1e-9){const dt=Math.min(left,1/30);step(dt);left-=dt;}render();return stats();}
function renderAt(seconds){setPaused(true);reset();return advance(seconds);}
function stats(){return {ready,time:simTime,theme,demo,inputBalance,reverse,reducedMotion:reduced,paused,activeRings:motion.rings.filter(r=>r.active).length,pending:motion.pending.filter(p=>p.active).length,input:motion.input,inputLeft:motion.inputLeft,inputRight:motion.inputRight,wetLeft:motion.left,wetRight:motion.right,phase:motion.phase,onsetSerial,parameters:{...params}};}
function tick(ms){if(!lastFrame)lastFrame=ms;const elapsed=Math.min((ms-lastFrame)/1000,.1);lastFrame=ms;if(!paused&&ready&&!document.hidden){accumulator+=elapsed;let n=0;while(accumulator>=1/30&&n<3){step(1/30);accumulator-=1/30;n++;}if(n)render();}requestAnimationFrame(tick);}

for(const [id,name,help]of sliderConfig){const row=document.createElement('div');row.className='slider-row';row.innerHTML=`<div class="slider-head"><label for="slider-${id}">${name}</label><output id="out-${id}" for="slider-${id}"></output></div><small>${help}</small><input id="slider-${id}" type="range" min="0" max="1" step="0.001" aria-label="${name}">`;$('sliders').appendChild(row);$('slider-'+id).addEventListener('input',e=>setParameter(id,+e.target.value));}
for(const t of ['dark','light'])$('theme-'+t).onclick=()=>setTheme(t);
for(const d of ['plucks','swell','silence'])$('demo-'+d).onclick=()=>setDemo(d);
$('reverse').onclick=()=>setReverse(!reverse);$('pause').onclick=()=>setPaused(!paused);$('reduced').checked=reduced;$('reduced').onchange=e=>setReducedMotion(e.target.checked);
$('stereo-balance').oninput=e=>setInputBalance(e.target.value);
function position(e){const r=canvas.getBoundingClientRect();return {x:(e.clientX-r.left)*300/r.width,y:(e.clientY-r.top)*380/r.height};}
function hit(e){const p=position(e);return LAYOUT.components.find(c=>(interactive.includes(c.id)||c.id==='REVERSE_PARAM')&&Math.hypot(p.x-c.x_px,p.y-c.y_px)<=c.width_px*.55);}
canvas.addEventListener('pointerdown',e=>{const c=hit(e);if(!c)return;e.preventDefault();canvas.setPointerCapture(e.pointerId);if(c.id==='REVERSE_PARAM'){pressed=true;setReverse(!reverse);dragging={button:true};render();}else dragging={id:c.id,y:e.clientY,start:params[c.id]};});
canvas.addEventListener('pointermove',e=>{if(dragging&&!dragging.button){setParameter(dragging.id,dragging.start+(dragging.y-e.clientY)/(e.shiftKey?1000:220));canvas.style.cursor='ns-resize';}else if(!dragging){const c=hit(e);canvas.style.cursor=c?(c.id==='REVERSE_PARAM'?'pointer':'ns-resize'):'default';canvas.title=c?c.label:'';}});
function endDrag(){dragging=null;pressed=false;canvas.style.cursor='default';render();}
canvas.addEventListener('pointerup',endDrag);canvas.addEventListener('pointercancel',endDrag);
document.addEventListener('visibilitychange',()=>{lastFrame=0;accumulator=0;});
window.vesperPreview={setTheme,setDemo,setInputBalance,setParameter,setReverse,setReducedMotion,setPaused,reset,advance,renderAt,stats,layout:LAYOUT};
syncSliders();setTheme('dark');
Promise.all(Object.entries(ASSET_URLS).filter(([k])=>!['dark','light','labels_dark','labels_light'].includes(k)).map(([key,url])=>new Promise((resolve,reject)=>{const im=new Image();im.onload=()=>{assets[key]=im;resolve();};im.onerror=()=>reject(new Error('Failed embedded asset '+key));im.src=url;}))).then(()=>{ready=true;reset();$('loading').classList.add('hidden');render();requestAnimationFrame(tick);}).catch(error=>{$('loading').textContent='Could not load a panel asset.';console.error(error);});
</script>
</body>
</html>'''


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--bundle', type=Path, default=Path(__file__).resolve().parents[1])
    p.add_argument('--output', type=Path)
    args = p.parse_args()
    build(args.bundle, args.output or args.bundle / 'preview/Vesper-interactive-preview.html')
