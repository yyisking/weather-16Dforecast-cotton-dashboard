"""Season boundaries and independent daily public payload checks."""
import csv, json, unittest
from datetime import date
from decimal import Decimal
from pathlib import Path
import build_active_dashboard as b
P=Path(__file__).resolve().parent
DAY=date(2026,12,25)
def row(key,score,weight=1,state='active',at=DAY,**kw):
    return dict(id=key,score=score,production=weight,status=state,date=str(at),**kw)

class EdgeCases(unittest.TestCase):
    def test_no_active(self):
        for entries in ([],[row('a',90,state='ended'),row('b',0,state='before')]):
            result=b.combine(entries,DAY)
            for k in ['score','partial_reference','denominator','coverage']:self.assertIsNone(result[k])

    def test_true_zero_and_offseason(self):
        x=b.combine([row('a',0,3),row('b',80),row('c',98,30,'ended')],DAY)
        self.assertEqual(x['valid'],['a','b'])
        self.assertEqual(x['score'],20)
        self.assertEqual(x['denominator'],4)
        self.assertEqual(x['weights'],{'a':.75,'b':.25})

    def test_missing_and_stale_never_imputed(self):
        for other in (row('b',None,3),row('b',100,3,at=date(2026,11,30)),row('b',float('nan'),3)):
            x=b.combine([row('a',16),other],DAY)
            self.assertIsNone(x['score'])
            self.assertEqual(x['partial_reference'],16)
            self.assertEqual(x['missing'],['b'])
            self.assertEqual(x['coverage'],.25)
            self.assertEqual(x['weights']['b'],.75)
            self.assertIsNone(b.combine([other],DAY)['partial_reference'])

    def test_unknown_calendar_and_incomplete_children(self):
        x=b.combine([row('a',0),row('b',72,state='unknown')],DAY)
        self.assertEqual(x['unknown'],['b'])
        self.assertEqual(x['partial_reference'],0)
        self.assertIsNone(x['score'])
        for cal in [{},{1:'a',5:'b'}]:
            self.assertEqual(b.season(DAY,cal,'group')['status'],'unknown')
        self.assertIsNone(b.combine([row('r',65,complete=False)],DAY)['score'])

    def test_bad_production_and_duplicate(self):
        for weight in (None,0,-1,float('inf')):
            s=b.combine([row('a',40),row('b',12,weight)],DAY)
            self.assertIsNone(s['score'])
            self.assertIsNone(s['partial_reference'])
            self.assertFalse(s['weights'])
        with self.assertRaises(ValueError):b.combine([row('same',1)]*2,DAY)

    def test_cross_year_and_season_switch(self):
        c=b.calendars()
        for cal in [c['india']['TG'],c['australia']['Namoi Valley (NSW)'],c['brazil']['BA']]:
            name,=cal
            for at in [date(2026,12,31),date(2027,1,1)]:
                x=b.season(at,cal[name],name)
                self.assertEqual((x['season'],x['status']),('2026/27','active'))
        mt=c['brazil']['MT']
        name,=mt
        dec=b.season(DAY,mt[name],name)
        jan=b.season(date(2027,1,1),mt[name],name)
        self.assertEqual((dec['status'],jan['status']),('before','active'))
        self.assertEqual(dec['start'],jan['start'])
        self.assertEqual(jan['season'],'2026/27')
        self.assertEqual(b.season(date(2027,1,1),c['india']['GJ']['central_rainfed_mixed'],'central_rainfed_mixed')['status'],'before')
        au=next(iter(c['australia'].values()))['australian']
        self.assertEqual(b.season(date(2027,5,1),au,'australian')['status']!='active',True)

    def test_composition_change_suppresses_delta(self):
        x=b.combine([row('a',70,signature='group1')],DAY)
        for rows in ([row('a',10,signature='group2')],[row('a',70),row('b',2)],[row('a',10,state='ended')]):
            self.assertIsNone(b.delta(x,b.combine(rows,DAY)))
            self.assertIsNone(b.delta(b.combine(rows,DAY),x))
        self.assertEqual(b.delta(x,b.combine([row('a',60,signature='group1')],DAY)),10)


class DailyRelease(unittest.TestCase):
    def test_all_calendars_and_every_month(self):
        calendars=b.calendars()
        self.assertEqual(sum(map(len,calendars.values())),52)
        for country in calendars.values():
            for systems in country.values():
                for name,months in systems.items():
                    self.assertFalse(set(months.values())-set(b.WORDS))
                    for m in range(1,13):
                        day=date(2027,m,1)
                        out=b.season(day,months,name)
                        self.assertEqual(out['status']=='active',m in months)
                        self.assertEqual(out['start']<=str(day)<=out['end'],m in months)

    def test_daily_independent_summary(self):
        d=json.loads((P/'data.json').read_text())
        day=date.fromisoformat(d['central_asia_watch']['as_of_weather_date'])
        s=d['active_season']['summary']
        self.assertEqual(d['active_season'],b.evaluate(d,day))
        self.assertEqual(d['active_view'],b.presentation(d['active_season']))
        self.assertEqual(s['date'],str(day))
        self.assertEqual(sum(len(r['children']) for r in d['active_season']['regions']),52)
        with (b.C/'research/derived/usda_fas_cotton_supply_distribution_2025_26_2026_27_v0_2.csv').open() as f:
            prod={x['geography']:int(x['production_1000_480lb_bales']) for x in csv.DictReader(f)
                  if x['marketing_year']=='2026/27' and x['source_table']=='Table 05' and x['report_month']=='September 2026'}
        live={}
        for r in d['regions']:
            k=r['id']
            row=next(x for x in d['active_season']['regions'] if x['id']==k)
            self.assertEqual(row['production'],prod[r['geography']])
            if row['status']=='active':
                live[k]=prod[r['geography']]
            if r['date']!=str(day) or row['status']!='active':
                self.assertFalse(row['included'])
                self.assertIsNone(row['score'])
        self.assertEqual(s['denominator'],sum(live.values()) or None)
        self.assertEqual(s['weights'],{k:w/sum(live.values()) for k,w in live.items()})
        if live:self.assertAlmostEqual(sum(s['weights'].values()),1)
        values={r['id']:Decimal(str(r['score'])) for r in d['regions'] if r['id'] in s['valid']}
        if values:
            result=sum(v*live[k] for k,v in values.items())/sum(live[k] for k in values)
            actual=s['score'] if s['score'] is not None else s['partial_reference']
            self.assertAlmostEqual(float(result),actual,places=10)
        if set(values)!=set(live) or not live:
            self.assertIsNone(s['score'])
        if s['scope']!=d['active_season']['prior']['scope']:
            self.assertIsNone(d['active_season']['change'])

if __name__=='__main__':
    unittest.main()
