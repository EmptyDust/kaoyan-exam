"""Private exam PDFs are served only to loopback clients with exact filenames."""
import importlib.util,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
spec=importlib.util.spec_from_file_location('paper_server',Path(__file__).parents[1]/'server.py')
server=importlib.util.module_from_spec(spec);spec.loader.exec_module(server)
class LocalPaperTests(unittest.TestCase):
 def request(self,path,client='127.0.0.1'):
  h=object.__new__(server.Handler);h.path=path;h.client_address=(client,123)
  h._send=lambda status,body,kind=None:(status,body,kind)
  return h.do_GET()
 def test_loopback_pdf_and_restricted_paths(self):
  with tempfile.TemporaryDirectory() as temp,patch.object(server,'ROOT',Path(temp)):
   folder=Path(temp)/'resources/past-papers/math-english-2010-2026/files';folder.mkdir(parents=True)
   (folder/'english1-2010.pdf').write_bytes(b'%PDF-test')
   self.assertEqual(self.request('/local-papers/english1-2010.pdf'),(200,b'%PDF-test','application/pdf'))
   self.assertEqual(self.request('/local-papers/english1-2010.pdf','192.0.2.1')[0],403)
   for path in ['/local-papers/../server.py','/local-papers/%2e%2e%2fserver.py','/local-papers/english1-2011.pdf']:
    self.assertEqual(self.request(path)[0],404)
 def test_loopback_408_papers_and_restricted_years(self):
  with tempfile.TemporaryDirectory() as temp,patch.object(server,'ROOT',Path(temp)):
   rebuilt=Path(temp)/'resources/past-papers/408-Foeny1017/papers-rebuild';rebuilt.mkdir(parents=True)
   current=Path(temp)/'resources/past-papers/408-2026-public';current.mkdir(parents=True)
   (rebuilt/'2009.pdf').write_bytes(b'%PDF-2009')
   (current/'upstream-2026.pdf').write_bytes(b'%PDF-2026')
   self.assertEqual(self.request('/local-papers/408-2009.pdf'),(200,b'%PDF-2009','application/pdf'))
   self.assertEqual(self.request('/local-papers/408-2026.pdf'),(200,b'%PDF-2026','application/pdf'))
   self.assertEqual(self.request('/local-papers/408-2026.pdf','192.0.2.1')[0],403)
   for path in ['/local-papers/408-2008.pdf','/local-papers/408-2027.pdf','/local-papers/408-2010-answer.pdf']:
    self.assertEqual(self.request(path)[0],404)
 def test_library_api_hides_missing_local_pdfs_and_is_loopback_only(self):
  with tempfile.TemporaryDirectory() as temp,patch.object(server,'ROOT',Path(temp)):
   catalog=Path(temp)/'public/assets/paper-library/catalog.json';catalog.parent.mkdir(parents=True)
   catalog.write_text('{"papers":[{"subject":"408","year":2026,"url":"https://example.org/408.pdf","file":"/local-papers/408-2026.pdf"},{"subject":"408","year":2025,"url":"https://example.org/408-2025.pdf","file":"/local-papers/408-2025.pdf"}]}')
   papers=Path(temp)/'resources/past-papers/408-2026-public';papers.mkdir(parents=True)
   (papers/'upstream-2026.pdf').write_bytes(b'%PDF-2026')
   self.assertEqual(self.request('/api/paper-library','192.0.2.1')[0],403)
   status,body,_=self.request('/api/paper-library')
   self.assertEqual(status,200)
   self.assertEqual(["file" in paper for paper in body["papers"]],[True,False])
 def test_loopback_images_and_restricted_paths(self):
  with tempfile.TemporaryDirectory() as temp,patch.object(server,'ROOT',Path(temp)):
   folder=Path(temp)/'resources/past-papers/math-english-2010-2026/question-images/english1/2026';folder.mkdir(parents=True)
   (folder/'reading1-3.png').write_bytes(b'PNG-test')
   path='/local-paper-images/english1/2026/reading1-3.png'
   self.assertEqual(self.request(path),(200,b'PNG-test','image/png'))
   self.assertEqual(self.request(path,'192.0.2.1')[0],403)
   for path in ['/local-paper-images/../server.py','/local-paper-images/english1/2026/%2e%2e/server.py','/local-paper-images/english1/2026/missing.png']:
    self.assertEqual(self.request(path)[0],404)
if __name__=='__main__':unittest.main()
