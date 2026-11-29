"""Bounded, fail-closed numeric collectors. No external HTML treated as measurements."""
import csv, datetime as dt, io, json, math, re, subprocess, tempfile, unicodedata
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.parse import urljoin,urlsplit, urlencode
from html.parser import HTMLParser
ROOT=Path(__file__).resolve().parents[1]/'public/data'
def norm(s):return ''.join(c for c in unicodedata.normalize('NFD',str(s).lower()) if not unicodedata.combining(c))
def get(url,limit=40_000_000):
    if urlsplit(url).scheme!='https': raise ValueError('HTTPS obligatorio')
    with urlopen(Request(url,headers={'User-Agent':'SIO-Chaco/1.0 (public statistics)'}),timeout=25) as r:
        if urlsplit(r.geturl()).scheme!='https':raise ValueError('Redirección insegura')
        data=r.read(limit+1)
    if len(data)>limit:raise ValueError('Tamaño excedido')
    return data
def pdf(url):
    data=get(url)
    if not data.startswith(b'%PDF'):raise ValueError('No es PDF')
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/'a.pdf';p.write_bytes(data)
        return subprocess.check_output(['pdftotext','-layout',str(p),'-'],timeout=40).decode('utf8')
def row_values(page, count):
    rows=re.findall(r'^\s*Gran Resistencia\s+(.+)$',page,re.M)
    hits=[]
    for row in rows:
        row=re.sub(r'\(\s*\d+\s*\)|[¹²³*]','',row)
        if not re.fullmatch(r'\s*(?:\d{1,3},\d+\s*){'+str(count)+r'}',row):continue
        hits.append([float(x.replace(',','.')) for x in re.findall(r'\d{1,3},\d+',row)])
    if len(hits)!=1:raise ValueError('Fila de Gran Resistencia ambigua o ausente')
    if not all(0<=v<=100 for v in hits[0]):raise ValueError('Fuera de rango')
    return hits[0]
def labor_parse(text):
    pages=[p for p in text.split('\f') if re.search(r'Cuadro\s+3\.2\b',p) and all(t in norm(p) for t in ['actividad','empleo','desocupacion','subocupacion','gran resistencia'])]
    if len(pages)!=1:raise ValueError('No se identificó cuadro 3.2')
    a=row_values(pages[0],7)
    if not a[1]<=a[0] or abs((a[0]-a[1])*100/max(a[0],0.01)-a[2])>0.8:raise ValueError('Tasas laborales inconsistentes')
    return [a[i] for i in [0,1,2,4]]
def poverty_parse(text):
    pages=[p for p in text.split('\f') if re.search(r'Cuadro\s+4\.1\b',p) and all(t in norm(p) for t in ['pobreza','indigencia','hogares','personas','gran resistencia'])]
    if len(pages)!=1:raise ValueError('No se identificó cuadro de pobreza 4.1')
    a=row_values(pages[0],4)
    if a[2]>a[0] or a[3]>a[1]:raise ValueError('Indigencia superior a pobreza')
    return a
LAB=[('activity','Tasa de actividad','Población total'),('employment','Tasa de empleo','Población total'),('unemployment','Tasa de desocupación','Población económicamente activa'),('underemployment','Tasa de subocupación','Población económicamente activa')]
POV=[('poverty-hh','Hogares bajo la línea de pobreza','Hogares'),('poverty','Personas bajo la línea de pobreza','Personas'),('indigence-hh','Hogares bajo la línea de indigencia','Hogares'),('indigence','Personas bajo la línea de indigencia','Personas')]
def eph_items(values,defs,period,topic,url):
    return [dict(id=f'gr-{mid}-{period}',series_id='gr-'+mid,title=title,topic=topic,territory='Gran Resistencia',level='aglomerado',value=v,unit='%',period=period,source='INDEC · EPH',url=url,universe=uni+' del aglomerado',notes='EPH: estimación muestral. Consultar coeficientes de variación y notas del cuadro original. No extrapolar a toda la provincia.') for (mid,title,uni),v in zip(defs,values)]
class Links(HTMLParser):
    def __init__(self):super().__init__();self.links=[]
    def handle_starttag(self,tag,attrs):
        if tag=='a':self.links.append(dict(attrs).get('href',''))
def indec_links(url,pattern):
    p=Links();p.feed(get(url,6_000_000).decode('utf8','replace'))
    return sorted({urljoin(url,x) for x in p.links if re.search(pattern,x,re.I) and urlsplit(urljoin(url,x)).hostname in ('www.indec.gob.ar','indec.gob.ar','biblioteca.indec.gob.ar')},reverse=True)
