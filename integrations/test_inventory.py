import unittest, tempfile, pathlib, json
from inventory import zotero_pages, drive, save
class Tests(unittest.TestCase):
    def test_zotero_pages(self):
        batches=iter([([{'key':'a'}],{'Total-Results':'2','Last-Modified-Version':'1'}),([{'key':'b'}],{'Total-Results':'2','Last-Modified-Version':'1'})]); self.assertEqual(len(zotero_pages('x','/items',{},lambda *a:next(batches))[0]),2)
    def test_changed(self):
        batches=iter([([{'key':'a'}],{'Total-Results':'2','Last-Modified-Version':'1'}),([{'key':'b'}],{'Total-Results':'2','Last-Modified-Version':'2'})]); self.assertRaises(RuntimeError,zotero_pages,'x','/items',{},lambda *a:next(batches))
    def test_empty(self):
        self.assertRaises(RuntimeError,zotero_pages,'x','/items',{},lambda *a:([],{'Total-Results':'2','Last-Modified-Version':'1'}))
    def test_drive(self):
        class Service:
            def files(self): return self
            def list(self,**kw): self.kw=kw; return self
            def execute(self,**kw):
                if "'root'" in self.kw['q']:
                    if not self.kw['pageToken']: return {'files':[{'id':'folder','name':'F','mimeType':'application/vnd.google-apps.folder'}],'nextPageToken':'next'}
                    return {'files':[{'id':'a','name':'a.pdf','mimeType':'application/pdf'}]}
                return {'files':[{'id':'b','name':'b.pdf','mimeType':'application/pdf'}]}
        result=drive('root',Service()); self.assertEqual(result['counts'],{'folders':1,'files':2}); self.assertEqual(result['entries'][-1]['relative_path'],'/F/b.pdf')
    def test_save(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/'a.json'; save({'x':1},p); self.assertEqual(json.loads(p.read_text())['x'],1); self.assertEqual(p.stat().st_mode & 0o777,0o600)
