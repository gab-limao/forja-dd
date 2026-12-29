from pathlib import Path
import struct, zlib
import tkinter as tk
from tkinter import ttk, messagebox
from idiomas import lang, tr
import editor as e

def text(*choices):
    return choices[lang]

def records(data):
    for name,x in e.items(data):
        level,cap=(struct.unpack_from('<i',data,x+j)[0] for j in (-126,-76))
        values=[v-127 for v in struct.unpack_from('<10i',data,x-232)]
        if 1<=level<=cap<=999 and all(-10000<=v<=10000 for v in values) and any(data[x-92:x-84]):
            yield name,x,level,cap,values

def export(raw,x,values):
    data=e.decode(raw)
    matches=[row for row in records(data) if row[1]==x]
    e.check(len(matches)==1 and len(values)==10)
    previous=matches[0][4]
    e.check(values!=previous,tr('Escolha um valor diferente.'))
    for j,v in enumerate(values):
        if v!=previous[j]:
            e.check(-100<=v<=999)
            struct.pack_into('<i',data,x-232+j*4,v+127)
    parts=[data[i:i+131072] for i in range(0,len(data),131072)]
    packed=[zlib.compress(part) for part in parts]
    body=raw[20:28]+struct.pack('<II',sum(map(len,packed)),len(data))
    body+=b''.join(struct.pack('<II',len(a),len(b)) for a,b in zip(packed,parts))+b''.join(packed)
    result=raw[:12]+struct.pack('<II',len(body),e.crc(body))+body
    e.check(e.decode(result)==data)
    return result

def open_copy(root,source,version):
    e.check(not e.running())
    e.check(source.stat().st_size<=17000000)
    raw=source.read_bytes()
    rows=list(records(e.decode(raw)))
    e.check(rows)
    root.title('Forja • '+version+' • Experimental')
    frame=ttk.Frame(root,padding=18)
    frame.pack()
    ttk.Label(frame,text=text('Cópia do save • não testado','Save copy • untested','Copia • sin probar','Copie • non testée')).pack()
    selector=ttk.Combobox(frame,state='readonly',width=44,values=[f'{i+1}. {n}  ({lv}/{cap})' for i,(n,x,lv,cap,v) in enumerate(rows)])
    selector.pack(pady=10)
    selector.current(0)
    grid=ttk.Frame(frame)
    grid.pack()
    fields=[]
    for i,key in enumerate(e.hero):
        ttk.Label(grid,text=key,width=22).grid(row=i,column=0)
        val=tk.StringVar()
        fields.append(val)
        ttk.Spinbox(grid,textvariable=val,from_=-100,to=999,width=9).grid(row=i,column=1,pady=3)
    def load(event=None):
        for target,v in zip(fields,rows[selector.current()][4]):target.set(str(v))
    selector.bind('<<ComboboxSelected>>',load)
    load()
    def save():
        e.check(not e.running() and source.read_bytes()==raw)
        result=export(raw,rows[selector.current()][1],[int(v.get()) for v in fields])
        folder=e.BACK.parent/'Exports'
        folder.mkdir(parents=True,exist_ok=True)
        dest=folder/e.datetime.datetime.now().strftime('Forja-%Y%m%d-%H%M%S-%f.dun')
        with dest.open('xb') as out:out.write(result)
        e.check(dest.read_bytes()==result)
        messagebox.showinfo('Forja',r'%LOCALAPPDATA%\ForjaDD\Exports'+chr(10)+dest.name,parent=root)
    ttk.Label(frame,text=text('Um item por cópia','One item per copy','Un objeto por copia','Un objet par copie')+'  •  −100 … 999').pack(pady=7)
    ttk.Button(frame,text=text('Exportar cópia','Export copy','Exportar copia','Exporter la copie'),command=save).pack(fill='x')
