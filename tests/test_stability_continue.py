"""Continuation keeps historical boundaries, subscription binding and unfinished evidence."""
import json
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from stability import create,continue_window
from stability_stats import connect,run_config


class Continuation(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        p=Path(self.tmp.name)/'test.sqlite';p.touch()
        self.db=connect(p,True)
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(self.db.close)
        self.cfg={'subscription':'ADSL','source':{'kind':'installed-profile','uid':'test','name':'ADSL'},
                  'experiment_id':'original','formal_hours':48,'chatgpt_enabled':False,'guest_enabled':False}
        with patch('time.time',return_value=10):
            pressure=create(self.db,'pressure',b'same-salt',self.cfg)
        self.db.execute("update st_run set state='passed' where id=?",(pressure['id'],))
        with patch('time.time',return_value=2000):self.old=create(self.db,'formal',b'same-salt',self.cfg)
        self.proof={'ok':True,'nodes':22}

    def test_new_segment_preserves_end_identity_and_disabled_tests(self):
        with patch('time.time',return_value=200000):new=continue_window(self.db,48,self.proof)
        old=self.db.execute('select * from st_run where id=?',(self.old['id'],)).fetchone()
        self.assertEqual((old['end'],old['state']),(self.old['end'],'interrupted'))
        self.assertEqual((new['start'],new['end']),(200000,200000+48*3600))
        self.assertEqual(new['salt'],old['salt'])
        cfg=run_config(self.db,new['id'])
        self.assertEqual(cfg['source'],self.cfg['source'])
        self.assertEqual(cfg['experiment_id'],'original')
        self.assertFalse(cfg['chatgpt_enabled']);self.assertFalse(cfg['guest_enabled'])

    def test_unfinished_response_keeps_known_raw_and_no_fake_end(self):
        rid=self.old['id']
        self.db.execute("insert into st_sample(run,node,slot,start,target,status,raw,interval) values(?,1,2010,2010,0,'PENDING',NULL,5)",(rid,))
        self.db.execute("insert into st_sample(run,node,slot,start,end,elapsed,target,status,raw,interval) values(?,2,2020,2020,2023,3000,1,'ADJUDICATE','NODE_TIMEOUT/504',5)",(rid,))
        with patch('time.time',return_value=200000):continue_window(self.db,48,self.proof)
        rows=list(self.db.execute('select status,raw,end from st_sample where run=? order by node',(rid,)))
        self.assertEqual(tuple(rows[0]),('UNKNOWN_ERROR','crash-after-admission',None))
        self.assertEqual(tuple(rows[1]),('UNKNOWN_ERROR','NODE_TIMEOUT/504',2023))
        self.assertEqual(self.db.execute('select sum(planned) from st_min where run=?',(rid,)).fetchone()[0],2)

    def test_unexpired_or_failed_preflight_makes_no_new_window(self):
        for now,proof in [(3000,self.proof),(200000,{'ok':False,'nodes':22})]:
            with patch('time.time',return_value=now),self.assertRaises((ValueError,RuntimeError)):
                continue_window(self.db,48,proof)
        self.assertEqual(self.db.execute('select count(*) from st_run').fetchone()[0],2)
        self.assertEqual(self.db.execute('select state from st_run where id=?',(self.old['id'],)).fetchone()[0],'running')
