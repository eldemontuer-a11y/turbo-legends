import os, sys, pathlib, shutil, subprocess, time, urllib.request, json
from PIL import Image, ImageDraw
import torch
import numpy as np
assert torch.cuda.is_available(), "Kaggle GPU is not enabled"
print("GPU:",torch.cuda.get_device_name(0),flush=True)
work=pathlib.Path('/kaggle/temp/turbo_legends_gpu')
work.mkdir(parents=True,exist_ok=True)
out=pathlib.Path('/kaggle/working/Turbo_Legends_A3_Test')
out.mkdir(parents=True,exist_ok=True)
comfy=work/'ComfyUI'; sk=work/'spritekiln'
def run(*args,**kw):
    subprocess.run([str(x) for x in args],check=True,**kw)
for url,dst in [('https://github.com/comfyanonymous/ComfyUI.git',comfy),('https://github.com/brunocpf/spritekiln.git',sk)]:
    if not dst.exists(): run('git','clone','--depth','1',url,dst)
    print(dst.name,subprocess.check_output(['git','-C',str(dst),'rev-parse','HEAD'],text=True).strip(),flush=True)
run(sys.executable,'-m','pip','install','-q','-r',comfy/'requirements.txt')
shutil.copytree(sk/'ComfyUI-SpriteKiln',comfy/'custom_nodes/ComfyUI-SpriteKiln',dirs_exist_ok=True)
models={
 'diffusion_models/z_image_turbo_bf16.safetensors':'Comfy-Org/z_image_turbo/resolve/main/split_files/diffusion_models/z_image_turbo_bf16.safetensors',
 'text_encoders/qwen_3_4b.safetensors':'Comfy-Org/z_image_turbo/resolve/main/split_files/text_encoders/qwen_3_4b.safetensors',
 'vae/ae.safetensors':'Comfy-Org/z_image_turbo/resolve/main/split_files/vae/ae.safetensors',
 'diffusion_models/flux-2-klein-4b.safetensors':'Comfy-Org/flux2-klein/resolve/main/split_files/diffusion_models/flux-2-klein-4b.safetensors',
 'vae/flux2-vae.safetensors':'Comfy-Org/flux2-dev/resolve/main/split_files/vae/flux2-vae.safetensors',
 'background_removal/birefnet.safetensors':'Comfy-Org/BiRefNet/resolve/main/background_removal/birefnet.safetensors',
 'loras/spritekiln_klein_pixel_art.safetensors':'Limbicnation/pixel-art-lora/resolve/main/pytorch_lora_weights.comfyui.safetensors',
 'loras/spritekiln_zimage_pixel_art.safetensors':'tarn59/pixel_art_style_lora_z_image_turbo/resolve/main/pixel_art_style_z_image_turbo.safetensors',
}
for name,url in models.items():
    dst=comfy/'models'/name; dst.parent.mkdir(parents=True,exist_ok=True)
    if not dst.exists():
        p=dst.with_suffix('.partial')
        print('Downloading',name,flush=True)
        run('curl','-fL','--retry','3','--retry-delay','3','-C','-','-o',p,'https://huggingface.co/'+url)
        p.rename(dst)
