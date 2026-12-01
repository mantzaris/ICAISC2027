#!/usr/bin/env python3
"""Download/extract Gazebo Harmonic under project cache; never install packages."""
import argparse,gzip,hashlib,json,os,re,subprocess,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CACHE=ROOT/'cache/gazebo';PREFIX=CACHE/'root';DEBS=CACHE/'debs'

def fields(text):
 result={};key=None
 for line in text.splitlines():
  if line.startswith(' ') and key: result[key]+=' '+line.strip()
  elif ': ' in line:key,value=line.split(': ',1);result[key]=value
 return result

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--download',action='store_true');args=parser.parse_args()
 CACHE.mkdir(parents=True,exist_ok=True);DEBS.mkdir(exist_ok=True);PREFIX.mkdir(exist_ok=True)
 official={r['Package']:r for r in (fields(x) for x in gzip.decompress((ROOT/'work/fidelity/gazebo-Packages.gz').read_bytes()).decode().split('\n\n')) if r.get('Architecture') in ('amd64','all') and 'Package' in r}
 installed={}
 for line in subprocess.check_output(['dpkg-query','-W','-f=${Package}\t${Version}\t${Status}\n'],text=True).splitlines():
  p,v,status=line.split('\t',2)
  if status=='install ok installed':installed[p]=v
 def parse(atom):
  match=re.match(r'([\w.+-]+)(?::\w+)?(?:\s*\((>=|<=|=|>>|<<)\s*([^\)]+)\))?',atom.strip())
  if not match:raise ValueError('unparsed dependency: '+atom)
  return match.groups()
 def satisfied(dep):
  p,op,v=parse(dep)
  return p in installed and (not op or subprocess.call(['dpkg','--compare-versions',installed[p],op,v])==0)
 selected={};pending=['gz-sim8-cli','gz-tools2','python3-gz-sim8','libgz-physics7-dartsim']
 while pending:
  atom=pending.pop();p,op,version=parse(atom)
  if satisfied(atom):continue
  if p in selected:continue
  if p in official:record=dict(official[p]);record['source']='osrf_official'
  else:
   text=subprocess.check_output(['apt-cache','show',p],text=True,stderr=subprocess.DEVNULL)
   candidates=[fields(x) for x in text.split('\n\n') if x.strip()]
   candidates=[x for x in candidates if 'Filename' in x and (not op or subprocess.call(['dpkg','--compare-versions',x['Version'],op,version])==0)]
   if not candidates:
    provider=p+'t64'
    supplied=subprocess.run(['apt-cache','show',provider],capture_output=True,text=True)
    candidates=[fields(x) for x in supplied.stdout.split('\n\n') if x.strip()]
    candidates=[x for x in candidates if 'Filename' in x and any(parse(z)[0]==p for z in x.get('Provides','').split(',') if z.strip()) and (not op or subprocess.call(['dpkg','--compare-versions',x['Version'],op,version])==0)]
   if not candidates:raise ValueError('no available dependency package: '+atom)
   record=dict(candidates[0]);record['source']='ubuntu_apt_metadata'
  if op and subprocess.call(['dpkg','--compare-versions',record['Version'],op,version])!=0:raise ValueError('official dependency version mismatch')
  selected[p]=record
  for group in (record.get('Pre-Depends','')+','+record.get('Depends','')).split(','):
   options=[x.strip() for x in group.split('|') if x.strip()]
   if options and not any(satisfied(x) for x in options):pending.append(options[0])
 report={'status':'resolved_not_installed','prefix':str(PREFIX.relative_to(ROOT)),'selected_packages':{p:{k:v for k,v in r.items() if k in ['Version','Size','Installed-Size','SHA256','Filename','source']} for p,r in sorted(selected.items())},'download_bytes':sum(int(r.get('Size',0)) for r in selected.values()),'installed_kib':sum(int(r.get('Installed-Size',0)) for r in selected.values()),'system_packages_modified':False,'gpu_work':False}
 (ROOT/'data/manifests/local_gazebo_dependencies.json').write_text(json.dumps(report,indent=2)+'\n')
 print(len(selected),'packages;',report['download_bytes'],'download bytes;',report['installed_kib'],'extracted KiB',flush=True)
 if not args.download:return
 downloaded=[]
 for p,r in sorted(selected.items()):
  destination=DEBS/Path(r['Filename']).name
  if not destination.exists():
   if r['source']=='osrf_official':
    with urllib.request.urlopen('https://packages.osrfoundation.org/gazebo/ubuntu-stable/'+r['Filename'],timeout=90) as response:destination.write_bytes(response.read())
   else:
    subprocess.run(['apt-get','download',r['Package']+'='+r['Version']],cwd=DEBS,check=True,stdout=subprocess.DEVNULL)
    if not destination.exists():
     for candidate in DEBS.glob(r['Package']+'_*.deb'):
      fields_out=subprocess.check_output(['dpkg-deb','-f',str(candidate),'Package','Version'],text=True)
      if 'Package: '+r['Package'] in fields_out and 'Version: '+r['Version'] in fields_out:
       candidate.rename(destination);break
  digest=hashlib.sha256(destination.read_bytes()).hexdigest()
  if digest!=r['SHA256']:raise ValueError('package checksum mismatch: '+p)
  subprocess.run(['dpkg-deb','-x',str(destination),str(PREFIX)],check=True)
  downloaded.append({'package':p,'version':r['Version'],'path':str(destination.relative_to(ROOT)),'sha256':digest})
  print('extracted',p,flush=True)
 report['status']='extracted_project_local_not_system_installed';report['downloaded']=downloaded
 (ROOT/'data/manifests/local_gazebo_dependencies.json').write_text(json.dumps(report,indent=2)+'\n')

if __name__=='__main__':main()
