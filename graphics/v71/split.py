import argparse,json,math
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from scipy import ndimage as ndi

def runs(b):
 e=np.diff(np.r_[False,b,False].astype(int));return list(zip(np.flatnonzero(e==1),np.flatnonzero(e==-1)))
def process(source,cars,out):
 rgb=np.asarray(Image.open(source).convert('RGB')).astype(float);r,g,b=rgb.transpose(2,0,1);excess=g-np.maximum(r,b)
 a=1-np.clip((excess-20)/100,0,1)*np.clip((g-65)/85,0,1);a[a<.035]=0;a[a>.985]=1
 rgb[:,:,1]=np.minimum(g,np.maximum(r,b)+22+np.maximum(0,20-excess));im=Image.fromarray(np.dstack((rgb,a*255)).clip(0,255).astype('uint8'),'RGBA')
 bands=[]
 for l,h in runs((a>.5).sum(axis=1)>4):
  if bands and l-bands[-1][1]<14:bands[-1]=(bands[-1][0],h)
  else:bands.append((l,h))
 bands=[(l,h) for l,h in bands if h-l>im.height/(len(cars)*4)]
 if len(bands)!=len(cars):raise ValueError(f'Expected {len(cars)} rows; got {bands}')
 boundaries=[0]+[(bands[i][1]+bands[i+1][0])//2 for i in range(len(bands)-1)]+[im.height]
 out.mkdir(parents=True,exist_ok=True);manifest=[];preview=Image.new('RGB',(960,len(cars)*205),'#26313b');d=ImageDraw.Draw(preview)
 for i,(car,l,h) in enumerate(zip(cars,boundaries,boundaries[1:])):
  cut=im.crop((0,l,im.width,h));bbox=cut.getchannel('A').point(lambda x:255 if x>35 else 0).getbbox();cut=cut.crop(bbox);W,H=cut.size
  alpha=np.asarray(cut.getchannel('A'));yy,xx=np.mgrid[:H,:W];mask=alpha>128
  bottom=np.where(mask,yy,-1).max(axis=0);base=bottom.max();sections=runs(bottom>base-H*.09)
  sections=[(u,v) for u,v in sections if W*.045<v-u<W*.30]
  if len(sections)!=2:raise ValueError(f'{car["id"]}: expected 2 wheel arcs, got {sections}')
  wheels=[]
  for u,v in sections:
   x=np.arange(u,v);y=bottom[x];A=np.column_stack([2*x,2*y,np.ones(len(x))]);cx,cy,c=np.linalg.lstsq(A,x*x+y*y,rcond=None)[0];rr=math.sqrt(max(0,c+cx*cx+cy*cy));err=float(np.sqrt(np.mean((np.hypot(x-cx,y-cy)-rr)**2)))
   if not (W*.045<rr<W*.16 and err<max(2,H*.012) and abs(cx-(u+v-1)/2)<W*.03 and abs(cy+rr-base)<H*.06):raise ValueError(f'{car["id"]}: unreliable wheel fit {cx,cy,rr,err}')
   wheels.append((cx,cy,rr))
  if wheels[1][0]-wheels[0][0]<W*.35:raise ValueError(f'{car["id"]}: wheelbase implausible')
  folder=out/car['id'];folder.mkdir(exist_ok=True);cut.save(folder/'sprite.webp',lossless=True);ba=alpha.copy();wd=[W,H]
  for side,(cx,cy,rr) in zip(('rear','front'),wheels):
   wd.extend(round(v,2) for v in (cx,cy,rr));ba=(ba*np.clip(np.hypot(xx-cx,yy-cy)-rr,0,1)).astype('uint8')
   wheel=cut.transform((192,192),Image.Transform.AFFINE,(2*rr/192,0,cx-rr,0,2*rr/192,cy-rr),resample=Image.Resampling.BICUBIC);bg=Image.new('RGBA',(192,192),'#15161a');bg.alpha_composite(wheel);gy,gx=np.mgrid[:192,:192];bg.putalpha(Image.fromarray((np.clip(96-np.hypot(gx-95.5,gy-95.5),0,1)*255).astype('uint8')));bg.save(folder/f'wheel_{side}.png')
  body=cut.copy();body.putalpha(Image.fromarray(ba));body.save(folder/'body.png')
  col=np.asarray(cut.convert('RGB')).astype(float);lum=col.mean(axis=2);sat=col.max(axis=2)-col.min(axis=2)
  glass=(lum<76)&(sat<37)&(yy<H*.56)&(xx>W*.13)&(xx<W*.80)&ndi.binary_erosion(ba>200,iterations=3)
  glass=ndi.binary_closing(glass,iterations=3);labels,n=ndi.label(glass);sizes=np.bincount(labels.ravel());keep=np.flatnonzero(sizes>=W*H*.005);keep=keep[keep!=0];glass=np.isin(labels,keep);glass=ndi.binary_fill_holes(glass)&(ba>0)
  gm=(glass*255).astype('uint8');Image.fromarray(gm).save(folder/'glass_mask_draft.png')
  pm=np.clip((lum-38)/35,0,1)*np.clip((235-lum)/35,0,1)*np.clip((35-sat)/20,0,1)*(1-gm/255)*ba;Image.fromarray(pm.astype('uint8')).save(folder/'paint_mask_draft.png')
  info={**car,'wheelData':wd,'status':'draft_needs_visual_review','glass_fraction':round(float(glass.mean()),4)};(folder/'anchors.json').write_text(json.dumps(info,ensure_ascii=False,indent=2));manifest.append(info)
  for k,img in enumerate((cut,body)):
   img=img.copy();img.thumbnail((440,165));preview.paste(img,(k*480+(480-img.width)//2,i*205+5),img)
  d.text((12,i*205+180),car['model'],fill='white')
 (out/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2));preview.save(out/'preview.png');return manifest
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('sheet');p.add_argument('cars');p.add_argument('output',type=Path);a=p.parse_args();print(json.dumps(process(a.sheet,json.loads(Path(a.cars).read_text()),a.output),ensure_ascii=False))
