import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import json, os, re, sys, subprocess, shutil, time, shlex, threading, queue
from html import unescape
from pathlib import Path
import xml.etree.ElementTree as ET
PKG='com.samsung.android.app.notes'
HOME=Path(sys.executable if getattr(sys,'frozen',False) else __file__).resolve().parent

# Match only known tags. Unknown angle-bracket text stays in the source slices.
_TAG = re.compile(
    r"""<(/?)(text|paragraph|div|p|li|ul|ol|bullet|checkbox|span|b|i|u|s|strong|em|font|a|br|img|input)"""
    r"""((?:\s+[\w:.-]+(?:\s*=\s*(?:"[^"<>]*"|'[^'<>]*'|[^\s"'=<>`]+?))?)*)\s*(/?)>""",
    re.I,
)
_ATTR = re.compile(r"""([\w:.-]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s]+)))?""")
_ENTITY = re.compile(r'&(?:#[0-9]{1,7}|#[xX][0-9a-fA-F]{1,6}|[a-zA-Z][a-zA-Z0-9]+);')
_BLOCKS = {'text', 'paragraph', 'p', 'div', 'li', 'ul', 'ol', 'bullet', 'checkbox'}


def attributes(raw):
    return {key.lower(): unescape(a or b or c)
            for key, a, b, c in _ATTR.findall(raw)}


def plain_note_text(value):
    value = value.replace('\r\n', '\n').replace('\r', '\n')
    # Only interpret paired formatting and explicit standalone elements.
    # An unmatched <b in a comparison must never swallow the rest of the line.
    matches = list(_TAG.finditer(value))
    pending, valid = {}, set()
    for i, match in enumerate(matches):
        end, name, raw, single = match.groups()
        name = name.lower()
        if end:
            if pending.get(name):
                valid.update((pending[name].pop(), i))
        elif name == 'input':
            if attributes(raw).get('type', '').lower() == 'checkbox':
                valid.add(i)
        elif name in ('br', 'img') or (single and name in _BLOCKS):
            valid.add(i)
        elif not single:
            pending.setdefault(name, []).append(i)
    if not valid:
        return value

    lines = ['']
    boundary = False
    marker = False

    def append(text):
        nonlocal boundary, marker
        if not text:
            return
        if boundary and lines[-1] and not text.startswith('\n'):
            lines.append('')
        boundary = marker = False
        chunks = text.split('\n')
        lines[-1] += chunks[0]
        lines.extend(chunks[1:])

    offset = 0
    previous_open = None
    for i, match in enumerate(matches):
        if i not in valid:
            continue
        chunk = value[offset:match.start()]
        if not (boundary and '\n' in chunk and not chunk.strip()):
            append(_ENTITY.sub(lambda m: unescape(m[0]), chunk))
        offset = match.end()
        end, name, raw, single = match.groups()
        name = name.lower()
        empty = end and previous_open == name and not chunk
        previous_open = None if end or single else name
        if name == 'br':
            append('\n')
        elif name == 'img':
            append('[' + (attributes(raw).get('alt') or 'изображение') + ']')
        elif name in _BLOCKS or name == 'input':
            if end:
                if empty and name in ('p', 'paragraph', 'div', 'text'):
                    if lines[-1]:
                        lines.append('')
                    lines.append('')
                boundary = True
                marker = False
                continue
            boundary = not marker
            if name in ('checkbox', 'input'):
                attrs = attributes(raw)
                checked = attrs.get('checked', attrs.get('ischecked', 'false'))
                done = checked.lower() in ('', '1', 'true', 'checked', 'yes', 'on')
                append('[x] ' if done else '[ ] ')
                marker = True
            elif name in ('li', 'bullet'):
                append('• ')
                marker = True
            elif single:
                append('\n')
    append(_ENTITY.sub(lambda m: unescape(m[0]), value[offset:]))
    return '\n'.join(lines)


