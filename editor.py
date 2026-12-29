import tkinter as tk
from tkinter import ttk,messagebox,filedialog
import os,re,struct,zlib,subprocess,datetime
from pathlib import Path
from idiomas import tr
BACK=Path(os.environ['LOCALAPPDATA'])/'ForjaDD'/'Backups'
SAVE=exe=None
legacy=False
def crc(data):
    a=0xffffffff
    for c in data:
        a^=c<<24
        for _ in range(8):
            a=((a<<1)^(0x04c11db7 if a>>31 else 0))&0xffffffff
    return a^0xffffffff
def check(ok,msg=tr('Formato de save incompatível.')):
    if not ok: raise ValueError(msg)
def decode(raw):
    v,n,size,total,c,tag,block,s,t=struct.unpack_from('<9I',raw)
    check(v==49 and tag==0x9e2a83c1 and block==131072 and total==len(raw)-20 and c==crc(raw[20:]) and size==t and size<16000000)
    count=(size+block-1)//block
    pos=36+8*count
    check(pos+s==len(raw))
    out=bytearray()
    for j in range(count):
        a,b=struct.unpack_from('<II',raw,36+8*j)
        piece=zlib.decompress(raw[pos:pos+a])
        check(len(piece)==b)
        out.extend(piece)
        pos+=a
    check(pos==len(raw) and len(out)==size)
    return out
def items(data):
    out=[]
    for m in re.finditer(rb'(?:DunDefEquipment|DunDefAccessories|DD_PortalPromo)[\w.]+\x00',data):
        x=m.start()
        if x<244 or struct.unpack_from('<I',data,x-4)[0]!=len(m[0]):continue
        name=m[0][:-1].decode().split('.')[-1]
        if data[x-244:x-240]==bytes(range(4)):
            out.append((name,x))
    return out
def running():
    return b'dundefgame.exe' in subprocess.check_output([str(Path(os.environ['SystemRoot'])/'System32/tasklist.exe'),'/FI','IMAGENAME eq DunDefGame.exe','/FO','CSV'],creationflags=subprocess.CREATE_NO_WINDOW).lower()
import ctypes as c,hashlib,time
from ctypes import wintypes as win
import sys
f=sys.modules[__name__]

k=c.WinDLL('kernel32',use_last_error=True)
import csv
def number(b,i=0):return struct.unpack_from('<I',b,i)[0]
def connect():
 global legacy
 digest=hashlib.sha256(exe.read_bytes()).hexdigest()
 legacy=digest=='6dba5297c981292167d2e5126a5d421cbd9a5700fd5741698409fff4143f87de'
 check(legacy or digest=='37111718bfe1adfceaacf81399e8bc3fc0dff7e45f881dbf22d03c50dde6fcd6',tr('Versão incompatível.'))
 rows=subprocess.check_output([str(Path(os.environ['SystemRoot'])/'System32/tasklist.exe'),'/FI','IMAGENAME eq DunDefGame.exe','/FO','CSV','/NH'],creationflags=subprocess.CREATE_NO_WINDOW).decode(errors='ignore')
 for row in csv.reader(rows.splitlines()):
  if row and row[0].lower()=='dundefgame.exe':
   h=k.OpenProcess(0x100438,False,int(row[1]))
   path=c.create_unicode_buffer(1024)
   if h and k.QueryFullProcessImageNameW(h,0,path,c.byref(win.DWORD(1024))) and Path(path.value)==exe:return h
   if h:k.CloseHandle(h)
 if f.running():raise ValueError('Abra o jogo Win32 com o mesmo usuário do painel.')
 return None
def read(h,p,n):
 b=c.create_string_buffer(n)
 if p and k.ReadProcessMemory(h,c.c_void_p(p),b,n,None):return b.raw
 return bytes(n)
def panel(h,p):
 if not p:return 0
 b=read(h,p,1656)
 if number(b)!=0xfee760:return 0
 a=number(b,1612)
 card=read(h,number(b,1652),1152)
 if number(card)==0xf62008 and number(card,1148)==a:return a
 return 0
def active_hero(h,controller):
 if not controller:return 0
 b=read(h,controller,2424)
 if number(b)!=(0xf80710 if legacy else 0xf9be58):return 0
 local=read(h,number(b,952),68)
 if number(local)!=(0xf0a398 if legacy else 0xf25ba0) or number(local,64)!=controller:return 0
 hero_addr=number(b,2420)
 if not hero_addr:return 0
 data=read(h,hero_addr,1328)
 return hero_addr if number(data)==(0xf22a68 if legacy else 0xf7d608) and 0<=number(data,1324)<=100 else 0