def labor():
    now=dt.date.today(); year=now.year; q=(now.month-1)//3+1
    # latest two completed quarters; report is published in the following quarter.
    periods=[]
    for off in (1,2):
        z=year*4+q-1-off;y,k=divmod(z,4);periods.append((y,k+1))
    out=[]; failures=[]
    for y,k in periods:
        u=f'https://biblioteca.indec.gob.ar/bases/minde/mercado_trabajo_eph_{k}trim{str(y)[-2:]}.pdf'
        try:
            t=pdf(u);expected=['primer','segundo','tercer','cuarto'][k-1]
            if not re.search(expected+r'\s+trimestre\s+de\s+'+str(y),norm(t[:12000])):raise ValueError('Período no coincide')
            out+=eph_items(labor_parse(t),LAB,f'{y}-Q{k}','Empleo',u)
        except Exception as e:failures.append(f'{y}-Q{k}: {e}')
    if not out:raise ValueError('; '.join(failures))
    return out,failures
def poverty():
    urls=indec_links('https://www.indec.gob.ar/indec/web/Nivel4-Tema-4-46-152',r'eph_pobreza_(?:03|09)_\d{2}[^/]*\.pdf')
    if not urls:raise ValueError('Índice no expone enlaces PDF reconocibles')
    urls=sorted(urls,key=lambda u:(int(re.search(r'eph_pobreza_(03|09)_(\d{2})',u).group(2)),int(re.search(r'eph_pobreza_(03|09)_(\d{2})',u).group(1))),reverse=True)[:2]
    out=[];failures=[]
    for u in urls:
        try:
            m,y=map(int,re.search(r'eph_pobreza_(03|09)_(\d{2})',u).groups()); year=2000+y-(m==3);s=2 if m==3 else 1;t=pdf(u)
            if not re.search(('primer' if s==1 else 'segundo')+r'\s+semestre\s+de\s+'+str(year),norm(t[:12000])):raise ValueError('Período no coincide')
            out+=eph_items(poverty_parse(t),POV,f'{year}-S{s}','Pobreza',u)
        except Exception as e:failures.append(str(e))
    if not out:raise ValueError('; '.join(failures))
    return out,failures
def load_csv(resource,package):
    failures=[]
    for endpoint in ('https://datos.gob.ar/api/3/action/','https://www.datos.gob.ar/api/3/action/'):
        try:
            j=json.loads(get(endpoint+'resource_show?'+urlencode({'id':resource}),2_000_000)); r=j['result'];return r['url'],get(r['url']).decode('utf-8-sig')
        except Exception as e: failures.append(str(e))
        try:
            j=json.loads(get(endpoint+'package_show?'+urlencode({'id':package}),5_000_000)); rr=[r for r in j['result']['resources'] if r.get('id')==resource or r.get('identifier')==resource]
            if len(rr)!=1:raise ValueError('Recurso no identificado de forma unívoca')
            u=rr[0]['url'];return u,get(u).decode('utf-8-sig')
        except Exception as e:failures.append(str(e))
    raise ValueError('; '.join(failures)[-500:])
def crime_parse(text,url):
    reader=csv.DictReader(io.StringIO(text)); required={'anio','provincia_nombre','codigo_delito_snic_id','codigo_delito_snic_nombre','cantidad_hechos'}
    if not required.issubset(reader.fieldnames or []):raise ValueError('Columnas SNIC no reconocidas')
    items=[]
    for r in reader:
        if norm(r['provincia_nombre']).strip()!='chaco':continue
        y=r['anio'][:4];code=r['codigo_delito_snic_id'];name=r['codigo_delito_snic_nombre'];v=r['cantidad_hechos'].strip()
        if not re.fullmatch(r'\d{4}',y) or not re.fullmatch(r'\d+',code) or not name or not re.fullmatch(r'\d+',v):continue
        if int(y)<2016:continue
        items.append(dict(id=f'snic-chaco-{code}-{y}',series_id=f'snic-chaco-{code}',title='Hechos registrados: '+name,topic='Seguridad',territory='Chaco',level='provincia',value=int(v),unit='hechos',period=y,source='Ministerio de Seguridad · SNIC',url=url,universe='Hechos registrados por el SNIC en Chaco',notes='Registros administrativos, no todos los delitos ocurridos ni percepción ciudadana. Categorías no necesariamente sumables.'))
    if not items or len({i['id'] for i in items})!=len(items):raise ValueError('SNIC sin filas únicas de Chaco')
    return items
