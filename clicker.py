import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from pathlib import Path
import os, sys, json, time, threading
from pynput import keyboard, mouse

CFGDIR=Path(os.getenv("APPDATA",str(Path.home()))) / "Clicker"
CFG=CFGDIR/"settings.json"
def asset(n):
    return Path(getattr(sys,"_MEIPASS",Path(__file__).parent))/n

class App:
    def __init__(self,r):
        self.r=r; r.title("Clicker"); r.geometry("900x680"); r.minsize(780,580); r.configure(bg="#080808")
        try:r.iconbitmap(str(asset("clicker.ico")))
        except:pass
        self.k=keyboard.Controller(); self.m=mouse.Controller()
        self.data=self.load(); self.capture=None; self.capture_keys=set(); self.pressed=set()
        self.running={}; self.stop_events={}; self.recording=False; self.playing=False
        self.macro_stop_event=threading.Event(); self.macro_pause_event=threading.Event(); self.macro_pause_event.set()
        self.macro_runs=0; self.space_stars=[]
        self.events=[]; self.start_t=0; self.last_move=0
        self.vars={}; self.binds={}; self.status={}
        self.kl=keyboard.Listener(on_press=self.key_down,on_release=self.key_up); self.kl.start()
        self.ml=mouse.Listener(on_move=self.move,on_click=self.click,on_scroll=self.scroll); self.ml.start()
        self.build(); self.load_ui(); self.apply_preferences(); self.r.protocol("WM_DELETE_WINDOW",self.close)

    def load(self):
        d={"click":{"bind":"F6","button":"ЛКМ","interval":[0,0,0,100]},
           "tap":{"bind":"F7","key":"a","interval":[0,0,1,0]},
           "hold":{"bind":"F8","key":"w","interval":[0,0,5,0],"duration":[0,0,1,0]},
           "macro":{"record":"F9","stop":"F10","play":"F11","delay":[0,0,0,0],"repeat":True,"events":[]},
           "language":"Русский","theme":"Тёмная"}
        try:
            if CFG.exists():
                x=json.loads(CFG.read_text(encoding="utf-8"))
                for k,v in d.items(): x.setdefault(k,v)
                return x
        except:pass
        return d

    def save(self,notify=True):
        self.read_ui()
        CFGDIR.mkdir(parents=True,exist_ok=True)
        CFG.write_text(json.dumps(self.data,ensure_ascii=False,indent=2),encoding="utf-8")
        self.apply_preferences()
        if notify:self.msg.set("Сохранено")

    def build(self):
        self.left=tk.Frame(self.r,bg="#111",width=180); self.left.pack(side="left",fill="y"); self.left.pack_propagate(False)
        tk.Label(self.left,text="✦  CLICKER",bg="#111",fg="white",font=("Segoe UI",17,"bold")).pack(pady=28)
        self.pages={}
        for key,label in [("auto","Автокликер"),("macro","Макросы"),("settings","Настройки")]:
            tk.Button(self.left,text=label,command=lambda x=key:self.page(x),bg="#242424",fg="white",activebackground="#444",relief="flat",font=("Segoe UI",11),anchor="w",padx=20).pack(fill="x",padx=12,pady=5,ipady=9)
        self.body=tk.Frame(self.r,bg="#080808"); self.body.pack(side="left",fill="both",expand=True,padx=22,pady=18)
        self.build_space_header()
        self.auto=self.newpage("auto","Автокликер","Настрой функции и сохрани параметры. Запуск — назначенным биндом.")
        self.macro=self.newpage("macro","Макросы","Запись мыши и клавиатуры с последующим воспроизведением.")
        self.settings=self.newpage("settings","Settings","Настройки приложения.")
        self.build_auto(); self.build_macro(); self.build_settings(); self.page("auto")

    def build_space_header(self):
        self.space=tk.Canvas(self.body,height=62,bg="#080d20",highlightthickness=1,highlightbackground="#26345b")
        self.space.pack(fill="x",pady=(0,12))
        self.space.create_text(18,30,anchor="w",text="✦  ORBITAL CONTROL",fill="#dce8ff",font=("Segoe UI",15,"bold"),tags="brand")
        self.space_stars=[]
        import random
        for _ in range(46):
            x=random.randint(5,850); y=random.randint(4,58); r=random.choice([1,1,1,2])
            item=self.space.create_oval(x-r,y-r,x+r,y+r,fill=random.choice(["#8298d8","#d9e5ff","#6378b8"]),outline="")
            self.space_stars.append((item,x,y,r,random.choice([1,2,3])))
        self.space.create_oval(760,-32,835,43,fill="#293d70",outline="#627cb9",width=2,tags="planet")
        self.space.create_oval(778,-14,853,61,outline="#a6b8e8",width=2,tags="planet")
        self.space.after(90,self.animate_space)

    def animate_space(self):
        if not self.r.winfo_exists(): return
        w=max(300,self.space.winfo_width())
        updated=[]
        for item,x,y,r,speed in self.space_stars:
            x+=speed
            if x>w+3: x=-3
            self.space.coords(item,x-r,y-r,x+r,y+r)
            self.space.itemconfigure(item,fill="#ffffff" if int(time.time()*3+item)%5==0 else "#8298d8")
            updated.append((item,x,y,r,speed))
        self.space_stars=updated
        self.space.after(90,self.animate_space)

    def newpage(self,k,title,sub):
        f=tk.Frame(self.body,bg="#080808"); self.pages[k]=f
        tk.Label(f,text=title,bg="#080808",fg="white",font=("Segoe UI",22,"bold")).pack(anchor="w")
        tk.Label(f,text=sub,bg="#080808",fg="#999",font=("Segoe UI",10)).pack(anchor="w",pady=(4,16))
        return f

    def page(self,k):
        for p in self.pages.values():p.pack_forget()
        self.pages[k].pack(fill="both",expand=True)

    def section(self,p,title):
        f=tk.Frame(p,bg="#151515",highlightbackground="#333",highlightthickness=1); f.pack(fill="x",pady=7)
        tk.Label(f,text=title,bg="#151515",fg="white",font=("Segoe UI",12,"bold")).pack(anchor="w",padx=13,pady=(9,5))
        b=tk.Frame(f,bg="#151515"); b.pack(fill="x",padx=13,pady=(0,10)); return b

    def entry(self,p,v,w=7):
        tk.Entry(p,textvariable=v,width=w,bg="#080808",fg="white",insertbackground="white",relief="flat",highlightthickness=1,highlightbackground="#444").pack(side="left",ipady=5,padx=2)

    def times(self,p,vals):
        row=tk.Frame(p,bg="#151515"); row.pack(anchor="w",pady=3); out=[]
        for n,u in zip(vals,["ч","мин","сек","мс"]):
            v=tk.StringVar(value=str(n)); out.append(v); self.entry(row,v,6)
            tk.Label(row,text=u,bg="#151515",fg="#aaa").pack(side="left",padx=(1,8))
        return out

    def bindrow(self,p,id,label):
        row=tk.Frame(p,bg="#151515"); row.pack(fill="x",pady=6)
        tk.Label(row,text=label,bg="#151515",fg="#ddd").pack(side="left")
        v=tk.StringVar(); self.binds[id]=v
        tk.Button(row,textvariable=v,command=lambda x=id:self.capture_bind(x),bg="#292929",fg="white",relief="flat",width=12).pack(side="left",padx=8)
        tk.Button(row,text="Снять бинд",command=lambda x=id:self.clear_bind(x),bg="#292929",fg="white",relief="flat").pack(side="left")

    def build_auto(self):
        p=self.auto
        b=self.section(p,"Автокликер мыши")
        self.button=tk.StringVar(value="ЛКМ")
        tk.Label(b,text="Кнопка мыши",bg="#151515",fg="#ddd").pack(side="left")
        self.button_combo=ttk.Combobox(b,textvariable=self.button,values=["ЛКМ","ПКМ"],width=8,state="readonly")
        self.button_combo.pack(side="left")
        tk.Label(b,text="Интервал (ч / мин / сек / мс)",bg="#151515",fg="#aaa").pack(anchor="w",pady=(8,0))
        self.vars["click"]={"interval":self.times(b,[0,0,0,100]),"button":self.button}
        self.bindrow(b,"click","Бинд запуска"); self.statrow(b,"click")
        b=self.section(p,"Автонажатие клавиши")
        self.tapkey=tk.StringVar(value="a"); tk.Label(b,text="Клавиша",bg="#151515",fg="#ddd").pack(side="left"); self.entry(b,self.tapkey,10)
        tk.Label(b,text="Интервал (ч / мин / сек / мс)",bg="#151515",fg="#aaa").pack(anchor="w",pady=(8,0))
        self.vars["tap"]={"key":self.tapkey,"interval":self.times(b,[0,0,1,0])}
        self.bindrow(b,"tap","Бинд запуска"); self.statrow(b,"tap")
        b=self.section(p,"Периодическое зажатие")
        self.holdkey=tk.StringVar(value="w"); tk.Label(b,text="Клавиша",bg="#151515",fg="#ddd").pack(side="left"); self.entry(b,self.holdkey,10)
        tk.Label(b,text="Повторять каждые (ч / мин / сек / мс)",bg="#151515",fg="#aaa").pack(anchor="w",pady=(8,0))
        iv=self.times(b,[0,0,5,0])
        tk.Label(b,text="Длительность зажатия (ч / мин / сек / мс)",bg="#151515",fg="#aaa").pack(anchor="w",pady=(6,0))
        du=self.times(b,[0,0,1,0])
        self.vars["hold"]={"key":self.holdkey,"interval":iv,"duration":du}
        self.bindrow(b,"hold","Бинд запуска"); self.statrow(b,"hold")
        row=tk.Frame(p,bg="#080808"); row.pack(fill="x",pady=10)
        self.msg=tk.StringVar(value="")
        tk.Label(row,textvariable=self.msg,bg="#080808",fg="#aaa").pack(side="left")
        tk.Button(row,text="Сохранить",command=self.save,bg="white",fg="black",relief="flat",font=("Segoe UI",10,"bold"),padx=22,pady=8).pack(side="right")

    def statrow(self,p,id):
        v=tk.StringVar(value="● Выключено"); self.status[id]=v
        tk.Label(p,textvariable=v,bg="#151515",fg="#aaa").pack(anchor="w",pady=(4,0))

    def build_macro(self):
        p=self.macro; b=self.section(p,"Управление макросом")
        tk.Label(b,text="Запись фиксирует перемещение мыши, клики, прокрутку и нажатия клавиш. Назначь отдельные бинды.",bg="#151515",fg="#bbb",wraplength=620,justify="left").pack(anchor="w",pady=4)
        self.bindrow(b,"record","Начать запись"); self.bindrow(b,"stop","Остановить запись"); self.bindrow(b,"play","Воспроизвести")
        b=self.section(p,"Повторение")
        self.repeat=tk.BooleanVar(value=True)
        tk.Checkbutton(b,text="Повторять макрос циклически",variable=self.repeat,bg="#151515",fg="white",selectcolor="#080808",activebackground="#151515").pack(anchor="w")
        tk.Label(b,text="Пауза между повторами (ч / мин / сек / мс)",bg="#151515",fg="#aaa").pack(anchor="w",pady=(8,0))
        self.vars["macro"]={"delay":self.times(b,[0,0,0,0])}
        controls=tk.Frame(p,bg="#080808"); controls.pack(fill="x",pady=(7,5))
        self.mstat=tk.StringVar(value="Запись не выполняется")
        tk.Label(controls,textvariable=self.mstat,bg="#080808",fg="#ddd").pack(side="left")
        actionrow=tk.Frame(p,bg="#080808"); actionrow.pack(fill="x",pady=4)
        tk.Button(actionrow,text="Остановить воспроизведение",command=self.stop_macro,bg="#8b2020",fg="white",relief="flat",padx=14,pady=8).pack(side="left")
        self.pause_btn=tk.Button(actionrow,text="Пауза",command=self.toggle_macro_pause,bg="#34456b",fg="white",relief="flat",padx=14,pady=8)
        self.pause_btn.pack(side="left",padx=6)
        self.stop_bind_btn=tk.Button(actionrow,text="Стоп-бинд: F10",command=lambda:self.capture_bind("stop"),bg="#292929",fg="white",relief="flat",padx=12,pady=8)
        self.stop_bind_btn.pack(side="left",padx=5)
        tk.Button(actionrow,text="Сохранить макрос",command=self.save_macro,bg="white",fg="black",relief="flat",padx=14,pady=8).pack(side="right")
        editrow=tk.Frame(p,bg="#080808"); editrow.pack(fill="x",pady=5)
        tk.Button(editrow,text="Импорт",command=self.import_macro,bg="#292929",fg="white",relief="flat",padx=12,pady=6).pack(side="left")
        tk.Button(editrow,text="Экспорт",command=self.export_macro,bg="#292929",fg="white",relief="flat",padx=12,pady=6).pack(side="left",padx=6)
        tk.Button(editrow,text="Удалить выбранное действие",command=self.delete_macro_event,bg="#292929",fg="white",relief="flat",padx=12,pady=6).pack(side="left")
        self.count=tk.Label(p,text="Событий: 0",bg="#080808",fg="#888"); self.count.pack(anchor="w",pady=(4,2))
        self.event_list=tk.Listbox(p,height=7,bg="#10182b",fg="#dce8ff",selectbackground="#435b91",relief="flat",highlightthickness=1,highlightbackground="#34456b")
        self.event_list.pack(fill="both",expand=True,pady=(0,6))

    def build_settings(self):
        b=self.section(self.settings,"Language")
        self.language=tk.StringVar()
        self.language_combo=ttk.Combobox(b,textvariable=self.language,values=["Русский","English"],state="readonly",width=14)
        self.language_combo.pack(side="left")
        tk.Button(b,text="Сохранить язык",command=self.save, bg="#292929",fg="white",relief="flat",padx=12,pady=6).pack(side="left",padx=8)
        b=self.section(self.settings,"Theme")
        self.theme=tk.StringVar()
        self.theme_combo=ttk.Combobox(b,textvariable=self.theme,values=["Тёмная","Светлая"],state="readonly",width=14)
        self.theme_combo.pack(side="left")
        tk.Button(b,text="Сохранить тему",command=self.save, bg="#292929",fg="white",relief="flat",padx=12,pady=6).pack(side="left",padx=8)
        tk.Label(self.settings,text="Настройки хранятся локально: %APPDATA%\\Clicker",bg="#080808",fg="#888").pack(anchor="w",pady=12)

    def load_ui(self):
        for id,fields in self.vars.items():
            cfg=self.data.get(id,{})
            for k,v in fields.items():
                if isinstance(v,list):
                    for a,n in zip(v,cfg.get(k,[0,0,0,0])):a.set(str(n))
                elif k=="button":v.set(cfg.get(k,"ЛКМ"))
                else:v.set(str(cfg.get(k,"")))
        for id,v in self.binds.items():
            v.set(self.data["macro"].get(id,"") if id in ("record","stop","play") else self.data.get(id,{}).get("bind",""))
        self.repeat.set(self.data["macro"].get("repeat",True)); self.language.set(self.data.get("language","Русский")); self.theme.set(self.data.get("theme","Тёмная"))
        self.events=self.data["macro"].get("events",[]); self.update_count()
        if hasattr(self,"stop_bind_btn"): self.stop_bind_btn.configure(text=("Stop hotkey: " if self.data.get("language")=="English" else "Стоп-бинд: ")+self.binds["stop"].get())

    def read_ui(self):
        for id,fields in self.vars.items():
            cfg=self.data.setdefault(id,{})
            for k,v in fields.items():
                cfg[k]=[int(max(0,int(x.get() or 0))) for x in v] if isinstance(v,list) else v.get()
        for id,v in self.binds.items():
            if id in ("record","stop","play"):self.data["macro"][id]=v.get()
            else:self.data[id]["bind"]=v.get()
        self.data["macro"]["repeat"]=self.repeat.get()
        self.data["language"]=self.language.get(); self.data["theme"]=self.theme.get()

    def capture_bind(self,id):
        self.capture=id; self.capture_keys=set(); self.binds[id].set("Нажми сочетание")
        if id=="stop" and hasattr(self,"stop_bind_btn"): self.stop_bind_btn.configure(text="Нажми сочетание")
    def clear_bind(self,id):
        self.binds[id].set(""); self.save(False); self.msg.set("Бинд снят")
    def keyname(self,k):return k.char.upper() if isinstance(k,keyboard.KeyCode) and k.char else str(k).replace("Key.","").upper()
    def key_down(self,k):
        n=self.keyname(k)
        self.pressed.add(n)
        if self.capture:
            self.capture_keys.add(n)
            return
        norm=lambda x: {"CTRL_L":"CTRL","CTRL_R":"CTRL","SHIFT_L":"SHIFT","SHIFT_R":"SHIFT","ALT_L":"ALT","ALT_R":"ALT"}.get(x,x)
        combo="+".join(sorted({norm(x) for x in self.pressed}))
        for id,v in self.binds.items():
            if v.get() and v.get().upper() in (n,combo):
                self.r.after(0,lambda x=id:self.bound(x))
        if self.recording:self.add("kd",{"key":n})
    def key_up(self,k):
        n=self.keyname(k)
        if self.capture and n in self.capture_keys:
            # Finalize after the non-modifier key is released; modifiers are included.
            mods={"CTRL","CTRL_L","CTRL_R","SHIFT","SHIFT_L","SHIFT_R","ALT","ALT_L","ALT_R"}
            chosen=set(self.capture_keys)
            chosen={x for x in chosen if x not in {"CTRL_L","CTRL_R","SHIFT_L","SHIFT_R","ALT_L","ALT_R"}}
            x=self.capture
            self.capture=None; self.capture_keys=set()
            value="+".join(sorted(chosen))
            self.r.after(0,lambda:self.binds[x].set(value))
            if x=="stop": self.r.after(0,lambda:self.stop_bind_btn.configure(text=("Stop hotkey: " if self.data.get("language")=="English" else "Стоп-бинд: ")+value))
        self.pressed.discard(n)
        if self.recording:self.add("ku",{"key":n})
    def bound(self,id):
        if id=="record":
            self.start_record()
        elif id=="stop":
            if self.playing:
                self.stop_macro()
            elif self.recording:
                self.stop_record()
        elif id=="play":
            self.play_macro()
        else:
            self.toggle(id)
    def keyobj(self,s):
        names={"SPACE":keyboard.Key.space,"ENTER":keyboard.Key.enter,"TAB":keyboard.Key.tab,"SHIFT":keyboard.Key.shift,"CTRL":keyboard.Key.ctrl,"ALT":keyboard.Key.alt,"ESC":keyboard.Key.esc,"UP":keyboard.Key.up,"DOWN":keyboard.Key.down,"LEFT":keyboard.Key.left,"RIGHT":keyboard.Key.right}
        if s.upper() in names:return names[s.upper()]
        if len(s)==1:return s.lower()
        raise ValueError("Клавиша: один символ или space/enter/tab/shift/ctrl/alt/esc/up/down/left/right.")
    def ms(self,v):
        h,m,s,ms=[max(0,int(x.get())) for x in v]; return ((h*60+m)*60+s)*1000+ms
    def toggle(self,id):
        if self.running.get(id):self.stop_action(id)
        else:self.start_action(id)
    def start_action(self,id):
        try:
            self.save(False)
            if id=="click":
                interval=self.ms(self.vars[id]["interval"])/1000; btn=mouse.Button.left if self.button.get()=="ЛКМ" else mouse.Button.right
                fn=lambda e:self.click_loop(e,interval,btn)
            elif id=="tap":
                interval=self.ms(self.vars[id]["interval"])/1000; key=self.keyobj(self.tapkey.get())
                fn=lambda e:self.tap_loop(e,interval,key)
            else:
                interval=self.ms(self.vars[id]["interval"])/1000; duration=self.ms(self.vars[id]["duration"])/1000; key=self.keyobj(self.holdkey.get())
                if not interval or not duration or duration>interval:raise ValueError("Длительность должна быть больше 0 и не превышать интервал.")
                fn=lambda e:self.hold_loop(e,interval,duration,key)
            e=threading.Event(); self.stop_events[id]=e; self.running[id]=True; self.status[id].set("● Включено")
            threading.Thread(target=fn,args=(e,),daemon=True).start()
        except Exception as ex:messagebox.showerror("Clicker",str(ex))
    def stop_action(self,id):
        if id in self.stop_events:self.stop_events[id].set()
        self.running[id]=False; self.status[id].set("● Выключено")
    def click_loop(self,e,i,b):
        while not e.is_set():
            self.m.click(b)
            if e.wait(i): break
        self.r.after(0,lambda:self.stop_action("click"))
    def tap_loop(self,e,i,k):
        while not e.is_set():
            self.k.press(k); self.k.release(k)
            if e.wait(i):break
        self.r.after(0,lambda:self.stop_action("tap"))
    def hold_loop(self,e,i,d,k):
        while not e.is_set():
            self.k.press(k)
            if e.wait(d):self.k.release(k);break
            self.k.release(k)
            if e.wait(max(0,i-d)):break
        self.r.after(0,lambda:self.stop_action("hold"))

    def add(self,kind,data):self.events.append({"t":time.perf_counter()-self.start_t,"kind":kind,"data":data})
    def move(self,x,y):
        if self.recording and time.perf_counter()-self.last_move>.035:
            self.last_move=time.perf_counter(); self.add("move",{"x":x,"y":y})
    def click(self,x,y,b,down):
        if self.recording:self.add("md" if down else "mu",{"x":x,"y":y,"b":str(b).split(".")[-1]})
    def scroll(self,x,y,dx,dy):
        if self.recording:self.add("scroll",{"x":x,"y":y,"dx":dx,"dy":dy})
    def start_record(self):
        self.events=[]; self.start_t=time.perf_counter(); self.recording=True
        self.record_screen=(self.r.winfo_screenwidth(),self.r.winfo_screenheight())
        self.mstat.set("● ИДЁТ ЗАПИСЬ"); self.update_count()
    def stop_record(self):
        self.recording=False; self.mstat.set("Запись остановлена"); self.save_macro()
    def save_macro(self):
        self.save(False); self.data["macro"]["events"]=self.events
        if hasattr(self,"record_screen"): self.data["macro"]["screen"]=list(self.record_screen)
        CFGDIR.mkdir(parents=True,exist_ok=True); CFG.write_text(json.dumps(self.data,ensure_ascii=False,indent=2),encoding="utf-8")
        self.update_count(); self.msg.set("Макрос сохранён")
    def clear_macro(self):
        self.events=[]; self.save_macro(); self.mstat.set("Макрос очищен")
    def update_count(self):
        self.count.config(text=f"Событий: {len(self.events)}")
        if hasattr(self,"event_list"):
            self.event_list.delete(0,"end")
            for i,e in enumerate(self.events):
                d=e.get("data",{}); kind=e.get("kind","?")
                desc={"move":"Движение мыши","md":"Нажатие мыши","mu":"Отпускание мыши","scroll":"Прокрутка","kd":"Нажатие клавиши","ku":"Отпускание клавиши"}.get(kind,kind)
                detail=d.get("key",d.get("b",""))
                self.event_list.insert("end",f"{i+1:04d}  {e.get('t',0):7.2f} сек   {desc} {detail}")

    def delete_macro_event(self):
        selected=self.event_list.curselection()
        if not selected:return
        del self.events[selected[0]]
        # Rebuild relative timestamps so remaining events keep their original spacing.
        self.save_macro(); self.update_count()

    def export_macro(self):
        path=filedialog.asksaveasfilename(defaultextension=".json",filetypes=[("Clicker macro","*.json")],initialfile="macro.json")
        if not path:return
        Path(path).write_text(json.dumps({"format":"clicker-macro-v1","events":self.events,"screen":getattr(self,"record_screen",[self.r.winfo_screenwidth(),self.r.winfo_screenheight()])},ensure_ascii=False,indent=2),encoding="utf-8")
        self.mstat.set("Макрос экспортирован")

    def import_macro(self):
        path=filedialog.askopenfilename(filetypes=[("Clicker macro","*.json")])
        if not path:return
        try:
            obj=json.loads(Path(path).read_text(encoding="utf-8"))
            events=obj.get("events") if isinstance(obj,dict) else None
            if not isinstance(events,list):raise ValueError("В файле нет списка действий макроса.")
            for e in events:
                if not isinstance(e,dict) or not isinstance(e.get("data"),dict) or "kind" not in e or "t" not in e:raise ValueError("Файл макроса имеет неверный формат.")
            self.events=events
            self.record_screen=obj.get("screen",[self.r.winfo_screenwidth(),self.r.winfo_screenheight()])
            self.save_macro(); self.mstat.set("Макрос импортирован")
        except Exception as ex:messagebox.showerror("Clicker",str(ex))

    def toggle_macro_pause(self):
        if not self.playing:return
        if self.macro_pause_event.is_set():
            self.macro_pause_event.clear()
            self.pause_btn.configure(text="Продолжить" if self.data.get("language")!="English" else "Resume")
            self.mstat.set("Макрос на паузе")
        else:
            self.macro_pause_event.set()
            self.pause_btn.configure(text="Пауза" if self.data.get("language")!="English" else "Pause")
            self.mstat.set("Воспроизведение продолжается")

    def wait_macro(self,seconds,stop_event):
        end=time.perf_counter()+max(0,seconds)
        while not stop_event.is_set():
            if not self.macro_pause_event.wait(0.05):continue
            remaining=end-time.perf_counter()
            if remaining<=0:return True
            if stop_event.wait(min(0.05,remaining)):return False
        return False
    def play_macro(self):
        if self.recording:
            self.stop_record()
            return
        if self.playing or not self.events:
            return
        self.save(False)
        self.macro_stop_event.clear(); self.macro_pause_event.set(); self.macro_runs=0
        self.pause_btn.configure(text="Пауза" if self.data.get("language")!="English" else "Pause")
        self.playing=True
        delay=self.ms(self.vars["macro"]["delay"])/1000
        repeat=self.repeat.get()
        self.mstat.set("Воспроизведение запущено — остановка кнопкой или биндом")
        threading.Thread(
            target=self.play_worker,
            args=(list(self.events),delay,repeat,self.macro_stop_event),
            daemon=True
        ).start()

    def stop_macro(self):
        if self.playing:
            self.macro_stop_event.set()
            self.mstat.set("Остановка макроса…")
        elif self.recording:
            self.stop_record()
        else:
            self.mstat.set("Макрос не запущен")

    def play_worker(self,events,delay,repeat,stop_event):
        held_keys=set()
        held_buttons=set()
        stopped=False
        try:
            old=self.data.get("macro",{}).get(
                "screen",
                [self.r.winfo_screenwidth(),self.r.winfo_screenheight()]
            )
            sx=self.r.winfo_screenwidth()/max(1,old[0])
            sy=self.r.winfo_screenheight()/max(1,old[1])

            while not stop_event.is_set():
                start=time.perf_counter()
                for e in events:
                    remaining=start+e["t"]-time.perf_counter()
                    if not self.wait_macro(remaining,stop_event):
                        stopped=True
                        break
                    if stop_event.is_set():
                        stopped=True
                        break

                    d=e["data"]
                    kind=e["kind"]
                    if kind=="move":
                        self.m.position=(int(d["x"]*sx),int(d["y"]*sy))
                    elif kind in ("md","mu"):
                        self.m.position=(int(d["x"]*sx),int(d["y"]*sy))
                        b=getattr(mouse.Button,d["b"],mouse.Button.left)
                        if kind=="md":
                            self.m.press(b)
                            held_buttons.add(b)
                        else:
                            self.m.release(b)
                            held_buttons.discard(b)
                    elif kind=="scroll":
                        self.m.position=(int(d["x"]*sx),int(d["y"]*sy))
                        self.m.scroll(d["dx"],d["dy"])
                    elif kind in ("kd","ku"):
                        key=self.keyobj(d["key"])
                        if kind=="kd":
                            self.k.press(key)
                            held_keys.add(key)
                        else:
                            self.k.release(key)
                            held_keys.discard(key)

                self.macro_runs+=1
                self.r.after(0,lambda n=self.macro_runs:self.mstat.set(f"Повторений выполнено: {n}"))
                if stopped or stop_event.is_set() or not repeat:
                    break
                if not self.wait_macro(delay,stop_event):
                    stopped=True
                    break
        except Exception as ex:
            self.r.after(0,lambda err=str(ex):self.mstat.set("Ошибка макроса: "+err))
        finally:
            for key in list(held_keys):
                try:self.k.release(key)
                except:pass
            for button in list(held_buttons):
                try:self.m.release(button)
                except:pass
            self.playing=False
            self.macro_pause_event.set()
            self.r.after(0,lambda:self.pause_btn.configure(text="Пауза" if self.data.get("language")!="English" else "Pause"))
            label="Макрос остановлен" if stop_event.is_set() else "Воспроизведение завершено"
            self.r.after(0,lambda text=label:self.mstat.set(text))

    def apply_preferences(self):
        # Apply a complete light/dark palette to every Tk widget.
        light = self.data.get("theme","Тёмная") == "Светлая"
        bg, panel, fg, muted, entrybg = ("#f2f2f2","#ffffff","#111111","#555555","#ffffff") if light else ("#080808","#151515","#ffffff","#aaaaaa","#080808")
        self.r.configure(bg=bg)
        def walk(w):
            try:
                cls=w.winfo_class()
                if cls in ("Frame","Labelframe"): w.configure(bg=bg if w.master==self.body or w.master==self.r else panel)
                elif cls in ("Label",): 
                    old=w.cget("bg")
                    w.configure(bg=panel if old in ("#151515","#111") else bg,
                                fg=muted if w.cget("fg") in ("#999","#aaa","#888") else fg)
                elif cls in ("Button",):
                    w.configure(bg=("#dddddd" if light else "#292929") if w.cget("bg")!="#080808" else bg,
                                fg=("#111111" if light else "#ffffff"))
                elif cls=="Entry":
                    w.configure(bg=entrybg,fg=fg,insertbackground=fg,highlightbackground=("#aaa" if light else "#444"))
                elif cls=="Checkbutton":
                    w.configure(bg=panel,fg=fg,selectcolor=entrybg,activebackground=panel)
            except: pass
            for c in w.winfo_children(): walk(c)
        walk(self.r)
        style=ttk.Style()
        style.configure("TCombobox",fieldbackground=entrybg,background=panel,foreground=fg)
        style.map("TCombobox",fieldbackground=[("readonly",entrybg)],foreground=[("readonly",fg)])
        # Translate all visible Russian labels when English is selected.
        en=self.data.get("language")=="English"
        if hasattr(self,"button_combo"):
            self.button_combo.configure(values=["Left","Right"] if en else ["ЛКМ","ПКМ"])
        if hasattr(self,"theme_combo"):
            self.theme_combo.configure(values=["Dark","Light"] if en else ["Тёмная","Светлая"])
        translations={
          "Автокликер":"Auto Clicker","Макросы":"Macros","Настройки приложения.":"Application settings.",
          "Настрой функции и сохрани параметры. Запуск — назначенным биндом.":"Configure actions and save. Start them with the assigned hotkey.",
          "Запись мыши и клавиатуры с последующим воспроизведением.":"Record mouse and keyboard actions, then replay them.",
          "Настройки приложения.":"Application settings.","Автокликер мыши":"Mouse auto-clicker",
          "Кнопка мыши":"Mouse button","ЛКМ":"Left","ПКМ":"Right","Бинд запуска":"Start hotkey",
          "Автонажатие клавиши":"Auto key press","Клавиша":"Key","Периодическое зажатие":"Repeated key hold",
          "Повторять каждые (ч / мин / сек / мс)":"Repeat every (h / min / sec / ms)",
          "Длительность зажатия (ч / мин / сек / мс)":"Hold duration (h / min / sec / ms)",
          "Интервал (ч / мин / сек / мс)":"Interval (h / min / sec / ms)",
          "Сохранить":"Save","Сохранено":"Saved","Снять бинд":"Clear hotkey","Сохранить макрос":"Save macro",
          "Очистить":"Clear","Управление макросом":"Macro controls",
          "Запись фиксирует перемещение мыши, клики, прокрутку и нажатия клавиш. Назначь отдельные бинды.":"Recording captures mouse movement, clicks, scrolling and key presses. Assign separate hotkeys.",
          "Начать запись":"Start recording","Остановить запись":"Stop recording","Воспроизвести":"Play",
          "Повторение":"Repeat","Повторять макрос циклически":"Loop macro","Пауза между повторами (ч / мин / сек / мс)":"Delay between loops (h / min / sec / ms)",
          "Запись не выполняется":"Not recording","Событий: ":"Events: ","Language":"Language","Theme":"Theme",
          "Сохранить язык":"Save language","Сохранить тему":"Save theme","Тёмная":"Dark","Светлая":"Light",
          "Бинд снят":"Hotkey cleared","● Выключено":"● Off","● Включено":"● On",
          "Нажми сочетание":"Press shortcut","Нажми клавишу":"Press key",
          "Настройки":"Settings","Пауза":"Pause","Продолжить":"Resume","Импорт":"Import","Экспорт":"Export",
          "Удалить выбранное действие":"Delete selected action","Остановить воспроизведение":"Stop playback",
          "Событий: 0":"Events: 0"
        }
        def translate(w):
            try:
                if w.winfo_class() in ("Label","Button","Checkbutton"):
                    t=str(w.cget("text"))
                    if en:
                        for ru,eng in translations.items():
                            if t==ru: w.configure(text=eng); break
                    else:
                        reverse={v:k for k,v in translations.items()}
                        if t in reverse:w.configure(text=reverse[t])
                if w.winfo_class()=="TCombobox" and w==getattr(self,"theme_combo",None):
                    w.configure(values=["Dark","Light"] if en else ["Тёмная","Светлая"])
            except: pass
            for c in w.winfo_children():translate(c)
        translate(self.r)
        if hasattr(self,"stop_bind_btn"):
            self.stop_bind_btn.configure(text=("Stop hotkey: " if en else "Стоп-бинд: ")+self.binds["stop"].get())
        if en:
            self.button.set({"ЛКМ":"Left","ПКМ":"Right"}.get(self.button.get(),self.button.get()))
            if self.theme.get()=="Тёмная": self.theme.set("Dark")
            elif self.theme.get()=="Светлая": self.theme.set("Light")
        else:
            self.button.set({"Left":"ЛКМ","Right":"ПКМ"}.get(self.button.get(),self.button.get()))
            if self.theme.get()=="Dark": self.theme.set("Тёмная")
            elif self.theme.get()=="Light": self.theme.set("Светлая")

    def close(self):
        for id in list(self.running):self.stop_action(id)
        self.macro_stop_event.set()
        self.recording=False
        try:self.kl.stop();self.ml.stop()
        except:pass
        self.r.destroy()

if __name__=="__main__":
    root=tk.Tk(); app=App(root); root.mainloop()
