from pathlib import Path
import math,struct,io,csv,zipfile,json,os,hashlib,re,shutil
from PIL import Image,ImageOps
BASE=Path(__file__).resolve().parent
DATA=Path(os.environ.get("DATA",str(BASE/"data")))
from math import dist
Image.MAX_IMAGE_PIXELS=24000000

def unpack(raw):
 f=io.BytesIO(raw)
 def get(fmt):return struct.unpack('<'+fmt,f.read(struct.calcsize('<'+fmt)))
 if get('4B')!=(132,25,1,23):raise ValueError('Formát O3D neodpovídá exportu Studia.')
 v=[get('8f') for _ in range(get('H')[0])]
 if not v or len(v)%5 or len(v)>5000 or any(not math.isfinite(x) or abs(x)>5000 for a in v for x in a):raise ValueError('Neplatné vrcholy.')
 if get('B')[0]!=73:raise ValueError('Chybí trojúhelníky.')
 t=[get('4H') for _ in range(get('H')[0])]
 if get('B')[0]!=38:raise ValueError('Chybí materiály.')
 mats=[]
 for _ in range(get('H')[0]):
  get('11f');mats.append(f.read(get('B')[0]).decode('ascii'))
 if len(mats) not in (2,3) or len(t)>len(v)*2 or any(max(a,b,c)>=len(v) or m>=len(mats) for a,b,c,m in t):raise ValueError('Nepodporovaný model.')
 return v,t,mats

def encode(v,t,mats):
 pack=struct.pack
 if max(len(v),len(t))>65535:raise ValueError('Příliš složitý dům.')
 b=bytearray(pack('<4BH',132,25,1,23,len(v)))
 for p in v:b.extend(pack('<8f',*p))
 b.extend(pack('<BH',73,len(t)))
 for tri in t:b.extend(pack('<4H',*tri))
 b.extend(pack('<BH',38,len(mats)))
 for m in mats:b.extend(pack('<11fB',1,1,1,1,0,0,0,0,0,0,0,len(m))+m.encode('ascii'))
 b.extend(pack('<B16f',121,*(int(i%5==0) for i in range(16))))
 return b

def clip(poly,fn):
 out=[]
 for p,q in zip(poly,poly[1:]+poly[:1]):
  a,b=fn(*p),fn(*q)
  if a>=0:out.append(p)
  if (a<0)!=(b<0):
   u=a/(a-b);out.append(tuple(x+u*(y-x) for x,y in zip(p,q)))
 return out

