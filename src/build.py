import csv,json,datetime as d,math,urllib.request,os,hashlib,base64
from pathlib import Path
from bisect import bisect_right
ROOT=Path(__file__).resolve().parents[1]; DATA=ROOT/'data'; TZ=d.timezone(d.timedelta(hours=8))
def read(n):
 with (DATA/n).open() as f:return list(csv.DictReader(f))
def dt(s):
 t=d.datetime.fromisoformat(s)
 return t.replace(tzinfo=TZ) if t.tzinfo is None else t.astimezone(TZ)
def write(n,rows,fields):
 with (DATA/n).open('w') as f:w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
def region_for(location):
 l=location.lower()
 if 'hantu' in l:return 'western'
 if any(z in l for z in ('kusu','john','lazarus','seringat')):return 'core'
 if any(z in l for z in ('changi','nsrcc','tanah merah')):return 'eastern'
 return 'unknown'
r=read('catches.csv'); fields=list(r[0]) if r else ['catch_id','angler','timestamp_sgt','species','location','region','session_id','photo','notes']; key=os.getenv('OPENAI_API_KEY'); seen={x['photo'] for x in r}
for p in sorted((ROOT/'photos/inbox').rglob('*')):
 if p.suffix.lower() not in ('.jpg','.jpeg','.png','.webp'):continue
 h=hashlib.sha256(p.read_bytes()).hexdigest(); ident='P'+h[:16]
 if any(x['catch_id']==ident for x in r) or str(p.relative_to(ROOT/'photos/inbox')) in seen:continue
 if not key or '--offline' in __import__('sys').argv:continue
 parts=p.relative_to(ROOT/'photos/inbox').parts; angler=parts[0] if parts[0] in ('C','M') else ''
 if not angler: print('Photo must be under C or M:',p.name); continue
 mime={'.jpg':'jpeg','.jpeg':'jpeg','.png':'png','.webp':'webp'}[p.suffix.lower()]
 payload={'model':os.getenv('VISION_MODEL','gpt-4.1-mini'),'messages':[{'role':'user','content':[{'type':'text','text':'Extract original photo date and time (not phone clock), species DSM or Milkfish or Unknown. Return JSON keys timestamp_sgt (YYYY-MM-DD HH:MM or empty if any part uncertain), species, notes. Never guess year or location.'},{'type':'image_url','image_url':{'url':f'data:image/{mime};base64,'+base64.b64encode(p.read_bytes()).decode()}}]}],'response_format':{'type':'json_object'}}
 try:
  req=urllib.request.Request('https://api.openai.com/v1/chat/completions',json.dumps(payload).encode(),{'Authorization':'Bearer '+key,'Content-Type':'application/json'}); a=json.load(urllib.request.urlopen(req,timeout=90)); v=json.loads(a['choices'][0]['message']['content']); 
  if not v.get('timestamp_sgt') or v.get('species') not in ('DSM','Milkfish'):
   print('Missing timestamp/species; add manually:',p.name); continue
  dt(v['timestamp_sgt'])
  location=parts[1] if len(parts)>2 else 'Unknown'
  region=region_for(location)
  r.append(dict(catch_id=ident,angler=angler,timestamp_sgt=v.get('timestamp_sgt') or '',species=v.get('species') or 'Unknown',location=location,region=region,session_id='',photo=str(p.relative_to(ROOT/'photos/inbox')),notes=v.get('notes') or ''))
 except Exception as e: print('Photo failed:',p.name,type(e).__name__)
write('catches.csv',r,fields)
now=d.datetime.now(TZ).date(); errors=[]; series={}; validation={}
if '--offline' not in __import__('sys').argv:
 try:
  from tide_engine import generate
  dates=[]
  for x in r:
   try: dates.append(dt(x['timestamp_sgt']).date())
   except (ValueError,TypeError): pass
  series,validation=generate(now,dates)
 except Exception as e:
  print('Harmonic engine failed:',e,flush=True)
  errors.append("Harmonic engine unavailable: "+str(e))