def crime():
    u,t=load_csv('seguridad_2.2','seguridad-snic---provincial-estadisticas-criminales-republica-argentina-por-provincias');return crime_parse(t,u),[]
def series_parse(payload, sid, title, topic, territory, level, unit, universe, source, url, frequency):
    data=payload.get('data')
    if not isinstance(data,list) or not data:raise ValueError('Serie sin datos')
    items=[]
    for r in data:
        if not isinstance(r,list) or len(r)!=2:raise ValueError('Estructura de serie no reconocida')
        date,value=r
        if value is None:continue
        if not isinstance(date,str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}',date) or type(value) not in (int,float) or not math.isfinite(value) or value<0:raise ValueError('Observación inválida')
        dt.date.fromisoformat(date)
        period=date[:7] if frequency=='month' else date[:4]
        if unit.startswith('por 1.000') and value>1000:raise ValueError('Tasa fuera de rango')
        items.append(dict(id=sid+'-'+period,series_id=sid,title=title,topic=topic,territory=territory,level=level,value=value,unit=unit,period=period,source=source,url=url,universe=universe,notes='Serie oficial publicada; el último período disponible puede ser histórico. No se imputan valores faltantes.'))
    if not items or len({x['id'] for x in items})!=len(items):raise ValueError('Serie vacía o períodos repetidos')
    return items

def series(sid,**kwargs):
    u='https://apis.datos.gob.ar/series/api/series/?'+urlencode({'ids':sid,'limit':1000,'format':'json'})
    return series_parse(json.loads(get(u,5_000_000)),sid,**kwargs),[]

def ipc():
    return series('464.1_IPC_CHACO_NG_0_0_22_93',title='Índice de precios al consumidor (nivel general)',topic='Economía',territory='Gran Resistencia',level='aglomerado',unit='índice (sept. 2010=100)',universe='Canasta del IPC local',source='Estadística provincial · Datos Argentina',url='https://datos.gob.ar/dataset/sspm-indice-precios-al-consumidor-gran-resistencia-chaco/archivo/sspm_464.1',frequency='month')

def mortality():
    return series('tmi_22',title='Tasa de mortalidad infantil',topic='Salud',territory='Chaco',level='provincia',unit='por 1.000 nacidos vivos',universe='Nacidos vivos según jurisdicción de residencia de la madre',source='Ministerio de Salud · DEIS',url='https://datos.gob.ar/dataset/salud-tasa-mortalidad-infantil/archivo/salud_c1253897-d507-41f7-a3e1-6ed756e7243b',frequency='year')

def save(name,obj):
    p=ROOT/(name+'.json');tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8');tmp.replace(p)
def main():
    data=json.loads((ROOT/'indicators.json').read_text());old={x['id']:x for x in data['items']};logs=[]
    from concurrent.futures import ThreadPoolExecutor
    sources=[('INDEC EPH · empleo',labor),('INDEC EPH · pobreza',poverty),('SNIC · seguridad',crime),('IPC · Gran Resistencia',ipc),('DEIS · mortalidad infantil',mortality)]
    def run(pair):
        name,fn=pair
        try:
            items,warnings=fn();return name,items,warnings,None
        except Exception as e:return name,[],[],str(e)[:1000]
    with ThreadPoolExecutor(max_workers=3) as pool:
        for name,items,warnings,error in pool.map(run,sources):
            if error:logs.append(dict(source=name,status='error',error=error,added=0,updated=0));continue
            added=updated=0
            for x in items:
                if not math.isfinite(x['value']):raise ValueError('Valor no finito')
                if x['id'] not in old:added+=1
                elif x['value']!=old[x['id']]['value']:updated+=1
                old[x['id']]=x
            logs.append(dict(source=name,status='partial' if warnings else 'ok',added=added,updated=updated,warnings=warnings,observations=len(items),latest_period=max(x['period'] for x in items)))
    save('indicators',dict(schema_version=1,tool='SIO',items=list(old.values())))
    checked=dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds');success=sum(x['status']!='error' for x in logs)
    save('status',dict(schema_version=1,checked_at=checked,sources=logs,summary=f'{success}/{len(logs)} recolectores con datos; {len(old)} observaciones en catálogo.',count=len(old),health='error' if not success else 'partial' if any(x['status']!='ok' for x in logs) else 'ok'))
    print(json.dumps(logs,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