class Finder:
 def __init__(self):
  self.last=0
  self.cursor=0
  self.base=0
  self.known=[]
 def find(self,h,char=False):
  valid=active_hero if char else panel
  if self.last and valid(h,self.last):return self.last
  self.last=0
  arr,n=struct.unpack('<II',read(h,(0x11583dc if legacy else 0x117858c),8))
  if not 1<n<1000000:return 0
  if self.base!=arr or self.cursor>n:
   self.base=arr;self.cursor=n
  for candidate in self.known:
   if valid(h,candidate):
    self.last=candidate
    return candidate
  def scan(lo,hi):
   data=read(h,arr+lo*4,(hi-lo)*4)
   for i in range(hi-lo-1,-1,-1):
    p=number(data,i*4)
    if not p or p%16:continue
    v,idx=struct.unpack('<II',read(h,p,8))
    if idx==lo+i and v==((0xf80710 if legacy else 0xf9be58) if char else 0xfee760) :
     if p not in self.known:self.known=([p]+self.known)[:24]
     if valid(h,p):return p
   return 0
  recent=max(0,n-2048)
  self.last=scan(recent,n)
  if not self.last:
   hi=min(self.cursor or n,recent)
   lo=max(0,hi-(4096 if char else 1100))
   self.last=scan(lo,hi)
   self.cursor=lo
  return self.last
item_finder=Finder()
hero_finder=Finder()
def locate(h,char=False):
 return (hero_finder if char else item_finder).find(h,char)
def model(h,b):
 idx=number(read(h,number(b,56)+44,4))
 table,n=struct.unpack('<II',read(h,0x1166254,8))
 if not 0<idx<n:return ''
 ptr=number(read(h,table+4*idx,4))
 entry=read(h,ptr,160)
 if number(entry,8)>>1!=idx:return ''
 return entry[16:].split(bytes(1))[0].decode('ascii','ignore')
def catalog():
 d=f.decode(f.SAVE.read_bytes())
 result={}
 for name,x in f.items(d):
  uid=bytes(d[x-92:x-84])
  if any(uid):result[uid]=name
 return result
hero=[tr('Vida'),tr('Velocidade'),tr('Dano do herói'),tr('Conjuração'),tr('Habilidade 1'),tr('Habilidade 2'),tr('Vida da torre'),tr('Ritmo da torre'),tr('Dano da torre'),tr('Alcance da torre')]
elements=[tr('Sem elemento'),tr('Choque'),tr('Fogo'),tr('Veneno'),tr('Genérico')]
types_el=['','DunDefDamageType_Lightning','DunDefDamageType_Fire','DunDefDamageType_Poison','DunDefDamageType_Generic']
weapon_fields=[tr('Dano à distância'),tr('Dano elemental'),tr('Elemento'),tr('Projéteis extras'),tr('Vel. projétil'),tr('Vel. de carga'),tr('Recuo')]
def object_name(h,ptr):
 if not ptr:return ''
 table,n=struct.unpack('<II',read(h,0x1166254,8))
 i=number(read(h,ptr+44,4))
 if not 0<i<n:return ''
 entry=read(h,number(read(h,table+4*i,4)),112)
 return entry[16:].split(bytes(1))[0].decode('ascii','ignore') if number(entry,8)>>1==i else ''
def element_id(h,ptr):
 if not ptr:return 0
 label=object_name(h,ptr)
 if label and label in types_el and object_name(h,number(read(h,ptr+52,4)))=='Class':return types_el.index(label)
 return -1
def element_object(h,choice):
 if not choice:return 0
 arr,n=struct.unpack('<II',read(h,(0x11583dc if legacy else 0x117858c),8))
 check(0<n<2000000 and 1<=choice<len(types_el),tr('Elemento indisponível.'))
 for i,(ptr,) in enumerate(struct.iter_unpack('<I',read(h,arr,n*4))):
  if not ptr:continue
  b=read(h,ptr,56)
  if number(b,4)==i and number(b,48)==0 and number(b,52)==ptr:
   class_type=ptr
   break
 else:raise ValueError(tr('Classes indisponíveis.'))
 for i,(ptr,) in enumerate(struct.iter_unpack('<I',read(h,arr,n*4))):
  if not ptr:continue
  b=read(h,ptr,56)
  if number(b,4)==i and number(b,48)==0 and number(b,52)==class_type and element_id(h,ptr)==choice:return ptr
 raise ValueError(tr('Elemento não encontrado nesta partida.'))
