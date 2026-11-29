import json
from pathlib import Path
p=Path(__file__).resolve().parents[1]/'public/data'
H='https://www.indec.gob.ar/ftp/cuadros/poblacion/censo2022_condiciones_habitacionales.pdf'
S='https://www.indec.gob.ar/ftp/cuadros/poblacion/sintesis_resultados_censo2022.pdf'
E='https://biblioteca.indec.gob.ar/bases/minde/mercado_trabajo_eph_2trim26.pdf'
P='https://www.indec.gob.ar/uploads/informesdeprensa/eph_pobreza_03_269225CA3217.pdf'
# Cuadro 1.4: población, techo, piso, cañería, red, cloaca; continuación gas red, garrafa, propia, alquiler, celular internet.
raw='''Almirante Brown|37794|23166|20405|20497|15396|638
Bermejo|28060|19263|15654|23155|24228|4555
Chacabuco|34493|26093|26536|23403|7547|2744
Comandante Fernández|101086|57894|71787|76834|80661|29617
12 de Octubre|23179|17937|17158|15231|6270|334
2 de Abril|8310|6411|5997|4961|137|121
Fray Justo Santa María de Oro|10643|7900|8156|6466|3654|304
General Belgrano|12807|8216|7632|6319|1973|366
General Donovan|15061|11000|9350|13128|13373|1294
General Güemes|68429|36816|35241|39554|47367|4458
Independencia|21948|13161|12927|10466|5889|857
Libertad|13775|9715|9197|11708|11958|7594
Libertador General San Martín|65304|39203|35145|48051|57700|14260
Maipú|26354|13523|13196|14767|10396|3870
Mayor Luis J. Fontana|59798|40421|43933|43645|45544|15788
9 de Julio|30223|21105|20191|17030|1873|726
O'Higgins|21544|13979|14566|14039|17138|879
Presidencia de la Plaza|13938|7965|7370|11290|12722|5469
1° de Mayo|14265|10173|9189|12266|12220|714
Quitilipi|32430|15428|18136|20978|25396|9740
San Fernando|413764|281324|314700|378506|402887|218439
San Lorenzo|16045|8966|9420|9769|11260|602
Sargento Cabral|18696|12027|10020|13848|15096|1929
Tapenagá|4051|2590|2224|2954|2660|1191
25 de Mayo|32606|13747|15104|22128|26337|9145'''
# Use only columns verified in the first table for departments; provincial connectivity below is directly reported.
items=[]
def add(id,title,topic,territory,level,value,unit,period,source,url,universe,notes='',**extra):
    items.append(dict(id=id,title=title,topic=topic,territory=territory,level=level,value=value,unit=unit,period=period,source=source,url=url,universe=universe,notes=notes,**extra))
metrics=[('roof','Techo con revestimiento interior o cielorraso','Vivienda'),('floor','Pisos con revestimiento','Vivienda'),('pipe','Agua por cañería dentro de la vivienda','Agua y saneamiento'),('water','Agua de red pública','Agua y saneamiento'),('sewer','Desagüe a cloaca','Agua y saneamiento')]
import re,unicodedata
slug=lambda s:re.sub('[^a-z0-9]+','-', ''.join(c for c in unicodedata.normalize('NFD',s.lower()) if not unicodedata.combining(c))).strip('-')
for line in ['Chaco|1124603|718023|753234|860993|859682|335634']+raw.splitlines():
    name,*v=line.split('|'); n,*counts=map(int,v[:6]);level='provincia' if name=='Chaco' else 'departamento';prefix=slug(name)
    add(prefix+'-pop-2022','Población en viviendas particulares','Población',name,level,n,'personas','2022','INDEC · Censo 2022',H+'#page=24','Población en viviendas particulares','No equivale a población total.')
    for (mid,title,topic),count in zip(metrics,counts):
        add(prefix+'-'+mid+'-2022',title,topic,name,level,round(count/n*100,2),'%','2022','INDEC · Censo 2022',H+'#page=24','Personas en viviendas particulares','Porcentaje calculado a partir de los recuentos oficiales del cuadro 1.4. No es porcentaje de hogares ni medición actual.',numerator=count,denominator=n,calculated=True)
