import json, pathlib, urllib.error, urllib.request, urllib.parse, re, html, hashlib, subprocess, concurrent.futures, time
ROOT=pathlib.Path("missing_recording_candidates")
ROOT.mkdir(exist_ok=True)
groups=json.loads(pathlib.Path("audio/real_recording_targets.json").read_text())
groups=[g for g in groups if g["id"] in {"V8_US","V8_EU","V8_turbo","V10","V12","Flat4","Flat6","W16"}]
limited=False
UA="TurboLegendsAudioResearch/1.0 (Wikimedia Commons attribution-preserving research; https://github.com/eldemontuer-a11y/turbo-legends)"
def request(url, max_bytes=40*1024*1024):
    global limited
    if limited: raise RuntimeError("Not attempted: provider rate limit; no further requests in this run")
    time.sleep(5)
    req=urllib.request.Request(url,headers={"User-Agent":UA})
    try:
        with urllib.request.urlopen(req,timeout=35) as f:
            b=f.read(max_bytes+1)
            if len(b)>max_bytes: raise ValueError("File exceeds size limit")
            return b
    except urllib.error.HTTPError as e:
        if e.code==429:
            limited=True
            print("Rate limit encountered; stopping requests. Retry-After:",e.headers.get("Retry-After"),flush=True)
        raise
def plain(s):
    return html.unescape(re.sub(r"<[^>]*>","",s or "")).strip()
def info(title):
    q={"action":"query","format":"json","formatversion":"2","titles":"File:"+title,"prop":"imageinfo","iiprop":"url|mime|size|extmetadata","iiextmetadatafilter":"Artist|Credit|LicenseShortName|LicenseUrl|ImageDescription|Attribution|Restrictions"}
    obj=json.loads(request("https://commons.wikimedia.org/w/api.php?"+urllib.parse.urlencode(q),3*1024*1024))
    page=obj["query"]["pages"][0]
    ii=page["imageinfo"][0]
    meta={k:plain(v["value"]) for k,v in ii.get("extmetadata",{}).items()}
    license=meta.get("LicenseShortName","")
    if not re.match(r"^(CC BY(?:-SA)? [1-4]\.[0-9]|CC0|Public domain)",license,re.I):raise ValueError("No recognized reuse license: "+license)
    if not meta.get("Artist") and not meta.get("Attribution") and not re.match(r"CC0|Public domain",license,re.I):raise ValueError("Missing author")
    if "audio" not in ii.get("mime","") and ii.get("mime")!="application/ogg":raise ValueError("Not audio")
    return ii,meta
def process(g):
    d=ROOT/g["id"];d.mkdir(exist_ok=True)
    records=[]
    for n,title in enumerate(g["files"],1):
        item={"title":title,"status":"candidate only","changed":False,"source_page":"https://commons.wikimedia.org/wiki/File:"+urllib.parse.quote(title.replace(" ","_")),"engine_note":g["note"]}
        try:
            ii,meta=info(title)
            item.update({"source_page":ii.get("descriptionurl",item["source_page"]),"metadata":meta,"original_url":ii["url"]})
            data=request(ii["url"])
            if len(data)!=ii["size"]:raise ValueError("Incomplete transfer")
            p=d/(str(n)+"_original"+pathlib.Path(title).suffix.lower())
            p.write_bytes(data)
            probe=subprocess.run(["ffprobe","-v","error","-show_entries","format=duration:stream=codec_name,codec_type,sample_rate,channels","-of","json",str(p)],capture_output=True,check=True)
            item.update({"file":p.name,"sha256":hashlib.sha256(data).hexdigest(),"probe":json.loads(probe.stdout),"status":"downloaded_original_unvalidated"})
        except Exception as e:
            item["status"]="failed"
            item["error"]=str(e)
            if "p" in locals() and p.exists() and not any(x.get("file")==p.name for x in records):p.unlink()
        records.append(item)
        time.sleep(.15)
    out={"id":g["id"],"family":g["family"],"note":g["note"],"results":records}
    (d/"sources_and_licenses.json").write_text(json.dumps(out,ensure_ascii=False,indent=2))
    print(g["id"],[(x["status"],x.get("error","")) for x in records],flush=True)
    return out
result=[process(g) for g in groups]
(ROOT/"summary.json").write_text(json.dumps(result,ensure_ascii=False,indent=2))
(ROOT/"READ_ME.txt").write_text("Original recordings only. Not RPM banks. No quality validation or integration. Each folder includes original author, source and license metadata. Check source page and exact engine generation before any reuse. Preserve attribution; share-alike applies to adaptations where applicable. E36 validated reference is kept separately. Do not treat other recordings as approved.")
print("Families with files:",sum(any(x["status"]=="downloaded_original_unvalidated" for x in r["results"]) for r in result),"/",len(groups))