def read_notes(p, raw=False):
    data=json.loads(p.read_text(encoding='utf-8-sig'))
    if data.get('format')!='mi-text-1' or not data.get('complete') or data['errors'] or len(data['notes'])!=data['expected']:
        raise ValueError('Копия неполная. Повторите выгрузку из Xiaomi Cloud.')
    notes={}
    def record_preview(record):
        if isinstance(record,dict):
            sample='\n'.join(value for value in (record.get('title'),record.get('content')) if isinstance(value,str))
        else:
            sample=str(record)
        return repr(sample[:30])+('…' if len(sample)>30 else '')
    for number,n in enumerate(data['notes'],1):
        if not isinstance(n,dict):
            raise ValueError('Запись № %s: ожидался объект JSON, получено %s. Первые символы: %s.'%(number,type(n).__name__,record_preview(n)))
        missing=[key for key in ('id','title','content') if key not in n]
        if missing:
            raise ValueError('Запись № %s: отсутствуют поля %s. Первые символы: %s.'%(number,', '.join(missing),record_preview(n)))
        if not isinstance(n['title'],str) or not isinstance(n['content'],str):
            raise ValueError('Запись № %s: поля title и content должны быть текстом. Первые символы: %s.'%(number,record_preview(n)))
        title=n['title'].strip()
        body=n['content'] if raw else plain_note_text(n['content'])
        text=(title+'\n\n' if title and body else title)+body
        preview=repr(text[:30])+('…' if len(text)>30 else '')
        problems=[]
        if not text.strip(): problems.append('текст пустой или состоит из пробелов')
        if '\0' in text: problems.append('содержит нулевой символ')
        size=len(text.encode('utf-8'))
        if size>120000: problems.append('размер %s байт превышает лимит 120000 байт'%size)
        if problems:
            raise ValueError('Запись № %s: %s. Первые символы: %s'%(number,'; '.join(problems),preview))
        if n['id'] in notes: raise ValueError('Запись № %s: повтор идентификатора. Первые символы: %s'%(number,preview))
        notes[n['id']]=text
    if not notes: raise ValueError('Нет записей')
    return notes

def adb(*args,script=None):
    path=next((str(p) for p in (HOME/'platform-tools'/'adb.exe',HOME/'adb.exe') if p.exists()),None) or shutil.which('adb')
    if not path: raise ValueError('Поместите папку platform-tools с adb.exe рядом с программой.')
    r=subprocess.run([path,*args],input=script.encode() if script else None,capture_output=True,timeout=35,creationflags=0x08000000)
    if r.returncode: raise ValueError('Ошибка ADB. Проверьте подключение, разрешение отладки и наличие только одного телефона.')
    return r.stdout.decode('utf8','replace').strip()

def screen():
    s=adb('shell','dumpsys','window','displays')
    if 'mCurrentFocus=' not in s:s=adb('shell','dumpsys','window')
    m=re.search(r'mCurrentFocus=.*?\s([\w.]+)/([\w.$]+)',s)
    if not m or m[1]!=PKG: raise ValueError('На переднем плане должно быть приложение Samsung Notes. Проверьте экран телефона.')
    return m[2]

