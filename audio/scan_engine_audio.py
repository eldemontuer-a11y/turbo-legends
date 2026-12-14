import json, re, io, zipfile, subprocess, pathlib, sys, concurrent.futures, hashlib
import numpy as np
from scipy.ndimage import gaussian_filter1d

ROOT=pathlib.Path("audio_scan_output")
ROOT.mkdir(exist_ok=True)
SR=44100

def safe_name(s):
    return re.sub(r"[^a-zA-Z0-9._-]+","_",s)[:110]

def render(z, rows, out):
    refs=np.array(sorted(rows),dtype=float)
    if len(refs)<4 or refs[-1]-refs[0]<1500 or refs[0]<300 or refs[-1]>15000:
        return None
    t=np.arange(int(13.4*SR))/SR
    # Similar acceleration/shift/deceleration trajectory to approved E36, scaled to actual RPM coverage.
    xp=[0,.7,1.1,4.05,4.25,4.48,7.15,7.37,7.60,10.20,10.50,13.0,13.4]
    yp=[0,0,.13,1,.62,.56,1,.65,.59,1,.94,0,0]
    lp=[0,0,1,1,0,1,1,0,1,1,0,0,0]
    r=refs[0]+(refs[-1]-refs[0])*np.interp(t,xp,yp)
    r=gaussian_filter1d(r,SR*.012)
    load=gaussian_filter1d(np.interp(t,xp,lp),SR*.012)
    accum=np.zeros((len(t),2),np.float32)
    k=np.clip(np.searchsorted(refs,r,side="right")-1,0,len(refs)-2)
    f=np.clip((r-refs[k])/(refs[k+1]-refs[k]),0,1)
    for j,ref in enumerate(refs):
        names=rows[float(ref)]
        for v,name in enumerate(names):
            data=z.read(name)
            dec=subprocess.run(["ffmpeg","-v","error","-i","pipe:0","-f","f32le","-ac","2","-ar",str(SR),"pipe:1"],input=data,capture_output=True,check=True)
            a=np.frombuffer(dec.stdout,dtype="<f4").reshape(-1,2).copy()
            if len(a)<SR*.05 or not np.isfinite(a).all() or np.max(np.abs(a))<1e-6:
                raise ValueError("Invalid/silent loop: "+name)
            # overlap the loop seam, preserving the original timbre.
            n=min(int(SR*.007),len(a)//10)
            if n>1:
                fade=np.linspace(0,1,n)[:,None]
                a=np.concatenate((a[n:-n],a[-n:]*(1-fade)+a[:n]*fade))
            phase=np.cumsum(r/ref)%len(a)
            i=phase.astype(np.int64); frac=(phase-i)[:,None]
            sample=a[i]*(1-frac)+a[(i+1)%len(a)]*frac
            w=np.where(k==j,np.cos(f*np.pi/2),np.where(k+1==j,np.sin(f*np.pi/2),0))
            if len(names)==2:w*=np.sqrt(load if v==1 else 1-load)
            else:w*=.35+.65*load
            accum+=sample*w[:,None]
    fade=np.minimum(1,np.minimum(t/.05,(13.4-t)/.08))
    accum*=fade[:,None]
    peak=float(np.max(np.abs(accum)))
    if not np.isfinite(peak) or peak<1e-5:raise ValueError("silent render")
    accum*=min(1.0,.90/peak)
    subprocess.run(["ffmpeg","-v","error","-y","-f","f32le","-ar",str(SR),"-ac","2","-i","pipe:0","-codec:a","libmp3lame","-b:a","192k",str(out)],input=accum.astype("<f4").tobytes(),check=True)
    return {"preview":out.name,"rpm":refs.tolist(),"load_variants":sum(len(x) for x in rows.values()),"peak":peak}

def inspect(src):
    name,url=src["name"],src["url"]
    dest=ROOT/name;dest.mkdir(exist_ok=True)
    archive=dest/"download.zip"
    report={"pack":name,"source":url,"publication_license":"unverified","status":"not downloaded","banks":[],"previews":[]}
    try:
        subprocess.run(["curl","--fail","--location","--max-time","180","--retry","1","--user-agent","Mozilla/5.0",url,"-o",str(archive)],check=True,capture_output=True)
        report["bytes"]=archive.stat().st_size
        with zipfile.ZipFile(archive) as z:
            paths=z.namelist()
            lookup={p.lower().replace("\\","/"):p for p in paths}
            audio=[p for p in paths if p.lower().endswith((".wav",".ogg",".mp3",".flac"))]
            report["audio_files"]=audio
            report["license_candidates"]=[p for p in paths if re.search(r"(^|/)(license|licence|credits|readme|copyright)",p,re.I)]
            report["status"]="inspected"
            for p in paths:
                if not p.lower().endswith(".sfxblend2d.json"):continue
                try:
                    raw=z.read(p).decode("utf-8-sig")
                    data=json.loads(re.sub(r",\s*([}\]])",r"\1",raw))
                    variants=data.get("samples",[])
                    if not isinstance(variants,list):continue
                    rows={}
                    missing=[]
                    for group in variants[:2]:
                        if not isinstance(group,list):continue
                        for row in group:
                            if not isinstance(row,list) or len(row)<2 or not isinstance(row[0],str):continue
                            f=row[0].lower().replace("\\","/").lstrip("/")
                            actual=lookup.get(f)
                            if actual is None:
                                missing.append(row[0]);continue
                            try:r=float(row[1])
                            except (ValueError,TypeError):continue
                            if r<=0:continue
                            rows.setdefault(r,[]).append(actual)
                    is_exhaust=bool(re.search(r"exhaust|(?:^|[_/.-])exh(?:[_/.-]|[0-9])",p,re.I) or any(re.search(r"exhaust|(?:^|[_/.-])exh(?:[_/.-]|[0-9])",x,re.I) for a in rows.values() for x in a))
                    b={"blend":p,"exhaust":is_exhaust,"rpms":sorted(rows),"missing":missing,"samples":rows}
                    report["banks"].append(b)
                    if is_exhaust and not missing and len(rows)>=4:
                        b["preview_candidate"]=True
                        out=dest/(safe_name(pathlib.PurePosixPath(p).name)+"_acceleration.mp3")
                        try:
                            result=render(z,rows,out)
                            if result:report["previews"].append(result)
                        except Exception as e:b["render_error"]=str(e)[:500]
                except Exception as e:report["banks"].append({"blend":p,"error":str(e)[:500]})
    except Exception as e:report["error"]=str(e)[:500]
    finally:
        archive.unlink(missing_ok=True)
        (dest/"report.json").write_text(json.dumps(report,indent=2,ensure_ascii=False))
        print(name,report["status"],"audio",len(report.get("audio_files",[])),"banks",len(report["banks"]),"previews",len(report["previews"]),flush=True)
    return report

if __name__=="__main__":
    sources=json.loads(pathlib.Path("audio/beamng_sources.json").read_text())
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        reports=list(pool.map(inspect,sources))
    summary=[{k:v for k,v in x.items() if k not in ("audio_files","banks")} | {"audio_count":len(x.get("audio_files",[])),"bank_count":len(x["banks"]),"exhaust_count":sum(bool(b.get("exhaust")) for b in x["banks"])} for x in reports]
    (ROOT/"summary.json").write_text(json.dumps(summary,indent=2,ensure_ascii=False))
    print(json.dumps(summary,ensure_ascii=False))