def snapshot(h,p,ids):
 a=panel(h,p)
 b=read(h,a,548)
 if len(b)<548:return None
 uid=b[532:540]
 if number(b)!=(0xfce0f0 if legacy else 0xfe9d40) or not any(uid) or panel(h,p)!=a:return None
 raw=ids.get(uid) or model(h,b)
 if not raw:return None
 name=(raw.replace('Equipment_Familiar_','Pet • ').replace('ArmorBase_',' • '))
 if 'Familiar' in raw or 'Pet_' in raw or 'Familiar' in read(h,number(b,540),min(128,number(b,544)*2)).decode('utf-16-le','ignore'):
  name='Pet • '+(raw.split('Familiar')[-1] or raw).strip('_').replace('Dragon','Dragão').replace('Tiger','Tigre').replace('_',' ')

 fields={s:(64+4*i,0,10000) for i,s in enumerate(hero)}
 if 'Armor' in raw:
  fields.update({s:(108+8*i,0,50) for i,s in enumerate([tr('Física %'),tr('Veneno %'),tr('Fogo %'),tr('Elétrica %')])})
 kind=read(h,a+2084,1)[0] if not name.startswith('Pet •') and 'Armor' not in raw and 'Accessory' not in raw else 0
 if 'Familiar' in raw or kind==2 or 'Broadsword' in raw or 'Calamity' in raw:
  fields[tr('Dano base')]=(136,0,500000)
 if kind in (1,2,3,4):
  if kind!=2:
   fields[tr('Dano à distância')]=(136,0,500000)
   fields[tr('Projéteis extras')]=(140,0,12)
   fields[tr('Vel. projétil')]=(144,0,100000)
  if kind==1:fields[tr('Vel. de carga')]=(200,0,127)
  fields[tr('Recuo')]=(176,0,127)
  elem=element_id(h,number(b,148))
  if elem>=0:
   fields[tr('Elemento')]=(148,0,4)
   fields[tr('Dano elemental')]=(152,0,500000)
 fields.update({tr('Nível'):(512,1,999),tr('Nível máximo'):(292,1,999)})
 vals={s:struct.unpack_from('<i',b,o)[0] for s,(o,_,_) in fields.items()}
 if tr('Elemento') in fields:vals[tr('Elemento')]=elem
 if not 1<=vals[tr('Nível')]<=vals[tr('Nível máximo')]<=999:return None
 return (a,uid),name,fields,vals
RES=tr('Proteção geral')
def character(h,p,ids):
 a=active_hero(h,p)
 if not a:return None
 b=read(h,a,1536)
 if number(b)!=(0xf22a68 if legacy else 0xf7d608) or not 0<=number(b,1324)<=100:return None
 n=number(b,1384)
 if not 2<=n<=64:return None
 name=tr('Herói')
 if not name:return None
 count=number(b,1460)
 if count>30:return None
 bonus=[0]*10
 for (gear,) in struct.iter_unpack('<I',read(h,number(b,1456),count*4)):
  gearbuf=read(h,gear,548)
  if number(gearbuf)!=(0xfce0f0 if legacy else 0xfe9d40):return None
  bonus=[x+y for x,y in zip(bonus,struct.unpack_from('<10i',gearbuf,64))]
 vals=struct.unpack_from('<10i',b,1284)
 if any(abs(x)>10000 for x in vals):return None
 fields={s:(1284+i*4,bonus[i],bonus[i]+(2000 if legacy else 10000)) for i,s in enumerate(hero)}
 fields[tr('Nível')]=(1324,1,100)
 values={s:vals[i]+bonus[i] for i,s in enumerate(hero)}
 values[tr('Nível')]=number(b,1324)
 state=None if legacy else blue_state(h,p)
 if state:
  addr=state[0]+1716
  factor=struct.unpack('<f',read(h,addr,4))[0]
  if 0.099999<=factor<=1 and abs(factor*100-round(factor*100))<0.00001:
   fields[RES]=(addr-a,0,90)
   values[RES]=100-round(factor*100)
 return (a,'hero',b[1364:1380]),name,fields,values