log=open(out/'comfyui.log','w')
server='http://127.0.0.1:8188'
process=subprocess.Popen([sys.executable,'-u',str(comfy/'main.py'),'--listen','127.0.0.1','--port','8188','--lowvram','--cpu-vae'],cwd=comfy,stdout=log,stderr=subprocess.STDOUT)
try:
    for _ in range(180):
        if process.poll() is not None: raise RuntimeError('ComfyUI stopped, inspect comfyui.log')
        try:
            info=json.load(urllib.request.urlopen(server+'/object_info',timeout=5))
            required={'SK_StylePreset','SK_MaskedMerge','SK_SavePixelArt'}
            if not required.issubset(info): raise RuntimeError('Missing SpriteKiln nodes: '+str(required-set(info)))
            break
        except (OSError,ValueError): time.sleep(2)
    else: raise RuntimeError('ComfyUI startup timeout')
    def gen(flow,target,settings,images,seed,size):
        target=out/target; target.mkdir(exist_ok=True)
        args=[sys.executable,str(sk/'scripts/sk_run.py'),flow,'--server',server,'--timeout','1800','--seed',str(seed),'--out',str(target)]
        for k,v in settings.items(): args.extend(['--set',f'{k}={v}'])
        for k,v in images.items(): args.extend(['--image',f'{k}={v}'])
        run(*args)
        candidates=[p for p in target.glob('*.png') if Image.open(p).size==size]
        if not candidates: raise RuntimeError('No native sized output: '+str(target))
        img=Image.open(sorted(candidates)[0]).convert('RGBA'); img.save(target/'candidate.png')
        return img
    base=gen('01_text_to_pixel_art','new_base',{
        'SK_StylePreset.subject':'Exact real 2001 Audi A3 8L phase 2 three door hatchback, silver, strict orthographic right-facing side profile, front points RIGHT, no perspective, centered full car, recognizable factory headlights and windows, no labels, detailed realistic crisp 2D game pixel art, isolated transparent background',
        'SK_StylePreset.style':'game asset','SK_StylePreset.art_width':256,'SK_StylePreset.art_height':128,'SK_StylePreset.colors':96,'SK_SavePixelArt.upscale':1}, {},42,(256,128))
    basepath=out/'new_base/candidate.png'
    base.resize((1024,512),Image.Resampling.NEAREST).save(out/'base_preview.png')
    shutil.make_archive('/kaggle/working/Turbo_Legends_A3_Test','zip',out)
    # First generate five independent wheel candidates; no unverified wheel anchors.
    rims=['silver BBS-style mesh alloy wheel','silver five-spoke forged alloy wheel','dark bronze six-spoke alloy wheel','polished deep-dish multi-spoke alloy wheel','anthracite ten-spoke lightweight alloy wheel']
    for n,rim in enumerate(rims,1):
        gen('01_text_to_pixel_art',f'rim_{n:02d}',{
            'SK_StylePreset.subject':f'Single realistic circular automotive wheel with black rubber tire and {rim}, straight-on orthographic view of wheel face, perfectly round, centered, crisp detailed pixel art, isolated, no background, no text',
            'SK_StylePreset.style':'game asset','SK_StylePreset.art_width':64,'SK_StylePreset.art_height':64,'SK_StylePreset.colors':64,'SK_SavePixelArt.upscale':1},{},200+n,(64,64))
        shutil.make_archive('/kaggle/working/Turbo_Legends_A3_Test','zip',out)
    # Estimate front region relative to generated bounds, as a provisional test.
    bbox=base.getchannel('A').getbbox()
    if not bbox: raise RuntimeError('Empty car')
    x0,y0,x1,y1=bbox
    w=x1-x0; h=y1-y0
    x=max(0,int(x1-w*.18)); y=int(y0+h*.55); x2=min(256,x1+3); y2=min(128,int(y1-h*.08))
    if x2<=x or y2<=y: raise RuntimeError('Invalid bumper region')
    mask=Image.new('L',base.size,0); ImageDraw.Draw(mask).rectangle((x,y,x2-1,y2-1),fill=255)
    fronts=['OEM S3 8L style front bumper','subtle OEM plus front bumper','sport front bumper with large black mesh openings','motorsport bumper with small splitter','street tuning bumper with twin side vents']
    for n,desc in enumerate(fronts,1):
        target=f'front_bumper_{n:02d}'
        candidate=gen('05_inpaint_pixel_art',target,{
            'SK_RegionMask.x':x,'SK_RegionMask.y':y,'SK_RegionMask.width':x2-x,'SK_RegionMask.height':y2-y,'SK_RegionMask.grow':0,
            '12.text':f'Exact same silver Audi A3 8L right-facing side profile sprite. Change only selected front bumper to {desc}. Preserve tire, lights, glass and proportions. Pixel art.',
            'SK_SavePixelArt.upscale':1},{'sprite':basepath},100+n,(256,128))
        merged=Image.composite(candidate,base,mask)
        assert np.array_equal(np.array(merged)[np.array(mask)==0],np.array(base)[np.array(mask)==0])
        d=out/target; merged.save(d/'aligned.png'); mask.save(d/'replacement_mask.png')
        shutil.make_archive('/kaggle/working/Turbo_Legends_A3_Test','zip',out)
    print('Candidates complete, visual review needed; paint and glass masks not validated.',flush=True)
finally:
    process.terminate()
    shutil.make_archive('/kaggle/working/Turbo_Legends_A3_Test','zip',out)
