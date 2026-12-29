from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import idiomas
import sys

def main():
    root=tk.Tk()
    root.title("Forja 1.0.0-beta.2")
    root.iconbitmap(str(Path(__file__).with_name("forja.ico")))
    root.configure(bg="#102033")
    tk.Label(root,text="FORJA   /   OFFLINE",font=("Segoe UI",18,"bold"),bg="#102033",fg="#69e5bf").pack(pady=14)
    lang=ttk.Combobox(root,state="readonly",values=["Português (Brasil)","English","Español","Français"])
    lang.current(0)
    lang.pack()
    builds=['10.10.1','10.8.0']+[f'10.{n}.x' for n in range(1,11)]+['10.x']
    profile=ttk.Combobox(root,state='readonly',width=46)
    profile.pack(pady=8)
    warnings=['Experimental • não testado','Experimental • untested','Experimental • sin probar','Expérimental • non testé']
    copymsg=['Feche o jogo. Selecione DunDefHeroes.dun. Apenas cópia do save v49. Compatibilidade não garantida.','Close the game. Select DunDefHeroes.dun. Save v49 copy only. Compatibility not guaranteed.','Cierra el juego. Elige DunDefHeroes.dun. Solo copia v49. Compatibilidad no garantizada.','Fermez le jeu. Choisissez DunDefHeroes.dun. Copie v49 uniquement. Compatibilité non garantie.']
    notice=tk.Label(root,bg="#102033",fg="white",wraplength=375,font=("Segoe UI",11))
    notice.pack(padx=22,pady=14)
    msg=["Só para partidas locais offline. Faça um backup antes de usar. Você assume o risco de perda de progresso.","Offline local games only. Back up first. You accept the risk of lost progress.","Solo partidas locales sin conexión. Haz una copia. Aceptas el riesgo de perder progreso.","Partie locale hors ligne uniquement. Sauvegardez avant utilisation. Vous acceptez le risque de perte de progression."]
    errors=["Abra o jogo local Win32, crie um herói e selecione DunDefGame.exe na pasta Win32. Confira o save e a versão.","Start local Win32 play, create a hero and select Win32/DunDefGame.exe. Check save and version.","Inicia el juego local Win32, crea un héroe y elige Win32/DunDefGame.exe. Verifica partida y versión.","Lancez le jeu local Win32, créez un héros et choisissez Win32/DunDefGame.exe. Vérifiez sauvegarde et version."]
    def update(event=None):
        i=lang.current()
        j=max(0,profile.current())
        copy=['Cópia','Copy','Copia','Copie'][i]
        profile['values']=[builds[0]+' • Win32',builds[1]+' • '+warnings[i]]+[v+' • '+copy+' • '+warnings[i] for v in builds[2:]]
        profile.current(j)
        notice.config(text=msg[i]+"\n\n"+(copymsg[i] if j>=2 else errors[i])+('\n'+['Só atributos de herói e torres','Hero and tower stats only','Solo atributos de héroe y torres','Stats du héros et des tours uniquement'][i] if j==1 else ''))
        start.config(text=["Aceito • Selecionar jogo","Accept • Select game","Acepto • Elegir juego","Accepter • Choisir le jeu"][i])
        if j>=2:start.config(text=['Aceito • Abrir save','Accept • Open save','Acepto • Abrir partida','Accepter • Ouvrir'][i])
    def choose():
        j=profile.current()
        if j and not messagebox.askokcancel('Forja',profile.get()+'\n'+notice.cget('text'),parent=root):return
        root.build=j
        filename=filedialog.askopenfilename(parent=root,filetypes=[("Save","*.dun")]) if j>=2 else filedialog.askopenfilename(parent=root,title="Win32 / DunDefGame.exe",filetypes=[("Dungeon Defenders","DunDefGame.exe")])
        if not filename:return
        idiomas.lang=lang.current()
        root.filename=filename
        root.quit()
    start=tk.Button(root,bg="#69e5bf",fg="#102033",font=("Segoe UI",11,"bold"),command=choose)
    start.pack(pady=(0,18))
    lang.bind("<<ComboboxSelected>>",update)
    profile.bind("<<ComboboxSelected>>",update)
    update()
    root.mainloop()
    if not hasattr(root,'filename'):return
    import editor as e
    h=None
    def error(t,v,b):
        messagebox.showerror("Forja",str(v) if t is ValueError and str(v) in [row[idiomas.lang] for row in idiomas.labels.values()] else (copymsg if root.build>=2 else errors)[idiomas.lang],parent=root)
    root.report_callback_exception=error
    try:
        lock=e.unique()
        if root.build>=2:
            import copia
            for child in root.winfo_children():child.destroy()
            copia.open_copy(root,Path(root.filename),builds[root.build])
            root.mainloop()
            return
        e.exe=Path(root.filename).resolve()
        e.SAVE=e.exe.parent/'DunDefHeroes.dun'
        if e.exe.name.lower()!='dundefgame.exe' or e.exe.parent.name.lower()!='win32' or not e.SAVE.is_file():raise OSError()
        h=e.connect()
        e.check(e.legacy==(root.build==1),e.tr('Versão incompatível.'))
        if not h:raise OSError()
        for child in root.winfo_children():child.destroy()
        e.Window(root,h)
        root.mainloop()
    except Exception:
        error(*sys.exc_info())
    finally:
        if h:e.k.CloseHandle(h)
if __name__=='__main__':main()
