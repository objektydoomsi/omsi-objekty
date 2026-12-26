import engine as e
import os,json,secrets,threading,time,shutil,re,traceback,zipfile
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
root=e.DATA/'jobs';root.mkdir(parents=True,exist_ok=True)
token=os.environ.get('STUDIO_TOKEN','')
if not re.fullmatch('[A-Za-z0-9_+/=-]{32,128}',token):raise RuntimeError('Nastavte náhodný STUDIO_TOKEN o délce alespoň 32 znaků.')
allowed_origins={x.strip().rstrip('/') for x in os.environ.get('ALLOWED_ORIGINS','https://objektydoomsi.github.io').split(',') if x.strip()}
lock=threading.Lock()
state_lock=threading.Lock()
def clean():
 for d in root.iterdir():
  if re.fullmatch('[0-9a-f]{32}',d.name) and not d.is_symlink() and d.is_dir() and time.time()-d.stat().st_mtime>3600:shutil.rmtree(d)
def worker(d,preview,custom):
 def put(s):
  with state_lock:
   tmp=d/'state.tmp';tmp.write_text(s,'utf8');tmp.replace(d/'state')
 try:
  e.run(d/'input.zip' if custom else e.BASE/'source.zip',d/'map.zip',preview,lambda i,n:put('RUN '+str(i)+'/'+str(n)),custom)
  put('DONE')
 except Exception as ex:
  traceback.print_exc()
  put('ERROR '+(str(ex)[:180] if isinstance(ex,(ValueError,RuntimeError)) else 'Export se nezdařil. Zkontrolujte ZIP, model a záznam serveru.'))
  (d/'map.zip').unlink(missing_ok=True)
 finally:
  (d/'input.zip').unlink(missing_ok=True);lock.release()
class API(BaseHTTPRequestHandler):
 protocol_version='HTTP/1.1'
 disable_nagle_algorithm=True
 def setup(self):
  super().setup();self.connection.settimeout(90)
 def auth(self):
  if secrets.compare_digest(self.headers.get('Authorization','').encode(),('Bearer '+token).encode()):return True
  self.close_connection=True
  self.reply(401,'Chybí platný klíč serveru.');return False
 def cors(self):
  origin=self.headers.get('Origin','').rstrip('/')
  if origin and origin in allowed_origins:
   self.send_header('Access-Control-Allow-Origin',origin);self.send_header('Vary','Origin')
   self.send_header('Access-Control-Allow-Headers','Authorization, Content-Type')
   self.send_header('Access-Control-Allow-Methods','GET, POST, OPTIONS')
   self.send_header('Access-Control-Max-Age','600')
 def reply(self,status,msg):
  b=msg.encode('utf8');self.send_response(status);self.send_header('Content-Type','text/plain; charset=utf-8');self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(b)));self.cors();self.end_headers();self.wfile.write(b)
 def do_OPTIONS(self):
  origin=self.headers.get('Origin','').rstrip('/')
  if not origin or origin not in allowed_origins:return self.reply(403,'Tento web není povolený.')
  self.send_response(204);self.cors();self.send_header('Content-Length','0');self.end_headers()
 def do_GET(self):
  if self.path=='/health':return self.reply(200,'OK')
  if not self.auth():return
  if self.path=='/status':return self.reply(200,'Studio11 FREE')
  m=re.fullmatch('/jobs/([0-9a-f]{32})(/zip|/info|/part/[0-9]{1,5})?',self.path)
  if not m:return self.reply(404,'Neznámá cesta.')
  d=root/m[1]
  if not (d/'state').is_file():return self.reply(404,'Úloha nenalezena nebo vypršela.')
  with state_lock:s=(d/'state').read_text('utf8')
  if not m[2]:return self.reply(200,s)
  if s!='DONE':return self.reply(409,s)
  if m[2]=='/info':
   import hashlib
   with zipfile.ZipFile(d/'map.zip') as archive:expanded=sum(4096+4096*((i.file_size+4095)//4096) for i in archive.infolist())
   with (d/'map.zip').open('rb') as f:return self.reply(200,str(os.fstat(f.fileno()).st_size)+' '+hashlib.file_digest(f,'sha256').hexdigest()+' '+str(expanded))
  with (d/'map.zip').open('rb') as f:
   if m[2].startswith('/part/'):
    f.seek(int(m[2].split('/')[-1])*524288)
    b=f.read(524288)
    if not b:return self.reply(404,'Konec souboru.')
    self.send_response(200);self.send_header('Content-Type','application/octet-stream');self.send_header('Content-Length',str(len(b)));self.send_header('Cache-Control','no-store');self.cors();self.end_headers();self.wfile.write(b);return
   self.send_response(200);self.send_header('Content-Type','application/zip');self.send_header('Content-Length',str(os.fstat(f.fileno()).st_size));self.send_header('Cache-Control','no-store');self.cors();self.end_headers();shutil.copyfileobj(f,self.wfile)
 def do_POST(self):
  self.close_connection=True
  if not self.auth():return
  if self.path!='/jobs/free':return self.reply(404,'Neznámá cesta.')
  preview=False
  try:size=int(self.headers.get('Content-Length','-1'))
  except ValueError:size=-1
  if not 0<=size<=32000000 or self.headers.get('Transfer-Encoding'):return self.reply(413,'Povolen je ZIP do 32 MB.')
  if not lock.acquire(False):return self.reply(409,'Server právě zpracovává jinou úlohu.')
  d=root/secrets.token_hex(16)
  try:
   clean();d.mkdir()
   if size:
    with (d/'input.zip').open('wb') as f:
     remaining=size
     while remaining:
      buf=self.rfile.read(min(remaining,65536))
      if not buf:raise ValueError()
      f.write(buf);remaining-=len(buf)
    if not zipfile.is_zipfile(d/'input.zip'):raise ValueError()
   (d/'state').write_text('RUN 0','utf8')
   threading.Thread(target=worker,args=(d,preview,bool(size)),daemon=True).start()
  except Exception:
   lock.release()
   if d.is_dir():shutil.rmtree(d)
   return self.reply(400,'Nepodařilo se přijmout ZIP.')
  self.reply(202,d.name)
if __name__=='__main__':
 clean()
 class Service(ThreadingHTTPServer):
  last=0
  def service_actions(self):
   if time.time()-self.last>1800 and lock.acquire(False):
    try:clean();self.last=time.time()
    finally:lock.release()
 Service((os.getenv('BIND','0.0.0.0'),int(os.getenv('PORT','10000'))),API).serve_forever()

