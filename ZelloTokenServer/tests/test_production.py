import base64, importlib.util, json, os, pathlib, shutil, subprocess, tempfile, time, unittest, sys, types, asyncio
from unittest.mock import patch, MagicMock
from cryptography.hazmat.primitives.asymmetric import rsa,padding
from cryptography.hazmat.primitives import hashes,serialization
root=pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0,str(root/'ZelloVoice-Linux'))
import token_client as tc
class TestServer(unittest.TestCase):
 def test_server(self):
  with tempfile.TemporaryDirectory() as td:
   d=pathlib.Path(td); priv=d/'private'/'zello-private'; priv.mkdir(parents=True); pub=d/'public_html'; pub.mkdir(); shutil.copy(root/'ZelloTokenServer/token.php',pub/'token.php'); shutil.copy(root/'ZelloTokenServer/manage.py',priv/'manage.py')
   key=rsa.generate_private_key(public_exponent=65537,key_size=2048); (priv/'private.pem').write_bytes(key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption())); (priv/'settings.json').write_text(json.dumps({'issuer':'test-issuer','ttl_seconds':3600}))
   def manage(*args): return subprocess.check_output([sys.executable,str(priv/'manage.py'),*args],text=True).strip()
   def req(auth='',method='POST',https='on',ip='192.0.2.10'):
    env=dict(os.environ,TEST_AUTH=auth,TEST_METHOD=method,TEST_HTTPS=https,TEST_IP=ip,TEST_FILE=str(pub/'token.php'))
    script='$_SERVER["HTTP_AUTHORIZATION"]=getenv("TEST_AUTH"); $_SERVER["REQUEST_METHOD"]=getenv("TEST_METHOD"); $_SERVER["HTTPS"]=getenv("TEST_HTTPS"); $_SERVER["REMOTE_ADDR"]=getenv("TEST_IP"); register_shutdown_function(function(){fwrite(STDERR,"STATUS:".http_response_code());}); require getenv("TEST_FILE");'
    r=subprocess.run(['php','-r',script],env=env,capture_output=True,text=True,check=True); return int(r.stderr.split('STATUS:')[-1]),json.loads(r.stdout)
   token=manage('add','test','--ip','192.0.2.10').split()[-1]; auth='Bearer '+token
   self.assertEqual(req()[0],401); self.assertEqual(req(auth,method='GET')[0],405); self.assertEqual(req(auth,https='off')[0],403); self.assertEqual(req(auth,ip='192.0.2.11')[0],403)
   status,body=req(auth); self.assertEqual(status,200); a,b,c=body['auth_token'].split('.'); dec=lambda x:base64.urlsafe_b64decode(x+'='*(-len(x)%4)); self.assertEqual(json.loads(dec(a)),{'alg':'RS256','typ':'JWT'}); self.assertEqual(json.loads(dec(b)),{'iss':'test-issuer','exp':body['expires_at']}); key.public_key().verify(dec(c),(a+'.'+b).encode(),padding.PKCS1v15(),hashes.SHA256()); self.assertTrue(3595<=body['expires_at']-time.time()<=3600)
   for _ in range(9): self.assertEqual(req(auth)[0],200)
   self.assertEqual(req(auth)[0],429); manage('revoke','test'); self.assertEqual(req(auth)[0],401); new=manage('rotate','test').split()[-1]; self.assertNotEqual(new,token); self.assertEqual(req(auth)[0],401); self.assertEqual(req('Bearer '+new)[0],429)
class TestClient(unittest.TestCase):
 def setUp(self): self.a={'auth_mode':'production','token_server_url':'https://example.com/token.php','token_server_api_key':'test.'+'a'*64}
 def test_dev(self): self.assertEqual(tc.obtain_token({'token':'legacy'}),'legacy')
 def test_https(self):
  for url in ['http://example.com','https://user:password@example.com','https://example.com/?x=1']:
   with self.assertRaises(ValueError): tc.validate_auth(dict(self.a,token_server_url=url))
 def test_fetch(self):
  opener=MagicMock(); opener.open.return_value.__enter__.return_value.read.return_value=json.dumps({'auth_token':'a.b.c','expires_at':int(time.time())+3600}).encode()
  with patch.object(tc.urllib.request,'build_opener',return_value=opener): self.assertEqual(tc.obtain_token(self.a),'a.b.c'); self.assertEqual(tc.obtain_token(self.a),'a.b.c')
  self.assertEqual(opener.open.call_count,2); request=opener.open.call_args.args[0]; self.assertEqual(request.get_method(),'POST'); self.assertEqual(request.get_header('Authorization'),'Bearer '+self.a['token_server_api_key'])
 def test_errors(self):
  opener=MagicMock(); opener.open.side_effect=OSError('secret')
  with patch.object(tc.urllib.request,'build_opener',return_value=opener):
   with self.assertRaisesRegex(tc.TokenError,'unavailable'): tc.obtain_token(self.a)
  opener.open.side_effect=None; opener.open.return_value.__enter__.return_value.read.return_value=b'{}'
  with patch.object(tc.urllib.request,'build_opener',return_value=opener):
   with self.assertRaises(tc.TokenError): tc.obtain_token(self.a)
 def test_redirect(self): self.assertIsNone(tc.NoRedirect().redirect_request(None,None,302,None,None,'https://other.example'))
 def test_platform_import_validation(self):
  for name in ['ZelloVoice','ZelloVoice-Linux']:
   with patch.dict(sys.modules,{'av':MagicMock(),'sounddevice':MagicMock()}):
    spec=importlib.util.spec_from_file_location('voice_'+name,root/name/'voice.py'); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    account=dict(self.a,username='test',password='pass',channelname='test',input='',output='',speakerout='false'); self.assertEqual(m.validate(account),account); self.assertEqual(m.validate({'username':'test','password':'pass','channelname':'test','token':'legacy'})['token'],'legacy')
    if name.endswith('Linux'):
     k=os.urandom(32); self.assertEqual(m.unlock(m.protect(account,k),k),account); self.assertEqual(m.import_account('\n'.join(f'{k}:{v}' for k,v in account.items()).encode()),account)
if __name__=='__main__': unittest.main(verbosity=2)