def apply(h,p,ids,old,goal,restoring=False):
 ishero=old[0][1]=='hero'
 snap=character if ishero else snapshot
 check(old and snap(h,p,ids)==old,tr('Seleção alterada. Confira a ficha.'))
 key,name,fields,values=old
 check(goal.keys()==values.keys() and (ishero or goal[tr('Nível')]<=goal[tr('Nível máximo')]),tr('O nível deve caber no máximo.'))
 changes=[s for s in fields if goal[s]!=values[s]]
 check(changes,tr('Escolha um valor diferente.'))
 for s in changes:
  o,lo,hi=fields[s]
  check(restoring or min(lo,values[s])<=goal[s]<=max(hi,values[s]),f'{s} • {lo} – {hi}')
 check(not legacy or (ishero and all(s in hero for s in changes)),tr('Versão incompatível.'))
 pc=p if ishero else locate(h,True)
 scene=local_map(h,pc) if pc else None
 check(scene,tr('Entre na partida local.'))
 raw=f.SAVE.read_bytes()
 f.decode(raw)
 f.BACK.mkdir(parents=True,exist_ok=True)
 backup=f.BACK/f.datetime.datetime.now().strftime('Win32-%Y%m%d-%H%M%S-%f.dun')
 with backup.open('xb') as stream:stream.write(raw)
 check(backup.read_bytes()==raw,tr('Falha no backup.'))
 target_el=element_object(h,goal[tr('Elemento')]) if tr('Elemento') in changes else None
 current=values.copy()
 changes.sort(key=lambda s: -1 if s==tr('Nível máximo') and goal[s]>values[s] else 1 if s==tr('Nível máximo') else 0)
 for s in changes:
  check(local_map(h,pc)==scene and locate(h,ishero)==p and snap(h,p,ids)==(key,name,fields,current),tr('A ficha mudou. Confira os valores já aplicados.'))
  offset=fields[s][0]
  val=c.c_int32(goal[s]-(fields[s][1] if ishero and s in hero else 0))
  if ishero and s==RES:
   check(0<=goal[s]<=90,'Escolha de 0 a 90%.')
   val=c.c_float((100-goal[s])/100)
  if s==tr('Elemento'):
   check(element_id(h,target_el)==goal[s],tr('O elemento mudou.'))
   val=c.c_uint32(target_el)
  check(k.WriteProcessMemory(h,c.c_void_p(key[0]+offset),c.byref(val),4,None),tr('Não foi possível aplicar. Confira a ficha.'))
  current[s]=goal[s]
  check(snap(h,p,ids)==(key,name,fields,current),tr('O jogo atualizou a ficha. Confira os valores.'))
 return current
def blue_state(h,pc):
 if not active_hero(h,pc):return None
 b=read(h,pc,1724)
 pawn=number(b,544)
 world=number(b,272)
 if not pawn or not world or b[150]!=3:return None
 zone=read(h,world,981)
 if number(zone)!=(0xeab728 if legacy else 0xec6ab0) or zone[980]!=0:return None
 actor=read(h,pawn,3316)
 if number(actor)!=0xfeb578 or number(actor,556)!=pc or number(actor,272)!=world:return None
 cur,cap=struct.unpack_from('<ii',b,1716)
 other,limit=struct.unpack_from('<ii',actor,3308)
 if not 0<cap==limit<=100000 or not (0<=cur<=cap and 0<=other<=cap):return None
 return pawn,cap,cur,other
def refill(h,pc,state):
 pawn,cap,cur,other=state
 for pos,val in ((pc+1716,cur),(pawn+3308,other)):
  if val>=cap:continue
  now=blue_state(h,pc)
  if not now or now[:2]!=(pawn,cap):return
  amount=c.c_int32(cap)
  if not k.WriteProcessMemory(h,c.c_void_p(pos),c.byref(amount),4,None):raise OSError('Mana indisponível')
from tkinter import ttk
BG='#102033'; FG='#eaf3fb'; GREEN='#69e5bf'
def tower_class(h,cl):
 table,total=struct.unpack('<II',read(h,0x1166254,8))
 for _ in range(12):
  if not cl:return False
  info=read(h,cl,64)
  idx=number(info,44)
  if not 0<idx<total:return False
  entry=number(read(h,table+4*idx,4))
  name=read(h,entry+16,32).split(bytes(1))[0]
  if name==b'DunDefTower':return True
  if name==b'Actor':return False
  cl=number(info,60)
 return False
def local_map(h,pc):
 hero_ptr=active_hero(h,pc)
 if not hero_ptr:return None
 b=read(h,pc,276)
 world=number(b,272);level=number(b,40)
 zone=read(h,world,981)
 if number(zone)!=(0xeab728 if legacy else 0xec6ab0) or zone[980]!=0 or b[150]!=3:return None
 if number(read(h,level,4))!=(0xefdd58 if legacy else 0xf194f0):return None
 return world,level,hero_ptr
