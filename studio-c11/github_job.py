from pathlib import Path
import engine,zipfile,sys,re,shutil
root=Path(__file__).resolve().parent
custom=len(sys.argv)>1 and sys.argv[1]=='custom'
inp=root/('input.zip' if custom else 'source.zip')
if custom and (not inp.is_file() or inp.stat().st_size>32000000):raise ValueError('Chybí vstup nebo přesahuje 32 MB.')
dst=root/'build'
dst.mkdir(exist_ok=False)
def progress(i,n):
 if i==n or (i-1)%300==0:print(f'Budovy {i}/{n}',flush=True)
report=engine.run(inp,root/'out.zip',False,progress,custom)
if not any(r['facade'] or r['roof_image'] for r in report):raise RuntimeError('Žádná fotografie nebyla dostupná.')
with zipfile.ZipFile(root/'out.zip') as z:
 if sum(i.file_size for i in z.infolist())>175000000:raise ValueError('Výsledek je příliš velký.')
 for name in z.namelist():
  if '..' in name or name.startswith('/') or '\\' in name or ':' in name:raise ValueError('Neplatná cesta.')
  if name.endswith('/'):continue
  p=dst/name;p.parent.mkdir(parents=True,exist_ok=True)
  with z.open(name) as a,p.open('wb') as b:shutil.copyfileobj(a,b)
 print('Počet souborů',len(z.namelist()))