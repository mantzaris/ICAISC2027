import unittest
from gprme.process_check import check_contexts


class ProcessCheckTests(unittest.TestCase):
    def test_spawned_private_histories_and_exact_local_decisions(self):
        def context(aid):
            return {'time':0,'agent':{'id':aid},'host':{'id':'h0','position':[0,0]},
                    'observations':[],'tasks':[],'map':{'gateways':{}},'neighbors':[], 'sent':[]}
        results=check_contexts([context('a0'),context('a1'),context('a0')])
        self.assertTrue(all(r['plan_equal'] and r['context_equal'] for r in results))
        self.assertNotEqual(results[0]['pid'],results[1]['pid'])
        self.assertEqual([r['private_history_count'] for r in results],[1,1,2])


if __name__=='__main__': unittest.main()
