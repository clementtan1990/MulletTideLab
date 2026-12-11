"""MSS current published month. No station assumption or cross-source interpolation."""
import datetime as d
import re, urllib.request
from html.parser import HTMLParser
URL='https://www.weather.gov.sg/weather-astronomical-and-tidal-information-monthly-data'
TZ=d.timezone(d.timedelta(hours=8))
class Rows(HTMLParser):
 def __init__(self): super().__init__(); self.rows=[]; self.row=None; self.cell=None
 def handle_starttag(self,tag,attrs):
  if tag=='tr': self.row=[]
  if tag in ('td','th') and self.row is not None: self.cell=[]
 def handle_data(self,data):
  if self.cell is not None: self.cell.append(data)
 def handle_endtag(self,tag):
  if tag in ('td','th') and self.cell is not None and self.row is not None:
   self.row.append(' '.join(''.join(self.cell).split())); self.cell=None
  if tag=='tr' and self.row is not None: self.rows.append(self.row); self.row=None

def parse(html,year,month):
 p=Rows(); p.feed(html); out={}; day=None
 for row in p.rows:
  if len(row)<3: continue
  t,h,k=row[-3:]; m=re.fullmatch(r'(\d{1,2})[.:](\d{2})\s*([ap]m)',t,re.I); height=re.fullmatch(r'(-?\d+(?:\.\d+)?)\s*m',h,re.I)
  if not m or not height or k.upper() not in ('H','L'): continue
  if len(row)>3 and re.fullmatch(r'\d{1,2}',row[0]): day=int(row[0])
  if day is None: continue
  hour=int(m[1])%12+(12 if m[3].lower()=='pm' else 0)
  ts=d.datetime(year,month,day,hour,int(m[2]),tzinfo=TZ)
  out[ts.isoformat()]=[float(height[1]),k.upper()]
 if len(out)<80 or len({x[:10] for x in out})<25: raise ValueError('Incomplete monthly table; refusing import')
 return out

def fetch_current(now):
 req=urllib.request.Request(URL,headers={'User-Agent':'MulletTideLab/0.3 (daily research refresh)'})
 with urllib.request.urlopen(req,timeout=30) as f: html=f.read().decode('utf-8',errors='replace')
 # Confirm the visible month/year, do not label a stale page as current.
 plain=re.sub(r'<[^>]+>',' ',html); plain=' '.join(plain.split())
 if not re.search(r'\b'+str(now.year)+r'\b\s*'+now.strftime('%B')+r'\b',plain,re.I): raise ValueError('Published month not confirmed')
 return parse(html,now.year,now.month)