# All offshore catches use a common proxy, not a site-specific station.
manual={dt(x['timestamp_sgt']).isoformat():[float(x['height']),x['type']] for x in read('extrema.csv') if x['station']=='Tanjong Pagar'}
def feature(t,values):
 k=sorted(values);s=t.isoformat();i=bisect_right(k,s)
 if not 0<i<len(k):return None
 a,b=k[i-1:i+1];h0,c0=values[a];h1,c1=values[b];span=(dt(b)-dt(a)).total_seconds()/3600
 if not 2<=span<=12 or c0==c1:return None
 u=(t-dt(a)).total_seconds()/3600/span;h=h0+(h1-h0)*(1-math.cos(math.pi*u))/2;phase=('Flood' if c0=='L' else 'Ebb');stage=('Early ' if u<.5 else 'Late ')+phase.lower();return dict(height=round(h,2),stage=stage,range=round(abs(h1-h0),2),relative=round((h-min(h0,h1))/abs(h1-h0),3) if h1!=h0 else None,rate=round((h1-h0)*math.pi*math.sin(math.pi*u)/(2*span),3))
for x in r:
 x['region']=region_for(x['location'])
 x['tide']=None;x['source']='';x['manual_tide']=None
 try:
  t=dt(x['timestamp_sgt'])
  if x['region'] in ('core','western'):
   x['manual_tide']=feature(t,manual)
   x['tide']=feature(t,series)
   if x['tide']: x['source']='TICON-4 Tanjong Pagar proxy (approximate datum)'
   elif x['manual_tide']: x['tide']=x['manual_tide'];x['source']='Tanjong Pagar screenshot'
 except (ValueError,TypeError): pass
 if x['timestamp_sgt']=='2024-10-31 14:28' and x['region']=='western':
  x['manual_tide']=dict(height=1.37,stage='Ebb (mid)',range=None,relative=None,rate=-.5)
  if not x['tide']:x['tide']=x['manual_tide'];x['source']='Tanjong Pagar hourly screenshot'
# Only aggregate statistics are published; individual records remain in GitHub.
from collections import Counter, defaultdict
research={}
daily={x['date']:float(x['high'])-float(x['low']) for x in read('daily_ranges.csv')}
for group,regions in {'offshore':('core','western'),'core':('core',),'western':('western',),'eastern':('eastern',)}.items():
 a=[x for x in r if x['species']=='DSM' and x['region'] in regions]
 matched=[x for x in a if x['tide'] and x['source'].startswith('TICON-4')]
 sessions=defaultdict(list)
 for x in matched: sessions[x['session_id'] or x['angler']+'-'+x['timestamp_sgt'][:10]].append(x)
 stages=Counter(); heights=Counter()
 for items in sessions.values():
  for x in items:
   stages[x['tide']['stage']]+=1/len(items)
   h=x['tide']['height']; heights[str(math.floor(h*2)/2)]+=1/len(items)
 ranges=Counter(); manual_stages=Counter(); manual_heights=[]
 for x in a:
  if x['timestamp_sgt'][:10] in daily:
   v=daily[x['timestamp_sgt'][:10]]; ranges[str(math.floor((v+1e-8)*2)/2)]+=1
  if x['manual_tide']:
   manual_stages[x['manual_tide']['stage']]+=1; manual_heights.append(x['manual_tide']['height'])
 research[group]={'daily_ranges':dict(ranges),'manual_stages':dict(manual_stages),'manual_heights':manual_heights,'total':len(a),'matched':len(matched),'sessions':len(sessions),'stages':dict(stages),'heights':dict(heights),'manual_matches':sum(bool(x['manual_tide']) for x in a)}
official={}
cache=DATA/'official_mss_cache.json'
if cache.exists():
 try: official=json.loads(cache.read_text())
 except (ValueError,OSError): errors.append('Official cache unreadable')
if '--offline' not in __import__('sys').argv:
 try:
  from official_tides import fetch_current
  official.update(fetch_current(now))
  cache.write_text(json.dumps(official,sort_keys=True))
 except Exception as e: errors.append('Official source unavailable: '+str(e))
(ROOT/'docs/data.json').write_text(json.dumps(dict(total_records=len(r),species_counts=dict(Counter(x['species'] for x in r)),research=research,extrema=series,official=official,manual=manual,errors=errors,validation=validation,updated=d.datetime.now(TZ).isoformat())))
print('Built',len(r),'records;',len(series),'harmonic extrema;',len(official),'official extrema')
