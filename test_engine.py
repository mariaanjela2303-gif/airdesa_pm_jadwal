import csv
import copy
import unittest
from pathlib import Path
from engine import schedule, pert, validate

class EngineTests(unittest.TestCase):
    def setUp(self):
        with (Path(__file__).parent/'data/aktivitas.csv').open(encoding='utf-8-sig') as f:
            self.rows = list(csv.DictReader(f))

    def test_baseline(self):
        s = schedule(self.rows)
        self.assertEqual(s['duration'], 29)
        self.assertEqual(s['paths'], [list('BDHKNO')])
        self.assertEqual(next(r['slack'] for r in s['table'] if r['id']=='I'), 10)

    def test_pert(self):
        p = pert(self.rows, 32)
        self.assertAlmostEqual(p['schedule']['duration'], 91/3)
        self.assertAlmostEqual(p['path_stats'][0]['varians'], 17/9)
        self.assertAlmostEqual(p['path_stats'][0]['probabilitas'], .8873735468196735)

    def test_scenarios(self):
        # S1/S2: waktu mulai dimundurkan (durasi tetap); S3: durasi aktivitas kritis dipercepat
        for i, key, value, expected in [('I','tunda',3,29),('H','tunda',2,31),('H','durasi_cpm',3,27)]:
            rows = copy.deepcopy(self.rows)
            next(r for r in rows if r['id']==i)[key] = value
            self.assertEqual(schedule(rows)['duration'], expected)

    def test_tunda_dalam_slack_menggeser_penerus_tanpa_menunda_proyek(self):
        rows = copy.deepcopy(self.rows)
        next(r for r in rows if r['id']=='I')['tunda'] = 3
        s = schedule(rows); t = {r['id']: r for r in s['table']}
        self.assertEqual((t['I']['ES'], t['M']['ES']), (10, 14))  # I mulai 7+3, penerus M ikut bergeser
        self.assertEqual(s['duration'], 29)

    def test_tunda_melebihi_slack_menunda_proyek(self):
        rows = copy.deepcopy(self.rows)
        next(r for r in rows if r['id']=='I')['tunda'] = 12
        self.assertEqual(schedule(rows)['duration'], 31)

    def test_multiple_starts_ends_and_paths(self):
        rows = [dict(id=i,nama=i,predecessor='',durasi_cpm=2,a=2,m=2,b=2) for i in 'AB']
        s = schedule(rows)
        self.assertEqual(s['paths'], [['A'],['B']])
        self.assertEqual(len(pert(rows, 2)['path_stats']), 2)

    def test_backward_short_terminal(self):
        rows = [dict(id=i,nama=i,predecessor='',durasi_cpm=d,a=d,m=d,b=d) for i,d in [('A',2),('B',5)]]
        self.assertEqual(schedule(rows)['table'][0]['slack'], 3)

    def test_invalid(self):
        cases = []
        for key,value in [('durasi_cpm',-1),('a',99),('m',float('nan')),('b',float('inf')),('predecessor','ZZ'),('predecessor','A'),('id','')]:
            rows = copy.deepcopy(self.rows);rows[0][key]=value;cases.append(rows)
        rows = copy.deepcopy(self.rows);rows[0]['predecessor']='O';cases.append(rows)
        rows = copy.deepcopy(self.rows);rows[1]['id']='A';cases.append(rows)
        cases.append([])
        for rows in cases:
            with self.subTest(rows=rows):
                with self.assertRaises(ValueError): validate(rows)

    def test_zero_variance(self):
        rows = [dict(id='A',nama='A',predecessor='',durasi_cpm=2,a=2,m=2,b=2)]
        self.assertEqual(pert(rows,2)['path_stats'][0]['probabilitas'],1)
        self.assertEqual(pert(rows,1)['path_stats'][0]['probabilitas'],0)

    def test_order_independent(self):
        self.assertEqual(schedule(list(reversed(self.rows)))['duration'],29)

    def test_schedule_constraints(self):
        # Uji kendala jadwal untuk CPM (durasi_cpm) dan PERT (waktu harapan TE)
        hasil = {'cpm': schedule(self.rows), 'pert': pert(self.rows, 32)['schedule']}
        for nama, s in hasil.items():
            t = {r['id']: r for r in s['table']}
            for i, r in t.items():
                with self.subTest(metode=nama, aktivitas=i):
                    self.assertGreaterEqual(r['slack'], -1e-8)
                    self.assertAlmostEqual(r['EF'] - r['ES'], r['durasi'])
                    self.assertAlmostEqual(r['LF'] - r['LS'], r['durasi'])
                    for p in s['pred'][i]:
                        self.assertGreaterEqual(r['ES'] + 1e-8, t[p]['EF'])

if __name__ == '__main__':
    unittest.main(verbosity=2)