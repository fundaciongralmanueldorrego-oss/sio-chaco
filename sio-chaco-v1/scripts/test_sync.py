import json,unittest
from pathlib import Path
import sync
class Test(unittest.TestCase):
    def test_labor(self):
        t='Cuadro 3.2 Actividad Empleo Desocupación Subocupación\n Gran Resistencia    44,7   41,3  7,5  6,1  2,2  1,9  0,3\n'
        self.assertEqual(sync.labor_parse(t),[44.7,41.3,7.5,2.2])
        with self.assertRaises(ValueError):sync.labor_parse(t.replace('41,3','4,3'))
    def test_poverty(self):
        t='Cuadro 4.1 Pobreza Indigencia Hogares Personas\n Gran Resistencia 34,0 42,2 (1) 10,6 (1) 13,2 (1)\n'
        self.assertEqual(sync.poverty_parse(t),[34,42.2,10.6,13.2])
    def test_crime(self):
        t='anio,provincia_nombre,codigo_delito_snic_id,codigo_delito_snic_nombre,cantidad_hechos\n2024,Chaco,1,Ejemplo,12\n2024,Corrientes,1,Ejemplo,13\n'
        d=sync.crime_parse(t,'https://example.com');self.assertEqual(len(d),1);self.assertEqual(d[0]['value'],12)
        with self.assertRaises(ValueError):sync.crime_parse('a,b\n1,2','https://example.com')
    def test_seed(self):
        d=json.loads((sync.ROOT/'indicators.json').read_text())['items'];self.assertEqual(len(d),len({x['id'] for x in d}));self.assertEqual(len({x['territory'] for x in d if x['level']=='departamento'}),25)
        for id,total in [('pop',1124603),('roof',718023),('floor',753234),('pipe',860993),('water',859682),('sewer',335634)]:
            rows=[x for x in d if x['level']=='departamento' and x['id'].endswith('-'+id+'-2022')]
            self.assertEqual(sum(x.get('numerator',x['value']) for x in rows),total)
if __name__=='__main__':unittest.main()