def choose():
    raw=adb('exec-out','uiautomator','dump','/dev/tty')
    tree=ET.fromstring(raw[raw.index('<?xml'):raw.index('</hierarchy>')+12])
    found=[]
    for node in tree.iter('node'):
        a=node.attrib
        if a.get('package')==PKG and a.get('text','').strip().lower() in ('новая заметка','создать заметку','создать новую заметку','new note','create note','create new note'):
            found.append(list(map(int,re.findall(r'\d+',a['bounds']))))
    if len(found)!=1: raise ValueError('Не найдена единственная кнопка создания новой заметки. Проверьте телефон.')
    x,y,u,v=found[0]
    screen()
    adb('shell','input','tap',str((x+u)//2),str((y+v)//2))
    time.sleep(1.6)

def share(text):
    cmd='am start -W -a android.intent.action.SEND -t text/plain -p '+PKG+' --es android.intent.extra.TEXT '+shlex.quote(text)+'\n'
    s=adb('shell','-T','sh',script=cmd)
    if 'Status: ok' not in s: raise ValueError('Samsung Notes не подтвердил открытие текста.')
    time.sleep(1.5)
    return screen()

class App:
    def __init__(self,w):
        self.w=w
        w.title('Mi 10   →   Galaxy S25     •     Перенос заметок')
        w.geometry('800x675')
        w.configure(bg='#f0f5f8')
        self.notes={};self.events=queue.Queue();self.stop=threading.Event()
        self.plan=None;self.busy=False
        self.label=lambda t,size=11:tk.Label(w,text=t,font=('Segoe UI',size),bg='#f0f5f8',fg='#153651',anchor='w',justify='left',wraplength=710)
        self.label('Перенос в Samsung Notes',20).pack(fill='x',padx=24,pady=(18,6))
        self.label('Откройте JSON из Xiaomi Cloud. Проверьте количество и текст. Подключите только Samsung и откройте список всех заметок.').pack(fill='x',padx=24)
        self.actions=[]
        def row():
            f=tk.Frame(w,bg='#f0f5f8');f.pack(fill='x',padx=24,pady=9);return f
        def add(f,t,fn):
            b=ttk.Button(f,text=t,command=fn,padding=6);b.pack(side='left',padx=(0,6));self.actions.append(b)
        f=row();add(f,'1. Открыть JSON',self.load);add(f,'2. Проба одной заметки',lambda:self.run(False));add(f,'3. Перенести остальные',lambda:self.run(True))
        ttk.Button(f,text='Стоп',command=self.stop.set,padding=6).pack(side='right')
        f=row();add(f,'Открыть JSON без обработки разметки',lambda:self.load(True))
        self.status=self.label('Файл не выбран');self.status.pack(fill='x',padx=24)
        self.bar=ttk.Progressbar(w);self.bar.pack(fill='x',padx=24,pady=6)
        f=row()
        self.lst=tk.Listbox(f,width=34,height=11,exportselection=False,font=('Segoe UI',10))
        self.lst.pack(side='left',fill='y')
        sb=ttk.Scrollbar(f,command=self.lst.yview);sb.pack(side='left',fill='y');self.lst.config(yscrollcommand=sb.set)
        self.lst.bind('<<ListboxSelect>>',self.preview)
        self.txt=tk.Text(f,height=10,wrap='word',font=('Segoe UI',10),state='disabled',padx=8,pady=8)
        self.txt.pack(side='left',fill='both',expand=True)
        f=row();add(f,'Отметить спорную запись как сохранённую',lambda:self.resolve(True));add(f,'Разрешить повтор спорной записи',lambda:self.resolve(False))
        self.label('✓ подтверждено вами      → отправлено      ? проверьте на телефоне\nПеред массовым запуском убедитесь, что пробная заметка сохранилась.').pack(fill='x',padx=24)
        w.protocol('WM_DELETE_WINDOW',self.close);w.after(150,self.poll)
    def close(self):
        if self.busy:self.stop.set()
        else:self.w.destroy()
    def load(self, raw=False):
        name=filedialog.askopenfilename(filetypes=[('Xiaomi JSON','*.json')])
        if not name:return
        try:
            p=Path(name);notes=read_notes(p, raw)
            log=p.parent/'MiTransfer-progress.json'
            state=json.loads(log.read_text('utf8')) if log.exists() else {}
            if not isinstance(state,dict):raise ValueError('Повреждён журнал')
            self.w.title('MiTransfer 0.1.1 • '+('Исходный текст' if raw else 'Обработка разметки'))
            self.log=log;self.notes=notes;self.state=state;self.plan=None
            self.refresh()
        except Exception as e:messagebox.showerror('Файл',str(e))
    def mark(self,k,v):
        self.state[k]=v
        tmp=self.log.with_suffix('.tmp')
        tmp.write_text(json.dumps(self.state),'utf8');tmp.replace(self.log)
    def refresh(self):
        self.lst.delete(0,'end')
        done=0;idx=None
        for i,(k,t) in enumerate(self.notes.items()):
            v=self.state.get(k,'')
            done+=v in ('✓','→')
            if idx is None and v not in ('✓','→'):idx=i
            self.lst.insert('end',f'{v or "·"} {i+1}   '+t.strip().splitlines()[0][:25])
        self.lst.selection_set(idx or 0);self.lst.see(idx or 0);self.preview()
        self.bar.config(maximum=len(self.notes),value=done)
        self.status.config(text=f'Обработано {done} из {len(self.notes)}. Журнал рядом с JSON.')
    def preview(self,*_):
        if self.lst.curselection():
            self.txt.config(state='normal');self.txt.delete('1.0','end')
            self.txt.insert('end',list(self.notes.values())[self.lst.curselection()[0]]);self.txt.config(state='disabled')
    def resolve(self,ok):
        for i,k in enumerate(self.notes):
            if self.state.get(k)=='?':
                if messagebox.askyesno('Сверка',f'Запись № {i+1}. '+('Она точно сохранена?' if ok else 'Она отсутствует на телефоне? Повтор может создать дубль.')):
                    self.mark(k,'✓' if ok else '');self.refresh()
                return
        messagebox.showinfo('Сверка','Спорных записей нет.')
    def run(self,mass):
        if not self.notes:return
        if any(self.state.get(k)=='?' for k in self.notes):return messagebox.showwarning('Сверка','Сначала проверьте спорную запись.')
        keys=[k for k in self.notes if not self.state.get(k)]
        if not keys:return messagebox.showinfo('Сверка','Очередь пуста. Проверьте результат на телефоне.')
        if mass and not self.plan:return messagebox.showinfo('Проба','Сначала перенесите одну запись.')
        if not mass:
            sel=list(self.notes)[self.lst.curselection()[0]] if self.lst.curselection() else None
            keys=[sel if sel in keys else keys[0]];self.plan=None
        if not messagebox.askyesno('Samsung Notes',f'Передать записей — {len(keys)}. Открыт список всех заметок? Телефон должен оставаться разблокированным.'):return
        self.stop.clear();self.busy=True
        for b in self.actions:b.config(state='disabled')
        threading.Thread(target=self.worker,args=(keys,mass),daemon=True).start()
    def ask(self,q):
        reply=queue.Queue();self.events.put(('ask',q,reply));return reply.get()
    def worker(self,keys,mass):
        try:
            device=adb('get-serialno')
            if adb('shell','getprop','ro.product.manufacturer').lower()!='samsung':raise ValueError('Подключите Samsung.')
            base=screen()
            if mass and (device,base)!=self.plan[:2]:raise ValueError('Вернитесь в тот же список на том же Samsung.')
            for i,k in enumerate(keys):
                if self.stop.is_set():break
                if screen()!=base or adb('get-serialno')!=device:raise ValueError('Изменился экран или телефон.')
                self.events.put(('progress',f'Передача {i+1} из {len(keys)}'))
                self.mark(k,'?')
                first=share(self.notes[k])
                if mass and first!=self.plan[2]:raise ValueError('Изменился экран приёма текста.')
                pick=self.plan[3] if mass else self.ask('На телефоне виден выбор между новой и существующей заметкой? Нажмите «Да» только если есть такой выбор. Если уже открыт редактор, нажмите «Нет».')
                if pick:choose()
                edit=screen()
                if edit==base or mass and edit!=self.plan[4]:raise ValueError('Не удалось отличить редактор от списка. Проверьте сохранение вручную.')
                if not mass and not self.ask('В редакторе появилась НОВАЯ заметка с правильным текстом? «Да» запустит сохранение кнопкой «Назад».'):raise ValueError('Проба остановлена.')
                for j in range(3):
                    if screen()!=edit:break
                    adb('shell','input','keyevent','4');time.sleep(1.35)
                if screen()!=base:raise ValueError('Нет возврата к списку. Проверьте последнюю заметку.')
                if not mass:
                    if not self.ask('Проверьте, что запись сохранилась ровно один раз. Вернитесь к списку. Всё верно?'):raise ValueError('Нужна ручная сверка.')
                    self.plan=(device,base,first,pick,edit)
                self.mark(k,'→' if mass else '✓')
                self.events.put(('bar',))
            self.events.put(('end','Остановлено.' if self.stop.is_set() else 'Передача завершена. Сверьте результат в Samsung Notes.'))
        except Exception as e:self.events.put(('end',str(e)[:250]+'\nПроверьте запись со знаком ? перед повтором.'))
    def poll(self):
        while not self.events.empty():
            a=self.events.get()
            if a[0]=='ask':a[2].put(messagebox.askyesno('Проверка экрана',a[1]))
            elif a[0]=='progress':self.status.config(text=a[1])
            elif a[0]=='bar':self.bar.step()
            else:
                self.busy=False
                for b in self.actions:b.config(state='normal')
                self.refresh();messagebox.showinfo('Перенос',a[1])
        self.w.after(150,self.poll)
if __name__=='__main__':
    root=tk.Tk();App(root);root.mainloop()