def placed(h,scene):
 world,level,creator=scene
 arr,n,cap=struct.unpack('<III',read(h,level+60,12))
 if not arr or not 1<=n<=cap<=200000:return None
 actors=read(h,arr,n*4)
 if not any(actors):return None
 result={}
 for (p,) in struct.iter_unpack('<I',actors):
  if not p or number(read(h,p+1928,4))!=creator:continue
  b=read(h,p,1932)
  if number(b,272)!=world or number(b,40)!=level or number(b,1928)!=creator:continue
  if number(b,1476)!=5 or not tower_class(h,number(b,52)):continue
  key=(p,number(b,4),number(b,44),number(b,48),number(b,52))
  result[key]=(number(b,1904),number(b,540))
 return result
class Stars:
 def __init__(self):
  self.scene=None;self.seen=set();self.count=0;self.pending={}
 def poll(self,h,pc):
  scene=local_map(h,pc)
  if not scene:return tr('aguardando jogo local')
  towers=placed(h,scene)
  if towers is None:return tr('aguardando mapa')
  if scene!=self.scene:
   self.scene=scene;self.seen=set(towers);self.count=0;self.pending.clear()
  for key,(before,deadline) in list(self.pending.items()):
   rank,hp=towers.get(key,(None,0))
   if rank!=5 or not 0<hp<2147483648 or time.monotonic()>deadline:
    self.pending.pop(key);continue
   p=key[0]
   b=read(h,p,1932)
   cap=number(b,544)
   if not before<cap<2147483648:continue
   self.pending.pop(key)
   if hp>=cap or number(b,540)!=hp or number(b,1904)!=5:continue
   if (p,number(b,4),number(b,44),number(b,48),number(b,52))!=key:continue
   if number(b,1928)!=scene[2] or number(b,272)!=scene[0] or number(b,40)!=scene[1]:continue
   if local_map(h,pc)!=scene or read(h,p+540,8)!=b[540:548]:continue
   value=c.c_int32(cap)
   if not k.WriteProcessMemory(h,c.c_void_p(p+540),c.byref(value),4,None):raise OSError()
  self.seen.intersection_update(towers)
  for key,(rank,hp) in towers.items():
   if key in self.seen or not 0<hp<2147483648:continue
   if rank==5:self.seen.add(key);continue
   if rank!=0:continue
   p=key[0]
   if local_map(h,pc)!=scene or key not in (placed(h,scene) or {}):continue
   b=read(h,p,1932)
   if number(b,1904)!=0 or number(b,1476)!=5 or number(b,1928)!=scene[2]:continue
   if (p,number(b,4),number(b,44),number(b,48),number(b,52))!=key:continue
   value=c.c_int32(5)
   if not k.WriteProcessMemory(h,c.c_void_p(p+1904),c.byref(value),4,None):raise OSError()
   if number(read(h,p+1904,4))!=5:raise OSError()
   self.seen.add(key);self.count+=1
   before=number(b,544)
   if 0<before<2147483648:self.pending[key]=(before,time.monotonic()+2.0)
  return tr('ligada')+' • '+str(self.count)
