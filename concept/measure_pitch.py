import sys,csv,struct,collections,math,statistics
from pathlib import Path
repo=Path('D:/rust/packages/fluffy-open-scp')
sys.path.insert(0,str(repo/'investigation/sc5-asset-packager-0.8.0/engine'))
from package_io import index
from rw4_bridge import RW4
E={}
for file in ('SimCity_Game','SimCity_Graphics','SimCity_App','SimCity_DLC0','SimCityDataEP1'):
 for e in index(Path('D:/game/SimCityData')/(file+'.package'),True):
  if e.key[0]==0x2f4e681b:E[e.key]=e
rows=list(csv.DictReader(open(repo/'tmp/lod-20261216/lod.csv')))
out=[]
for row in rows:
 if row['group']!='42E1C000' or float(row['height'])<40 or row['parent'] not in ('a64ef295','a64ef286','a64ef27a'):continue
 key=tuple(int(t,16) for t in row['key1'].split(':'))
 if key not in E:continue
 raw=RW4(E[key].read())
 lines=collections.defaultdict(set)
 for sec in raw.of_type(0x20005):
  fmt,_,_,n,_,stride,ref=struct.unpack('<7I',sec.payload)
  if stride not in (40,52):continue
  for x,y,z,m,u,v in struct.iter_unpack('<fff8xI8xff'+('12x' if stride==52 else ''),raw.sections[ref].payload):
   lines[round(x,3),round(y,3),m&0xffffff,round(u,3)].add((z,v))
 pitches=collections.Counter()
 for vs in lines.values():
  vs=sorted(vs)
  for (z,v),(zz,vv) in zip(vs,vs[1:]):
   if zz-z>=12 and abs(vv-v)>=2:
    pitch=(zz-z)/abs(vv-v)
    if math.isfinite(pitch):pitches[round(pitch,2)]+=1
 if pitches and pitches.most_common()[0][1]>=4:
  pitch,hits=pitches.most_common()[0]
  out.append((row['instance'],row['parent'],row['key1'],round(float(row['height']),2),pitch,hits))
  if row['instance']=='F75FA105':print('reference',pitches.most_common(8))
with open('tmp/commercial-pitch.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow(['instance','parent','model','height_m','vertical_repeat_m','support']);w.writerows(out)
print(len(out),collections.Counter(i[4] for i in out).most_common(22))
for key in sorted(set(i[1] for i in out)):
 a=[i[4] for i in out if i[1]==key]
 if len(a)>=4:print(key,len(a),min(a),statistics.median(a),max(a))
