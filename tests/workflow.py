"""All inputs are synthetic. No CLI, accounts, network or existing disks."""
import unittest,sys,threading,io,json,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'system'))
import auth,revisions as r
from disk import Disk
class Updates(unittest.TestCase):
    def setUp(self):
        self.base=dict.fromkeys(r.REQUIRED,'start\nmiddle\nend\n')
        self.v=r.version(self.base,dict(self.base,init='personal\nmiddle\nend\n'),1)
    def patch(self,content):
        return dict(abi=2,sequence=2,tree=dict(self.base,init=content))
    def test_separate(self):
        release=self.patch('start\nmiddle\nfix\n')
        updated=r.integrate(self.v,release)
        self.assertEqual(updated['local']['init'],'personal\nmiddle\nfix\n')
        self.assertEqual(updated['base'],release['tree'])
        with self.assertRaises(ValueError):r.integrate(updated,release)
    def test_overlap(self):
        with self.assertRaises(ValueError):r.integrate(self.v,self.patch('new\nmiddle\nend\n'))
    def test_bad_path(self):
        with self.assertRaises(ValueError):r.apply(self.base,[dict(path='../login.py',before='',after='oops')])
    def test_bad_abi(self):
        with self.assertRaises(ValueError):r.integrate(self.v,dict(self.patch('other'),abi=9))
    def test_delete(self):
        with self.assertRaises(ValueError):r.merge_file('initial','mine',None)
    def test_bad_token(self):
        with tempfile.TemporaryDirectory() as d:
            disk=Disk(d);disk.create(b'seed-guest-2',b'',self.v)
            store=r.Store(disk,d)
            z=r.integrate(self.v,self.patch('start\nmiddle\nfix\n'))
            token=store.stage(self.v,z,'update')
            with self.assertRaises(ValueError):store.commit('bad')
            self.assertEqual(store.read(),self.v)
            store=r.Store(disk,d);store.commit(token)
            self.assertEqual(store.read(),z)
            self.assertEqual(store.read('BACKUP'),self.v)

class Login(unittest.TestCase):
    def fake(self,url):
        class Process:
            stdin=io.BytesIO()
            stdout=io.BytesIO(b''.join((json.dumps(x)+'\n').encode() for x in [
               dict(id=1,result={}),dict(id=2,result=dict(verificationUrl=url,userCode='SAMPLE',loginId='fake')),
               dict(method='account/login/completed',params=dict(loginId='other',success=False)),
               dict(method='account/login/completed',params=dict(loginId='fake',success=True))]))
            def wait(self,timeout):return 0
        seen=[]
        ok=auth.device(seen.append,threading.Event(),popen=lambda *a,**k:Process())
        self.assertTrue(ok);self.assertEqual(seen,['SAMPLE',''])
    def test_protocol(self):self.fake(auth.URL)
    def test_wrong_origin(self):
        with self.assertRaises(ValueError):self.fake('https://example.org')
if __name__=='__main__':unittest.main()