class Window:
 def __init__(self,w,h):
  self.w=w;self.h=h;self.ids={} if legacy else catalog();self.old=False;self.undo={};self.p=0
  w.title('Forja 1.0 beta 2 • '+('10.8.0' if legacy else '10.10.1')+' | Offline');w.configure(bg=BG);w.attributes('-topmost',True);w.geometry('+22+85')
  w.option_add('*Font','{Segoe UI} 10')
  self.title=tk.Label(w,text=tr('Abra a ficha do equipamento'),bg=BG,fg=GREEN,font=('Segoe UI',14,'bold'),wraplength=380)
  self.title.pack(pady=(12,2))
  self.info=tk.Label(w,text=tr('Aguardando o jogo local…'),bg=BG,fg=FG);self.info.pack()
  self.auto=tk.BooleanVar(value=False)
  self.stars=Stars()
  self.starbtn=tk.Checkbutton(w,text=tr('Novas torres ★★★')+' • '+tr('desligada'),variable=self.auto,indicatoron=False,bg='#294766',fg=FG,selectcolor='#996017',activebackground='#825514',activeforeground=FG,relief='flat',pady=5,command=self.toggle_stars)
  self.starbtn.pack(fill='x',padx=12,pady=(0,4))
  self.bulk=tk.StringVar(value="500")
  self.basepoints=tk.BooleanVar(value=True)
  self.infinite=tk.BooleanVar(value=False)
  self.manabtn=tk.Checkbutton(w,text=tr('Mana infinita')+' • '+tr('desligada'),variable=self.infinite,indicatoron=False,bg='#294766',fg=FG,selectcolor='#1563ad',activebackground='#356e98',activeforeground=FG,relief='flat',pady=5,command=self.blue)
  self.manabtn.pack(fill='x',padx=12,pady=5)
  self.mode=tk.IntVar(value=int(legacy))
  switch=tk.Frame(w,bg=BG);switch.pack(pady=6)
  for i,t in enumerate([tr('Item selecionado'),tr('Personagem')]):
   if legacy and not i:continue
   tk.Radiobutton(switch,text=t,variable=self.mode,value=i,indicatoron=False,selectcolor=GREEN,bg='#d6e2ef',fg=BG,padx=15,pady=5,command=self.refresh).pack(side='left')
  if legacy:self.starbtn.pack_forget();self.manabtn.pack_forget()
  self.box=tk.Frame(w,bg=BG);self.box.pack(padx=12,pady=10,fill='x')
  self.msg=tk.Label(w,text=tr('Abra a ficha de um item no jogo.'),bg=BG,fg='#ffd696',wraplength=325,width=46)
  self.msg.pack(pady=(0,10))
  self.tick()
 def refresh(self):
  if self.h:
   self.p=locate(self.h,bool(self.mode.get()))
   self.draw((character if self.mode.get() else snapshot)(self.h,self.p,self.ids))
 def blue(self):
  label=tr('desligada')
  if self.infinite.get():
   label=tr('aguardando partida local')
   if self.h:
    pc=locate(self.h,True)
    state=blue_state(self.h,pc)
    if state:
     try:
      refill(self.h,pc,state)
      label=tr('ligada')+' • '+str(state[1])
     except OSError:
      self.infinite.set(False)
      label=tr('falha ao repor')
  self.manabtn.config(text=tr('Mana infinita')+' • '+label)
 def toggle_stars(self):
  self.stars=Stars()
  self.update_stars()
 def update_stars(self):
  status=tr('desligada')
  if self.auto.get():
   try:status=self.stars.poll(self.h,locate(self.h,True)) if self.h else tr('aguardando jogo')
   except (OSError,struct.error,ValueError,OverflowError):
    self.auto.set(False);status=tr('falha • desligada')
  self.starbtn.config(text=tr('Novas torres ★★★')+' • '+status)
 def tick(self):
  if not self.h:
   self.h=connect()
   self.w.after(1500,self.tick);return
  if k.WaitForSingleObject(self.h,0)==0:self.w.destroy();return
  try:
   if self.infinite.get():self.blue()
   if self.auto.get():self.update_stars()
   self.p=locate(self.h,bool(self.mode.get()))
   now=(character if self.mode.get() else snapshot)(self.h,self.p,self.ids) if self.p else None
   if now!=self.old:self.draw(now)
  except (struct.error,OSError,ValueError,OverflowError):
   self.draw(None)
   self.msg.config(text=tr('Relendo a ficha…'))
  self.w.after(100 if self.auto.get() or self.infinite.get() else 700 if self.w.state()=='iconic' else 300,self.tick)
 def draw(self,item):
  self.old=item
  for child in self.box.winfo_children():child.destroy()
  if not item:
   if self.mode.get():
    self.title.config(text=tr('Buscando personagem…'));self.info.config(text=tr('Jogo conectado • modo local'));self.msg.config(text=tr('Entre na taverna com o personagem desejado.'));return
   self.title.config(text=tr('Abra a ficha de um item'));self.info.config(text=tr('Jogo conectado • modo local'));self.msg.config(text=tr('Clique no equipamento para ver os atributos.'));return
  key,name,fields,vals=item
  self.title.config(text=name+('  •  '+tr('Nível')+' '+str(vals[tr('Nível')]) if key[1]=='hero' else ''))
  if key[1]!="hero":self.info.config(text=f"{tr('Nível')} {vals[tr('Nível')]} / {vals[tr('Nível máximo')]}    •    Win32    •    Local")
  self.msg.config(text=tr('Aplicar no jogo'))
  char=key[1]=='hero'
  if char:
   self.info.config(text=tr('Totais com os itens • ajusta os pontos próprios'))
   self.msg.config(text=tr('Aplicar no jogo'))
  self.inputs={s:tk.StringVar(value=str(v)) for s,v in vals.items()}
  tabs=ttk.Notebook(self.box);tabs.pack(fill='x')
  weapon=[s for s in weapon_fields if s in fields]
  pages={}
  for title,keys in [(tr('Arma'),weapon),(tr('Equipamento'),[] if char else [s for s in fields if s not in hero and s not in weapon]),(tr('Herói'),hero[:6]),(tr('Torres'),hero[6:]),(tr('Nível'),[tr('Nível')] if char and not legacy else [])]:
   if not keys:continue
   page=tk.Frame(tabs,padx=6,pady=6,bg='#edf3f7');tabs.add(page,text='  '+title+'  ')
   for i,s in enumerate(keys):
    if char and s==tr('Nível'):
     ttk.Button(page,text=tr('Nível 100'),command=lambda:self.inputs[tr('Nível')].set('100')).grid(row=1,column=0,columnspan=5,sticky='ew')
     tk.Label(page,text=tr('O nível não altera a experiência (XP).'),bg='#edf3f7',fg=BG).grid(row=2,column=0,columnspan=5)
    pages[s]=page
    if s==tr('Elemento'):
     tk.Label(page,text=tr('Elemento'),bg='#edf3f7',fg=BG,anchor='w').grid(row=i,column=0,sticky='w')
     combo=ttk.Combobox(page,values=elements,state='readonly',width=16)
     combo.current(vals[s]);combo.grid(row=i,column=1,columnspan=5,sticky='ew')
     combo.bind('<<ComboboxSelected>>',lambda e:self.inputs[tr('Elemento')].set(str(e.widget.current())))
     continue
    v=self.inputs[s]
    tk.Label(page,text=s,bg='#edf3f7',fg=BG,width=18,anchor='w').grid(row=i,column=0,pady=5)
    for col,delta in [(1,-1),(3,1),(4,10),(5,100)]:
     if delta==100 and fields[s][2]<=100:continue
     ttk.Button(page,text=f'{delta:+}',width=5,command=lambda s=s,d=delta:self.adjust(s,d)).grid(row=i,column=col,padx=1)
    tk.Entry(page,textvariable=v,width=6,justify='center',font=('Segoe UI',11,'bold')).grid(row=i,column=2)
  if char and not legacy:
   page=tk.Frame(tabs,padx=8,pady=8,bg='#edf3f7')
   tabs.add(page,text=tr('Resistências'))
   if RES in fields:
    tk.Label(page,text=tr('Redução geral de dano (%)'),bg='#edf3f7').pack()
    ttk.Spinbox(page,from_=0,to=90,textvariable=self.inputs[RES],width=7,justify='center').pack(pady=5)
    barres=tk.Frame(page,bg='#edf3f7');barres.pack()
    for pct in (0,50,75,90):
     ttk.Button(barres,text=f'{pct}%',width=6,command=lambda x=pct:self.inputs[RES].set(str(x))).pack(side='left')
    tk.Label(page,text=tr('Vale para todos os tipos, mesmo sem armadura. Não muda os ícones da ficha. Reaplique ao trocar de mapa ou renascer.'),wraplength=300,bg='#edf3f7').pack(pady=5)
   else:
    tk.Label(page,text=tr('Proteção indisponível. Confira o herói no modo local.'),wraplength=300,bg='#edf3f7').pack()
  row=tk.Frame(self.box,bg=BG);row.pack(fill='x',pady=(10,0))
  tk.Label(row,text=tr('Valor'),bg=BG,fg=FG).pack(side='left')
  inputbox=tk.Entry(row,textvariable=self.bulk,width=7,justify='center',font=('Segoe UI',11,'bold'))
  inputbox.pack(side='left',padx=6)
  inputbox.bind('<Return>',lambda e:self.fill())
  ttk.Button(row,text=tr('Preencher tudo'),command=self.fill).pack(side='left',fill='x',expand=True)
  if char:
   tk.Checkbutton(row,text=tr('Base'),variable=self.basepoints,bg=BG,fg=FG,selectcolor='#294766',activebackground=BG,activeforeground=FG,command=self.explain).pack(side='right')
   self.explain()
  else:
   self.msg.config(text=tr('Os níveis ficam como estão. Resistências até 50.\nClique em Aplicar para confirmar.'))
  if weapon:self.msg.config(text=tr('Preencher tudo mantém nível, elemento e projéteis. Ajuste os extras na aba Arma.'))
  bar=tk.Frame(self.box,bg=BG);bar.pack(fill='x',pady=8)
  def add(s):
   if self.old!=item:return
   self.inputs[s].set('10');tabs.select(pages[s])
   self.msg.config(text=s+' +10')
  menu=tk.Menubutton(bar,text=tr('＋ Adicionar bônus ▾'),bg='#284662',fg=FG,padx=8,pady=6,relief='flat')
  opts=tk.Menu(menu,tearoff=0);menu.config(menu=opts);menu.pack(side='left')
  for s in fields:
   if vals[s]==0 and not char and s!=tr('Elemento'):opts.add_command(label=s,command=lambda s=s:add(s))
  if char:menu.pack_forget()
  if opts.index('end') is None:opts.add_command(label=tr('Todos os bônus já têm valor'),state='disabled')
  ttk.Button(bar,text=tr('Limpar ajustes'),command=lambda:self.draw(item)).pack(side='right')
  tk.Button(self.box,text=tr('Aplicar no jogo'),bg=GREEN,fg=BG,relief='flat',font=('Segoe UI',12,'bold'),pady=6,command=self.save).pack(fill='x')
  ttk.Button(self.box,text=tr('Desfazer última alteração'),command=lambda:self.save(True),state='normal' if key in self.undo else 'disabled').pack(fill='x',pady=(6,0))
 def explain(self):
  self.msg.config(text=(tr('Base soma bônus. Nível separado de 1 a 100.') if self.basepoints.get() else tr('Total inclui os equipamentos e respeita o mínimo de cada atributo.')))
 def fill(self):
  if not self.old:return
  value=self.bulk.get().strip()
  if not value.isdecimal() or len(value)>6:
   self.msg.config(text=tr('Digite um número inteiro de 0 a 999999.'));return
  value=int(value)
  limited={}
  char=self.old[0][1]=="hero"
  base=char and self.basepoints.get()
  for field,(_,low,high) in self.old[2].items():
   if field==RES:continue
   if field in (tr('Nível'),tr('Nível máximo'),tr('Elemento'),tr('Projéteis extras')):continue
   wanted=value+low if base else value
   target=max(low,min(high,wanted))
   if char:
    self.inputs[field].set(str(target))
    if target!=wanted:limited[field]=target
    continue
   if target!=value:limited[tr('Resistências') if field.endswith('%') else 'Bônus' if field in hero else field]=target
   self.inputs[field].set(str(target))
  if char:
   self.msg.config(text=str(value)+' • '+tr('Aplicar no jogo'))
   return
  note=' • '.join(f'{s} ≤ {v}' for s,v in limited.items())
  self.msg.config(text=str(value)+' • '+note)
 def adjust(self,s,d):
  v=self.inputs[s];_,lo,hi=self.old[2][s]
  v.set(str(max(lo,min(hi,int(v.get() or 0)+d))))
 def save(self,undo=False):
  old=self.old
  key=old[0]
  if undo:
   past,after=self.undo[key]
   check(old[3]==after,tr('O jogo mudou os valores. Confira a ficha.'))
   goal=past
  else:goal={s:int(v.get()) for s,v in self.inputs.items()}
  check(bool(self.mode.get())==(key[1]=='hero') and locate(self.h,bool(self.mode.get()))==self.p,tr('A seleção mudou.'))
  result=apply(self.h,self.p,self.ids,old,goal,restoring=undo)
  if undo:self.undo.pop(key)
  else:self.undo[key]=(old[3],result)
  self.refresh()
  if RES in goal and goal[RES]!=old[3][RES]:
   self.msg.config(text=RES+f' • {goal[RES]}%');return
  self.msg.config(text=tr('Aplicado • reabra a ficha ou reequipe o item para atualizar os números.'))

def unique():
 k.CreateMutexW.restype=c.c_void_p
 mutex=k.CreateMutexW(None,False,r'Local\Forja_DungeonDefenders')
 err=c.get_last_error()
 if not mutex:raise c.WinError(err)
 if err==183:
  u=c.windll.user32
  for _ in range(30):
   hwnd=u.FindWindowW(None,'Forja 1.0 beta 2 • 10.10.1 | Offline') or u.FindWindowW(None,'Forja 1.0 beta 2 • 10.8.0 | Offline')
   if hwnd:
    u.ShowWindow(hwnd,9)
    u.SetWindowPos(hwnd,-1,0,0,0,0,3)
    u.SetForegroundWindow(hwnd)
    break
   time.sleep(.1)
  sys.exit(0)
 return mutex
