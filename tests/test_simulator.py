import unittest
from src.simulator import Config, simulate
from src.workloads import generate

class SimulatorTests(unittest.TestCase):
    def test_hand_trace(self):
        c=Config(pages=2,capacity=1,page_size=100,bandwidth_gbps=10,fixed_ns=0,local_ns=100,remote_ns=300,threshold=1)
        r=simulate([1,1,0],c,'count')
        self.assertEqual((r['local_accesses'],r['remote_accesses'],r['promotions'],r['evictions'],r['traffic_bytes']), (1,2,2,2,400))
        self.assertEqual(r['total_ns'],740)
        self.assertEqual(r['migration_ns'],40)
        self.assertEqual(len(r['final_local_pages']),1)
    def test_static(self):
        r=simulate([0,1,1],Config(pages=2,capacity=1),'static')
        self.assertEqual(r['total_ns'],700); self.assertEqual(r['promotions'],0)
    def test_zero_difference(self):
        c=Config(pages=2,capacity=1,local_ns=100,remote_ns=100)
        self.assertEqual(simulate([1]*100,c,'cost')['promotions'],0)
    def test_reproducible(self):
        a=generate('phase',100,1000,42); b=generate('phase',100,1000,42)
        self.assertEqual(a.tolist(),b.tolist())
        self.assertEqual(simulate(a,Config(pages=100,capacity=10),'cost'),simulate(b,Config(pages=100,capacity=10),'cost'))
    def test_causal(self):
        c=Config(pages=4,capacity=1,threshold=1)
        for p in ('static','count','cost'):
            a=simulate([2]*30,c,p); b=simulate([2]*30+[3]*10,c,p)
            self.assertLessEqual(a['promotions'],b['promotions'])
            self.assertLessEqual(a['total_ns'],b['total_ns'])
    def test_invalid(self):
        for kw in ({'capacity':5000},{'bandwidth_gbps':0},{'remote_ns':10},{'page_size':0}):
            with self.assertRaises(ValueError): Config(**kw)
    def test_invariants(self):
        c=Config(pages=30,capacity=3,threshold=2)
        for p in ('static','count','cost'):
            r=simulate(generate('uniform',30,1000,5),c,p)
            self.assertEqual(r['accesses'],r['local_accesses']+r['remote_accesses'])
            self.assertEqual(len(set(r['final_local_pages'])),c.capacity)
            self.assertEqual(r['traffic_bytes'],(r['promotions']+r['evictions'])*c.page_size)
            self.assertAlmostEqual(r['total_ns'],r['local_accesses']*c.local_ns+r['remote_accesses']*c.remote_ns+r['migration_ns'])
            self.assertGreaterEqual(r['migration_ns'],0)
