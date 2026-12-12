import base64, io, json, os, pathlib, time
from PIL import Image, ImageDraw, ImageOps
import numpy as np
root=pathlib.Path(__file__).parent
out=pathlib.Path("graphics_output");out.mkdir(exist_ok=True)
base=Image.open(io.BytesIO(base64.b64decode((root/"a3_reference.b64").read_text()))).convert("RGBA")
assert base.size==(256,128), base.size
base.save(out/"base.png")
a=np.array(base)
def mask(polys,exclude=()):
    m=Image.new("L",base.size);d=ImageDraw.Draw(m)
    for p in polys:d.polygon(p,fill=255)
    for p in exclude:d.polygon(p,fill=0)
    return (np.asarray(m)>0)&(a[:,:,3]>200)
# Hand-defined conservative regions from the existing reference A3 only.
glass=mask([[(48,50),(66,31),(94,31),(94,50)],[(103,31),(128,31),(149,46),(151,51),(103,50)],[(23,48),(42,33),(45,33),(29,49)]])
paint=mask([[(28,52),(48,31),(63,29),(47,51),(148,53),(162,59),(201,58),(215,62),(214,66),(201,65),(189,66),(178,73),(172,88),(173,96),(75,96),(73,78),(65,70),(55,68),(45,71),(36,80),(32,91),(15,88),(14,72),(28,69)],[(77,30),(125,28),(132,30),(65,30)],[(216,74),(242,75),(242,84),(226,84),(225,94),(213,94)]],
[[(37,56),(47,56),(47,64),(37,64)],[(103,57),(116,57),(116,64),(103,64)],[(78,71),(167,71),(167,77),(78,77)],[(151,46),(160,46),(160,56),(150,56)]])
paint &= ~glass
def save_mask(name,m):Image.fromarray(np.uint8(m)*255).save(out/(name+".png"))
save_mask("paint_mask",paint);save_mask("glass_mask",glass)
def recolor(color):
    z=a.copy();lum=np.dot(a[:,:,:3],[.2126,.7152,.0722])/255
    target=np.array(color,dtype=float)
    v=np.clip(target[None,None,:]*(.45+lum[:,:,None]*.95)+np.maximum(lum[:,:,None]-.78,0)*110,0,255)
    z[paint,:3]=v[paint].astype("uint8")
    assert np.array_equal(z[~paint],a[~paint])
    return Image.fromarray(z)
for n,c in {"red":(210,30,40),"blue":(28,85,220),"green":(30,150,82),"white":(236,236,230),"black":(38,40,44)}.items():recolor(c).save(out/("paint_"+n+".png"))
z=a.copy();z[glass,:3]=(a[glass,:3]*.55).astype("uint8")
assert np.array_equal(z[~glass],a[~glass]);Image.fromarray(z).save(out/"glass_tinted.png")
bm=mask([[(216,74),(242,75),(243,95),(220,98),(215,95),(215,85)]])
save_mask("bumper_mask",bm)
report={"reference":"existing Audi A3 8L sprite 256x128","paint_glass":"conservative hand-defined test masks; visual review required","outside_mask_identity":True,"ai_candidates":[],"status":"masks_prepared"}
def save_report(): (out/"report.json").write_text(json.dumps(report,indent=2))
def gallery():
    files=[p for p in sorted(out.glob("*.png")) if "mask" not in p.name]
    cards="".join(f'<figure><img src="{p.name}"><figcaption>{p.stem}</figcaption></figure>' for p in files)
    (out/"preview.html").write_text('<meta name="viewport" content="width=device-width,initial-scale=1"><style>body{background:#121822;color:white;font:16px sans-serif}figure{display:inline-block;margin:12px;padding:12px;background:#283344}img{width: min(512px,75vw);image-rendering:pixelated}figcaption{text-align:center}</style><h1>Turbo Legends - A3 CPU pilot</h1><p>AI candidates, visual approval required.</p>'+cards)
save_report();gallery()
import torch
from diffusers import StableDiffusionPipeline, StableDiffusionImg2ImgPipeline, DDIMScheduler
torch.set_num_threads(min(4,os.cpu_count() or 2))
model="PublicPrompts/All-In-One-Pixel-Model"
pipe=StableDiffusionPipeline.from_pretrained(model,revision="b433035",torch_dtype=torch.float32,low_cpu_mem_usage=True).to("cpu")
pipe.scheduler=DDIMScheduler.from_config(pipe.scheduler.config)
pipe.enable_attention_slicing()
def generate(prompt,seed,width,height):
    t=time.monotonic()
    res=pipe(prompt,negative_prompt="photograph, perspective distortion, text, letters, labels, watermark, multiple objects",width=width,height=height,num_inference_steps=18,guidance_scale=7,generator=torch.Generator().manual_seed(seed))
    if res.nsfw_content_detected and res.nsfw_content_detected[0]:raise RuntimeError("Safety filter blocked candidate")
    print("generated",seed,round(time.monotonic()-t,1),"sec",flush=True)
    return res.images[0]
rims=["BBS-style silver mesh wheel","five spoke forged silver alloy wheel","bronze six spoke racing wheel","polished deep dish multi spoke alloy wheel","anthracite ten spoke wheel"]
for i,name in enumerate(rims,1):
    raw=generate(f"pixelsprite single automotive {name} with black rubber tire, exact straight-on view of round wheel face, centered circular wheel filling image, solid neutral background, detailed pixel art",200+i,256,256)
    raw.save(out/f"rim_{i:02d}_raw.png")
    wheel=raw.resize((36,36),Image.Resampling.NEAREST).convert("RGBA")
    circle=Image.new("L",(36,36));ImageDraw.Draw(circle).ellipse((1,1,34,34),fill=255);wheel.putalpha(circle)
    wheel.save(out/f"rim_{i:02d}_candidate.png")
    report["ai_candidates"].append(f"rim_{i:02d}");save_report();gallery()
edit=StableDiffusionImg2ImgPipeline(**pipe.components)
edit.enable_attention_slicing()
bg=Image.new("RGBA",base.size,(128,128,128,255));bg.alpha_composite(base)
init=bg.convert("RGB").resize((512,256),Image.Resampling.NEAREST)
styles=["factory S3 sport bumper","OEM plus subtle sport bumper","large black mesh intake sport bumper","motorsport bumper with small front splitter","street tuning bumper with twin side vents"]
for i,name in enumerate(styles,1):
    result=edit(prompt=f"pixelsprite exact side profile silver Audi A3 8L three door hatchback facing right, {name}, same stance, detailed pixel art",image=init,strength=.65,num_inference_steps=18,guidance_scale=7,generator=torch.Generator().manual_seed(100+i))
    if result.nsfw_content_detected and result.nsfw_content_detected[0]:raise RuntimeError("Safety filter blocked candidate")
    candidate=result.images[0].resize(base.size,Image.Resampling.NEAREST).convert("RGBA")
    candidate.save(out/f"bumper_{i:02d}_raw.png")
    final=a.copy();final[bm,:3]=np.array(candidate)[bm,:3]
    assert np.array_equal(final[~bm],a[~bm])
    Image.fromarray(final).save(out/f"bumper_{i:02d}_candidate.png")
    report["ai_candidates"].append(f"bumper_{i:02d}");save_report();gallery()
report["status"]="all_candidates_generated_visual_review_required";save_report();gallery()
print("Completed pilot; no changes deployed to game.",flush=True)
