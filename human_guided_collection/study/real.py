"""Native USGS/ASOS/NWS replay with chronological CUDA calibration."""
import bisect
import csv
import datetime as dt
import io
import json
import re
import zipfile
from pathlib import Path
import torch
from .common import ROOT, tensor, write_json, digest
from .synthetic import World

UTC=dt.timezone.utc
START=dt.datetime(2021,1,1,tzinfo=UTC)
END=dt.datetime(2026,1,1,tzinfo=UTC)
N=int((END-START).total_seconds()//900)
CATCHMENTS=[
    {"name":"Cedar","down":"05464500","up":"05464000","station":"CID","pil":"AFDDVN"},
    {"name":"Iowa","down":"05465500","up":"05454500","station":"IOW","pil":"AFDDVN"},
    {"name":"Skunk","down":"05474000","up":"05471500","station":"BRL","pil":"AFDDVN"},
]

def timestamp(text):
    return dt.datetime.fromisoformat(text.replace("Z","+00:00")).astimezone(UTC)

def grid(records, max_age):
    """Causal last value; observations are never rounded backward in time."""
    times=tensor([r[0] for r in records])
    values=tensor([r[1] for r in records])
    order=times.argsort(stable=True)
    times=times[order];values=values[order]
    clocks=torch.arange(N,device="cuda",dtype=torch.float64)*900.
    idx=torch.searchsorted(times,clocks,right=True)-1
    valid=(idx>=0)&(clocks-times[idx.clamp_min(0)]<=max_age)
    out=values[idx.clamp_min(0)]
    return torch.where(valid,out,tensor(float("nan")))

def water(site):
    records=[];names=set()
    for path in sorted((ROOT/"data/raw/usgs").glob(site+"_*.json")):
        data=json.loads(path.read_text())
        for series in data["value"]["timeSeries"]:
            names.add(series["sourceInfo"]["siteName"])
            missing=float(series["variable"]["noDataValue"])
            for block in series["values"]:
                for entry in block["value"]:
                    value=float(entry["value"])
                    if value==missing: continue
                    time=(timestamp(entry["dateTime"])-START).total_seconds()
                    if 0<=time<N*900: records.append((time,value))
    if not records: raise ValueError(f"No valid discharge data for {site}")
    return grid(records,1800), sorted(names)

def weather(station):
    records=[]
    for path in sorted((ROOT/"data/raw/asos").glob(station+"_*.csv")):
        for row in csv.DictReader(io.StringIO(path.read_text())):
            value=row["p01i"]
            if value=="M" or value=="": continue
            value=0. if value=="T" else float(value)
            time=(timestamp(row["valid"]+"+00:00")-START).total_seconds()
            if 0<=time<N*900: records.append((time,value))
    if not records: raise ValueError(f"No weather records for {station}")
    # Latest completed hourly precipitation report, not summed overlapping reports.
    return grid(records,5400)

def reports(pil):
    records={}
    for path in sorted((ROOT/"data/raw/reports").glob(pil+"_*.zip")):
        with zipfile.ZipFile(path) as archive:
            for name in archive.namelist():
                match=re.search(r"_(\d{12})",name)
                if not match: continue
                issued=dt.datetime.strptime(match[1],"%Y%m%d%H%M").replace(tzinfo=UTC)
                text=archive.read(name).decode("utf-8",errors="replace")
                # Normalize whitespace for citation offsets; original bytes retained.
                text=" ".join(text.split())
                # Same deterministic first 6000-character view in every arm.
                records[issued]={"text":text[:6000],"full_sha256":digest(text.encode()),
                    "full_text":text,
                    "sha256":digest(text[:6000].encode()),"issue_time":issued.isoformat(),
                    "archive":str(path.relative_to(ROOT)),"member":name}
    keys=sorted(records)
    return keys,records

def date_range(start,end,days):
    current=start
    while current<end:
        yield current
        current+=dt.timedelta(days=days)

def scoped_report(body,catchment):
    """A common, outcome-blind river-specific excerpt from a multi-river product."""
    original=body.get("full_text",body["text"])
    sections=re.split(r"\$\$",original)
    pattern=r"\* WHERE\.\.\.[^*]*\b"+re.escape(catchment)+r" River\b"
    selected=[s.strip() for s in sections if re.search(pattern,s,re.IGNORECASE)]
    text=(" $$ ".join(selected) if selected else original)[:6000]
    result={k:v for k,v in body.items() if k!="full_text"}
    result.update(text=text,sha256=digest(text.encode()),excerpt_rule="matching WHERE sections; first 6000 characters")
    return result

def prepare():
    cache=ROOT/"data/processed/real_v3.pt"
    cache.parent.mkdir(parents=True,exist_ok=True)
    if cache.exists(): return torch.load(cache,weights_only=False,map_location="cuda")
    report_index={pil:reports(pil) for pil in {c["pil"] for c in CATCHMENTS}|{"FLSDVN"}}
    bundle={};summaries=[]
    cal_limit=int((dt.datetime(2023,1,1,tzinfo=UTC)-START).total_seconds()/900)
    for config in CATCHMENTS:
        downstream,down_names=water(config["down"])
        upstream,up_names=water(config["up"])
        rain=weather(config["station"])
        valid_down=downstream[:cal_limit][torch.isfinite(downstream[:cal_limit])]
        valid_up=upstream[:cal_limit][torch.isfinite(upstream[:cal_limit])]
        target_threshold=torch.quantile(valid_down,.95)
        up_threshold=torch.quantile(valid_up,.75)
        delta=upstream-torch.roll(upstream,12)
        delta[:12]=float("nan")
        delta_threshold=torch.quantile(delta[:cal_limit][torch.isfinite(delta[:cal_limit])],.6)
        raw=torch.stack((upstream,delta,rain,downstream),dim=1)
        thresholds=torch.stack((up_threshold,delta_threshold,tensor(.01),target_threshold))
        encoded=torch.where(torch.isfinite(raw),(raw>thresholds[None,:]).long(),
                            torch.full_like(raw,-1,dtype=torch.long))
        episodes=[]
        # Flood statements are native reports, filtered by catchment names.
        # This selection cannot inspect the forecast outcome.
        flood_keys,flood_lookup=report_index["FLSDVN"]
        flood_keys=[k for k in flood_keys
                    if (config["name"]+" River").lower() in flood_lookup[k]["full_text"].lower()]
        for split,start,end,step in (
            ("calibration",dt.datetime(2021,1,3,12,tzinfo=UTC),dt.datetime(2023,1,1,tzinfo=UTC),1),
            ("development",dt.datetime(2023,1,3,12,tzinfo=UTC),dt.datetime(2024,1,1,tzinfo=UTC),14),
            ("evaluation",dt.datetime(2024,1,3,12,tzinfo=UTC),END,7)):
            for instant in date_range(start,end,step):
                index=int((instant-START).total_seconds()/900)
                target_index=index+23  # last decision 14:45, target 17:45
                if target_index>=N or not torch.isfinite(downstream[target_index]): continue
                values=encoded[index:index+12].clone()
                if not bool((values>=0).any(0).all()): continue
                keys,lookup=report_index[config["pil"]]
                # Five-minute conservative receipt lag. No later product is exposed.
                eligible=keys[bisect.bisect_left(keys,instant-dt.timedelta(hours=8)):
                              bisect.bisect_right(keys,instant+dt.timedelta(minutes=160))]
                prior=[k for k in eligible if k+dt.timedelta(minutes=5)<=instant]
                future=[k for k in eligible if k+dt.timedelta(minutes=5)>instant]
                selected=(prior[-1:]+future)[:4]
                fkeys=flood_keys[bisect.bisect_left(flood_keys,instant-dt.timedelta(hours=12)):
                                bisect.bisect_right(flood_keys,instant+dt.timedelta(minutes=160))]
                fprior=[k for k in fkeys if k+dt.timedelta(minutes=5)<=instant]
                ffuture=[k for k in fkeys if k+dt.timedelta(minutes=5)>instant]
                candidates=[(k,{a:b for a,b in lookup[k].items() if a!="full_text"},config["pil"]) for k in selected]
                candidates.extend((k,scoped_report(flood_lookup[k],config["name"]),"FLSDVN") for k in (fprior[-1:]+ffuture)[:2])
                before=[r for r in candidates if r[0]+dt.timedelta(minutes=5)<=instant]
                later=[r for r in candidates if r[0]+dt.timedelta(minutes=5)>instant]
                # Future arrivals may fill remaining slots but cannot evict an
                # initially visible report. Otherwise selection would leak time.
                candidates=(sorted(before,key=lambda r:r[0])+sorted(later,key=lambda r:r[0]))[:4]
                if not candidates: continue
                packets=[]
                for rid,(issued,body,product) in enumerate(candidates):
                    arrival=max(0,int(((issued+dt.timedelta(minutes=5)-instant).total_seconds()+899)//900))
                    if arrival>=12: continue
                    packet=dict(body)
                    packet.update(id=f"r{rid}",arrival=arrival,expires=12,group="NWS_DVN",product=product)
                    packets.append(packet)
                if not packets: continue
                target=int(downstream[target_index]>target_threshold)
                # Entire fortnight across all sites is one analysis cluster.
                cluster=(instant.date()-dt.date(2021,1,1)).days//14
                episodes.append({"id":f"{config['name']}_{instant.date()}","split":split,
                    "group":f"fortnight_{cluster}","values":values,"truth":target,
                    "reports":packets,"start_time":instant.isoformat()})
        calibration=[e for e in episodes if e["split"]=="calibration"]
        features=torch.stack([e["values"] for e in calibration])
        labels=tensor([e["truth"] for e in calibration])
        # Empirical trajectory mixture retains dependence among source features
        # and times. Each calibration trajectory is a latent hypothesis.
        probability=torch.where(features<0,tensor(.5),
                     torch.where(features.bool(),tensor(.85),tensor(.15))).permute(1,0,2)
        bundle[config["name"]]={"config":config,"episodes":episodes,"likelihood":probability,
            "labels":labels,"thresholds":thresholds,
            "source_names":(
                f"upstream {config['up']} discharge above calibration 75th percentile",
                f"upstream {config['up']} three-hour rise above calibration 60th percentile",
                f"ASOS {config['station']} latest hourly precipitation exceeds 0.01 inch",
                f"downstream {config['down']} current discharge above calibration 95th percentile")}
        summaries.append({"catchment":config,"downstream_names":down_names,"upstream_names":up_names,
            "thresholds":thresholds.tolist(),"calibration_cases":len(calibration),
            "calibration_positive":int(labels.sum()),
            "episodes_by_split":{s:sum(e["split"]==s for e in episodes)
                                 for s in ("calibration","development","evaluation")},
            "flood_report_episodes_by_split":{s:sum(any(r["product"]=="FLSDVN" for r in e["reports"])
                    for e in episodes if e["split"]==s) for s in ("calibration","development","evaluation")},
            "test_outcomes_inspected":False})
    torch.save(bundle,cache)
    write_json(ROOT/"runtime/real_data_summary.json",summaries)
    return bundle

def worlds(split):
    bundle=prepare();result=[]
    for name,data in bundle.items():
        for e in data["episodes"]:
            if e["split"]!=split: continue
            world=World(e["id"],split,e["group"],name,"native",e["values"],e["truth"],
                        e["reports"],float(data["labels"].mean()),"real",e["start_time"],
                        data["source_names"],data["likelihood"])
            world.calibration_labels=data["labels"]
            result.append(world)
    return result

if __name__=="__main__":
    prepare()
    print((ROOT/"runtime/real_data_summary.json").read_text())
