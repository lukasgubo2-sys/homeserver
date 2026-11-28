# Fuellt die Wochen-Verlaufssensoren aus der HA-Langzeitstatistik (Stundenmittel)
import sqlite3,json,os,time,urllib.request
T=os.environ['T']; API='http://127.0.0.1:8123/api/states/'
c=sqlite3.connect('file:'+os.path.expanduser('~/homeassistant/')+'config/home-assistant_v2.db?mode=ro',uri=True)
end=int(time.time()//3600*3600); start=end-168*3600
def series(ent):
    d={int(ts):m for ts,m in c.execute('select s.start_ts,s.mean from statistics s join statistics_meta m on s.metadata_id=m.id where m.statistic_id=? and s.start_ts>=? and s.start_ts<?',(ent,start,end))}
    return [d.get(start+i*3600) for i in range(168)]
def put(e,attrs):
    cur=json.load(urllib.request.urlopen(urllib.request.Request(API+e,headers={'Authorization':'Bearer '+T})))
    a=dict(cur['attributes']); a.update(attrs)
    urllib.request.urlopen(urllib.request.Request(API+e,data=json.dumps({'state':time.strftime('%H:%M'),'attributes':a}).encode(),method='POST',headers={'Authorization':'Bearer '+T,'Content-Type':'application/json'}))
for r in ['wohnzimmer','lukas_wohnzimmer','elternschlafzimmer','bad','aussen']:
    t=series('sensor.waermepumpe_aussentemperatur' if r=='aussen' else f'sensor.{r}_temperatur'); h=series(f'sensor.{r}_luftfeuchtigkeit')
    put(f'sensor.display_woche_{r}',{'t':','.join('' if v is None else '%.1f'%v for v in t),'h':','.join('' if v is None else str(round(v)) for v in h)})
    print(r,sum(v is not None for v in t),'/168')

# Energie (Detailseiten Netz/Phasen): mittlere Leistung pro Stunde in W aus den kWh-Zaehlern.
# Statistik-Zeile mit start_ts=t gilt fuer [t, t+1h); sum/state sind die Werte am Ende der Stunde.
def zaehler(ent):
    d={int(ts):(sm,st) for ts,sm,st in c.execute('select s.start_ts,s.sum,s.state from statistics s join statistics_meta m on s.metadata_id=m.id where m.statistic_id=? and s.start_ts>=? and s.start_ts<?',(ent,start-3600,end))}
    w=[]
    for i in range(168):
        t=start+i*3600; a=d.get(t-3600); b=d.get(t)
        w.append((b[0]-a[0])*1000 if a and b and a[0] is not None and b[0] is not None else None)
    letzt=d.get(end-3600)
    return w,(letzt[1] if letzt else None)
attrs={}; z={}
fmtw=lambda vals: ','.join('' if v is None else str(round(v)) for v in vals)
for key,ent in (('bezug','sensor.netzbezug'),('einsp','sensor.einspeisung'),('solar','sensor.balkonkraftwerk_energie')):
    w,zs=zaehler(ent); attrs[key]=fmtw(w); z['z_'+key]=zs
for p in 'abc':
    wb,zb=zaehler(f'sensor.strom_phase_{p}_bezug'); we,ze=zaehler(f'sensor.strom_phase_{p}_einspeisung')
    attrs[p]=fmtw([(x-y) if x is not None and y is not None else None for x,y in zip(wb,we)])
    z[f'z_{p}_b']=zb; z[f'z_{p}_e']=ze
# Stunden vor Einfuehrung der verrechneten Zaehler: aus der Summe der Phasen ergaenzen
summe=[sum(float(x) for x in t) if all(t) else None for t in zip(*(attrs[p].split(',') for p in 'abc'))]
for key,f in (('bezug',lambda n:max(n,0)),('einsp',lambda n:max(-n,0))):
    alt=attrs[key].split(',')
    attrs[key]=','.join(a if a else ('' if n is None else str(round(f(n)))) for a,n in zip(alt,summe))
attrs.update({k:v for k,v in z.items() if v is not None})
put('sensor.display_woche_energie',attrs)
print('energie',{k:sum(1 for x in attrs[k].split(',') if x) for k in ('bezug','einsp','solar','a','b','c')},'zaehler',z)