add('chaco-total-2022','Población total','Población','Chaco','provincia',1129606,'personas','2022','INDEC · Censo 2022',S+'#page=113','Total de personas censadas')
for mid,title,topic,val,uni in [('publichealth','Cobertura exclusiva del sistema público de salud','Salud',52.2,'Personas en viviendas particulares'),('insurance','Obra social o prepaga (incluye PAMI)','Salud',43.3,'Personas en viviendas particulares'),('healthplans','Programas o planes estatales de salud','Salud',4.5,'Personas en viviendas particulares'),('school','Asiste o asistió a establecimientos educativos','Educación',92,'Personas en viviendas particulares'),('activity-census','Población económicamente activa de 14 años y más','Empleo',59.6,'Personas de 14 años y más en viviendas particulares'),('internet','Hogares con internet en la vivienda','Conectividad',62,'Hogares en viviendas particulares'),('computer','Hogares con computadora o tablet','Conectividad',44.4,'Hogares en viviendas particulares'),('gas','Hogares que cocinan principalmente con gas de red','Energía',1.5,'Hogares en viviendas particulares'),('bottle','Hogares que cocinan principalmente con gas de garrafa','Energía',84.8,'Hogares en viviendas particulares'),('rent','Hogares en vivienda alquilada','Vivienda',11.2,'Hogares en viviendas particulares'),('water-hh','Hogares con agua de red pública','Agua y saneamiento',76.6,'Hogares en viviendas particulares'),('sewer-hh','Hogares con desagüe a cloaca','Agua y saneamiento',32.4,'Hogares en viviendas particulares')]:
    add('chaco-'+mid+'-2022',title,topic,'Chaco','provincia',val,'%','2022','INDEC · Censo 2022',S,uni,'Dato censal histórico; no extrapolar a otro período.')
for mid,title,val,uni in [('activity','Tasa de actividad',44.7,'Población total del aglomerado'),('employment','Tasa de empleo',41.3,'Población total del aglomerado'),('unemployment','Tasa de desocupación',7.5,'Población económicamente activa'),('underemployment','Tasa de subocupación',2.2,'Población económicamente activa')]:
    add('gr-'+mid+'-2026-Q2',title,'Empleo','Gran Resistencia','aglomerado',val,'%','2026-Q2','INDEC · EPH',E+'#page=18',uni,'EPH; no representa a toda la provincia. Consultar coeficientes de variación del informe.',series_id='gr-'+mid)
for per,vals in [('2024-S2',[50.3,60.8,18.4,22.4]),('2025-S1',[39.1,48.1,12.6,15.5]),('2025-S2',[34,42.2,10.6,13.2])]:
    for (mid,title,uni),v in zip([('poverty-hh','Hogares bajo la línea de pobreza','Hogares'),('poverty','Personas bajo la línea de pobreza','Personas'),('indigence-hh','Hogares bajo la línea de indigencia','Hogares'),('indigence','Personas bajo la línea de indigencia','Personas')],vals):
        add('gr-'+mid+'-'+per,title,'Pobreza','Gran Resistencia','aglomerado',v,'% ',per,'INDEC · EPH',P,uni+' del aglomerado','Estimación muestral. Revisar advertencias de precisión del cuadro; no extrapolar a toda la provincia.',series_id='gr-'+mid)
# Serie administrativa de población penitenciaria: no equivale a hechos delictivos.
for year,val in [(2020,1178),(2021,1191),(2022,1244),(2023,1219),(2024,1263)]:
    add('sneep-chaco-'+str(year),'Población penitenciaria provincial','Seguridad','Chaco','provincia',val,'personas',str(year),'Ministerio de Justicia · SNEEP','https://www.argentina.gob.ar/sites/default/files/2025/09/informe_sneep_argentina_2024_2.pdf','Personas alojadas en establecimientos penitenciarios provinciales','No es una medida de incidencia delictiva ni de percepción de inseguridad.',series_id='sneep-chaco')
# La última publicación de pobreza disponible aquí en fuente primaria es la de 2025-S2.
# Only second semester 2025 in the seed: the newer release is discovered by the scheduled connector.
for x in items: x['unit']=x['unit'].strip()
assert len({x['id'] for x in items})==len(items)
(p/'indicators.json').write_text(json.dumps({'schema_version':1,'tool':'SIO','items':items},ensure_ascii=False,indent=2)+'\n')
(p/'status.json').write_text(json.dumps({'schema_version':1,'checked_at':None,'sources':[],'summary':'Catálogo inicial documentado. Sin sincronización remota todavía.'},ensure_ascii=False,indent=2))
print(len(items),len(set(x['territory'] for x in items)))