def mesh(raw,key,tags,wall,roof,ortho=False):
 v,t,mats=unpack(raw);n=len(v)//5;h=max(a[1] for a in v)
 if h<=0 or n<3:raise ValueError('Neplatná výška nebo půdorys.')
 ring=[(v[i*4][0],v[i*4][2]) for i in range(n)]
 edges=list(zip(ring,ring[1:]+ring[:1]))
 p,q=max(edges,key=lambda e:math.dist(*e));L=math.dist(p,q)
 if L<.05:raise ValueError('Neplatná hrana.')
 a,b=(q[0]-p[0])/L,(q[1]-p[1])/L
 U=lambda x,y:a*x+b*y
 V=lambda x,y:-b*x+a*y
 def span(fn):
  x=[fn(*p) for p in ring];return min(x),max(x)
 u,U1=span(U);v0,V1=span(V);w=U1-u;d=V1-v0
 if min(w,d)<.01:raise ValueError('Nulová plocha.')
 kind=tags.get('roof:shape','')
 if not kind:kind='gabled' if h<11 and max(w,d)<32 else 'flat'
 if kind not in ('flat','gabled','hipped','skillion','pyramidal','mansard','round','dome','half-hipped'):kind='gabled'
 rise=min(d*.27,4,h*.3)
 try:rise=min(h*.55,12,max(.2,float(tags.get('roof:height',rise))))
 except ValueError:pass
 if kind=='flat':rise=0
 # (gradient along U, gradient along V, constant) in normalized coordinates
 planes=[(0,0,0)] if not rise else [(0,2,0),(0,-2,2)]
 if kind=='skillion':planes=[(0,1,0)]
 if kind in ('hipped','half-hipped','pyramidal','mansard','dome'):
  k=2 if kind in ('pyramidal','dome') else max(2.2,2*w/d)
  c=.42 if kind=='half-hipped' else 0
  planes.extend([(k,0,c),(-k,0,k+c)])
 if kind=='mansard':planes=[(i*2,j*2,k*2) for i,j,k in planes]+[(0,.6,.7),(0,-.6,1.3)]
 if kind in ('round','dome'):
  arc=[(0,4-8*(i+.5)/6,4*i*(i+1)/36) for i in range(6)]
  planes=arc+([(j,0,k) for _,j,k in arc] if kind=='dome' else [])
 def z(i,x,y):
  A,B,C=planes[i];return rise*(A*(U(x,y)-u)/w+B*(V(x,y)-v0)/d+C)
 def top(x,y):return h+min(z(i,x,y) for i in range(len(planes)))
 vv=[];tt=[];mm=[]
 def mat(s):
  if s not in mm:mm.append(s)
  return mm.index(s)
 def tri(i,j,k,m):tt.append((i,j,k,mat(m)))
 photo=0
 for i,(p,q) in enumerate(edges):
  l=math.dist(p,q)
  if l<.00001:continue
  block=v[4*i:4*i+4];real=t[2*i][3]==2
  if real:photo+=1
  normal=block[0][3:6];M=mats[2] if real else wall
  cuts={0.,1.}
  for j in range(len(planes)):
   for k in range(j):
    e=z(j,*p)-z(k,*p);f=z(j,*q)-z(k,*q)
    if e*f<0:
     s=e/(e-f);x,y=[r+s*(t0-r) for r,t0 in zip(p,q)]
     if abs(h+z(j,x,y)-top(x,y))<.00001:cuts.add(round(s,8))
  prev=None
  for s in sorted(cuts):
   x,y=[r+s*(t0-r) for r,t0 in zip(p,q)]
   j=len(vv)
   for upper in (False,True):
    if real:
     l0,l1=(3,2) if upper else (0,1)
     tx,ty=[block[l0][a]*(1-s)+block[l1][a]*s for a in (6,7)]
     
    else:tx=(1-s)*max(1,round(l/12));ty=0 if upper else max(1,round(h/12))
    vv.append((x,top(x,y) if upper else 0,y,*normal,tx,ty))
   if prev is not None:tri(prev,j,j+1,M);tri(prev,j+1,prev+1,M)
   prev=j
 radius=max(max(abs(x),abs(y)) for x,y in ring)+1
 for ia,ib,ic,m in t:
  if m!=1:continue
  for i,(A,B,C) in enumerate(planes):
   poly=[(v[j][0],v[j][2]) for j in (ia,ib,ic)]
   for k in range(len(planes)):
    if i!=k:poly=clip(poly,lambda x,y:z(k,x,y)-z(i,x,y))
    if len(poly)<3:break
   if len(poly)<3:continue
   nx=-rise*(A*a/w-B*b/d);nz=-rise*(A*b/w+B*a/d);le=math.sqrt(nx*nx+nz*nz+1)
   start=len(vv)
   for x,y in poly:
    uv=(.5+x/(2*ortho[0]),.5-y/(2*ortho[1])) if ortho else ((U(x,y)-u)/6,(V(x,y)-v0)/6)
    vv.append((x,top(x,y),y,nx/le,1/le,nz/le,*uv))
   for j in range(1,len(poly)-1):
    x,y=poly[0];r,s=poly[j];g,k=poly[j+1]
    if abs((r-x)*(k-y)-(s-y)*(g-x))>1e-8:tri(start,start+j,start+j+1,roof)
 if not tt or not any(abs(vv[face[0]][4])>0 for face in tt):raise ValueError('Chybí střecha.')
 return encode(vv,tt,mm),kind,photo

def pairs(ps):return zip(ps,ps[1:]+ps[:1])
def seg(q,a,b):
 t=max(0,min(1,((q[0]-a[0])*(b[0]-a[0])+(q[1]-a[1])*(b[1]-a[1]))/max(.000001,dist(a,b)**2)))
 return dist(q,(a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1])))
def inside(q,p):
 x,y=q
 return sum((a[1]>y)!=(b[1]>y) and x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0] for a,b in pairs(p))%2
def clean(p):
 a=[]
 for pt in p:
  if not a or dist(a[-1],pt)>.04:a.append(pt)
 if len(a)>1 and dist(a[0],a[-1])<.04:a.pop()
 if len(a)>450:return []
 while len(a)>3:
  n=len(a)
  j=next((k for k in range(n) if seg(a[k],a[k-1],a[(k+1)%n])<.035),None)
  if j is None:break
  a.pop(j)
 area=sum(x*y1-x1*y for (x,y),(x1,y1) in pairs(a))
 if abs(area)<12:return []
 return a[::-1] if area>0 else a
def roof(p):
 ids=list(range(len(p)));ts=[]
 while len(ids)>3:
  for j,b in enumerate(ids):
   a=ids[j-1];c=ids[(j+1)%len(ids)]
   if cross(p[a],p[b],p[c])>=-1e-6:continue
   if any(max(cross(p[a],p[b],p[z]),cross(p[b],p[c],p[z]),cross(p[c],p[a],p[z]))<.000001 for z in ids if z not in (a,b,c)):continue
   ts.append((a,b,c));ids.pop(j);break
  else:return []
 return ts+[tuple(ids)]
def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1])
