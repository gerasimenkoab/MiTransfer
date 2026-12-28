import tkinter as tk
from tkinter import ttk, filedialog
import json, os, re, sys, subprocess, shutil, time, shlex, threading, queue
from html import unescape
from pathlib import Path
import xml.etree.ElementTree as ET
PKG='com.samsung.android.app.notes'
HOME=Path(sys.executable if getattr(sys,'frozen',False) else __file__).resolve().parent

VERSION = '0.1.3'
LANG_FILE = Path(os.getenv('LOCALAPPDATA') or Path.home()) / 'MiTransfer' / 'language.txt'
LANGUAGES = {'ru': 'Русский', 'en': 'English'}
LANG = 'ru'
MESSAGES = {
    'json_error': ('Не удалось прочитать JSON. Проверьте файл выгрузки и журнал.', 'Could not read JSON. Check the export file and progress log.'),
    'timeout': ('Телефон не ответил вовремя. Проверьте подключение USB.', 'The phone did not respond in time. Check the USB connection.'),
    'incomplete': ('Копия неполная. Повторите выгрузку из Xiaomi Cloud.', 'Incomplete backup. Export again from Xiaomi Cloud.'),
    'bad_record': ('Запись № %s: ожидался объект JSON, получено %s. Первые символы: %s.', 'Note #%s: expected a JSON object, got %s. Preview: %s.'),
    'missing': ('Запись № %s: отсутствуют поля %s. Первые символы: %s.', 'Note #%s: missing fields %s. Preview: %s.'),
    'bad_text': ('Запись № %s: поля title и content должны быть текстом. Первые символы: %s.', 'Note #%s: title and content must be strings. Preview: %s.'),
    'blank': ('текст пустой или состоит из пробелов', 'empty or whitespace-only text'),
    'null': ('содержит нулевой символ', 'contains a null character'),
    'large': ('размер %s байт превышает лимит 120000 байт', 'size of %s bytes exceeds the 120000-byte limit'),
    'invalid': ('Запись № %s: %s. Первые символы: %s', 'Note #%s: %s. Preview: %s'),
    'duplicate': ('Запись № %s: повтор идентификатора. Первые символы: %s', 'Note #%s: duplicate ID. Preview: %s'),
    'no_notes': ('Нет записей', 'No notes found'),
    'adb_path': ('Поместите папку platform-tools с adb.exe рядом с программой.', 'Place the platform-tools folder containing adb.exe next to the app.'),
    'adb_error': ('Ошибка ADB. Проверьте подключение, разрешение отладки и наличие только одного телефона.', 'ADB failed. Check USB debugging authorization and connect only one phone.'),
    'foreground': ('На переднем плане должно быть приложение Samsung Notes. Проверьте экран телефона.', 'Bring Samsung Notes to the foreground on the phone.'),
    'choice_error': ('Не найдена единственная кнопка создания новой заметки. Проверьте телефон.', 'Could not identify a single New note button. Check your phone.'),
    'share_error': ('Samsung Notes не подтвердил открытие текста.', 'Samsung Notes did not confirm opening the text.'),
    'title': ('Перенос заметок', 'Transfer notes'),
    'heading': ('Перенос в Samsung Notes', 'Transfer to Samsung Notes'),
    'intro': ('Откройте JSON из Xiaomi Cloud. Проверьте количество и текст. Подключите только Samsung и откройте список всех заметок.', 'Open your Xiaomi Cloud JSON file and check the count and text. Connect only your Samsung phone and open All notes.'),
    'open': ('1. Открыть JSON', '1. Open JSON'),
    'trial': ('2. Проба одной заметки', '2. Test one note'),
    'batch': ('3. Перенести остальные', '3. Transfer remaining notes'),
    'stop': ('Стоп', 'Stop'),
    'raw_open': ('Открыть JSON без обработки разметки', 'Open JSON without markup processing'),
    'no_file': ('Файл не выбран', 'No file selected'),
    'saved': ('Отметить спорную запись как сохранённую', 'Mark uncertain note as saved'),
    'retry': ('Разрешить повтор спорной записи', 'Allow retry for uncertain note'),
    'legend': ('✓ подтверждено вами      → отправлено      ? проверьте на телефоне\nПеред массовым запуском убедитесь, что пробная заметка сохранилась.', '✓ confirmed by you      → sent      ? check on phone\nVerify that the test note was saved before starting the batch.'),
    'bad_log': ('Повреждён журнал', 'Damaged progress log'),
    'raw': ('Исходный текст', 'Original text'),
    'parsed': ('Обработка разметки', 'Markup processing'),
    'file': ('Файл', 'File'),
    'summary': ('Обработано %s из %s. Журнал рядом с JSON.', 'Processed %s of %s. The log is next to the JSON file.'),
    'check': ('Сверка', 'Verification'),
    'number': ('Запись № %s. ', 'Note #%s. '),
    'saved_confirm': ('Она точно сохранена?', 'Are you sure it was saved?'),
    'retry_confirm': ('Она отсутствует на телефоне? Повтор может создать дубль.', 'Is it missing from the phone? Retrying may create a duplicate.'),
    'no_pending': ('Спорных записей нет.', 'No notes need verification.'),
    'pending': ('Сначала проверьте спорную запись.', 'Verify the uncertain note first.'),
    'empty': ('Очередь пуста. Проверьте результат на телефоне.', 'Queue empty. Check the result on your phone.'),
    'test': ('Проба', 'Test'),
    'first': ('Сначала перенесите одну запись.', 'Transfer one test note first.'),
    'confirm': ('Передать записей — %s. Открыт список всех заметок? Телефон должен оставаться разблокированным.', 'Notes to send: %s. Is All notes open? Keep the phone unlocked.'),
    'connect': ('Подключите Samsung.', 'Connect a Samsung phone.'),
    'same': ('Вернитесь в тот же список на том же Samsung.', 'Return to the same list on the same Samsung phone.'),
    'changed': ('Изменился экран или телефон.', 'The screen or phone changed.'),
    'progress': ('Передача %s из %s', 'Sending %s of %s'),
    'receive': ('Изменился экран приёма текста.', 'The receiving screen changed.'),
    'chooser': ('На телефоне виден выбор между новой и существующей заметкой? Нажмите «Да» только если есть такой выбор. Если уже открыт редактор, нажмите «Нет».', 'Does the phone offer a choice between a new and an existing note? Select Yes only if you see that choice. If the editor is already open, select No.'),
    'editor': ('Не удалось отличить редактор от списка. Проверьте сохранение вручную.', 'Could not distinguish the editor from the list. Verify the note manually.'),
    'new_note': ('В редакторе появилась НОВАЯ заметка с правильным текстом? «Да» запустит сохранение кнопкой «Назад».', 'Does the editor show a NEW note with the right text? Yes will press Back to save.'),
    'cancelled': ('Проба остановлена.', 'Test stopped.'),
    'return': ('Нет возврата к списку. Проверьте последнюю заметку.', 'Did not return to the list. Check the last note.'),
    'verify': ('Проверьте, что запись сохранилась ровно один раз. Вернитесь к списку. Всё верно?', 'Check that the note was saved exactly once and return to the list. Is everything correct?'),
    'manual': ('Нужна ручная сверка.', 'Manual verification required.'),
    'stopped': ('Остановлено.', 'Stopped.'),
    'finished': ('Передача завершена. Сверьте результат в Samsung Notes.', 'Transfer complete. Check the result in Samsung Notes.'),
    'warning': ('\nПроверьте запись со знаком ? перед повтором.', '\nCheck the note marked ? before retrying.'),
    'screen': ('Проверка экрана', 'Screen check'),
    'transfer': ('Перенос', 'Transfer'),
    'yes': ('Да', 'Yes'),
    'no': ('Нет', 'No'),
    'pref': ('Не удалось сохранить выбор языка.', 'Could not save your language preference.'),
    'ok': ('ОК', 'OK'),
}


def tr(key):
    return MESSAGES[key][LANG == 'en']


def windows_ui_language_id():
    import ctypes
    return ctypes.windll.kernel32.GetUserDefaultUILanguage()


def default_language():
    try:
        # Windows LANGID uses the low 10 bits for the primary language.
        primary = windows_ui_language_id() & 0x03ff
    except (AttributeError, OSError, TypeError):
        return 'en'
    return 'ru' if primary == 0x19 else 'en'


def save_language(lang):
    LANG_FILE.parent.mkdir(parents=True, exist_ok=True)
    LANG_FILE.write_text(lang, encoding='utf8')


def read_language():
    try:
        lang = LANG_FILE.read_text(encoding='utf8').strip()
        if lang in LANGUAGES:
            return lang
    except (OSError, UnicodeError):
        pass
    lang = default_language()
    try:
        save_language(lang)
    except OSError:
        pass  # A read-only profile can still use the detected language.
    return lang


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
        raise ValueError(tr('incomplete'))
    notes={}
    def record_preview(record):
        if isinstance(record,dict):
            sample='\n'.join(value for value in (record.get('title'),record.get('content')) if isinstance(value,str))
        else:
            sample=str(record)
        return repr(sample[:30])+('…' if len(sample)>30 else '')
    for number,n in enumerate(data['notes'],1):
        if not isinstance(n,dict):
            raise ValueError(tr('bad_record')%(number,type(n).__name__,record_preview(n)))
        missing=[key for key in ('id','title','content') if key not in n]
        if missing:
            raise ValueError(tr('missing')%(number,', '.join(missing),record_preview(n)))
        if not isinstance(n['title'],str) or not isinstance(n['content'],str):
            raise ValueError(tr('bad_text')%(number,record_preview(n)))
        title=n['title'].strip()
        body=n['content'] if raw else plain_note_text(n['content'])
        text=(title+'\n\n' if title and body else title)+body
        preview=repr(text[:30])+('…' if len(text)>30 else '')
        problems=[]
        if not text.strip(): problems.append(tr('blank'))
        if '\0' in text: problems.append(tr('null'))
        size=len(text.encode('utf-8'))
        if size>120000: problems.append(tr('large')%size)
        if problems:
            raise ValueError(tr('invalid')%(number,'; '.join(problems),preview))
        if n['id'] in notes: raise ValueError(tr('duplicate')%(number,preview))
        notes[n['id']]=text
    if not notes: raise ValueError(tr('no_notes'))
    return notes

def adb(*args,script=None):
    path=next((str(p) for p in (HOME/'platform-tools'/'adb.exe',HOME/'adb.exe') if p.exists()),None) or shutil.which('adb')
    if not path: raise ValueError(tr('adb_path'))
    r=subprocess.run([path,*args],input=script.encode() if script else None,capture_output=True,timeout=35,creationflags=0x08000000)
    if r.returncode: raise ValueError(tr('adb_error'))
    return r.stdout.decode('utf8','replace').strip()

def screen():
    s=adb('shell','dumpsys','window','displays')
    if 'mCurrentFocus=' not in s:s=adb('shell','dumpsys','window')
    m=re.search(r'mCurrentFocus=.*?\s([\w.]+)/([\w.$]+)',s)
    if not m or m[1]!=PKG: raise ValueError(tr('foreground'))
    return m[2]

def choose():
    raw=adb('exec-out','uiautomator','dump','/dev/tty')
    try:
        tree=ET.fromstring(raw[raw.index('<?xml'):raw.index('</hierarchy>')+12])
    except (ValueError, ET.ParseError) as exc:
        raise ValueError(tr('choice_error')) from exc
    found=[]
    for node in tree.iter('node'):
        a=node.attrib
        if a.get('package')==PKG and a.get('text','').strip().lower() in ('новая заметка','создать заметку','создать новую заметку','new note','create note','create new note'):
            found.append(list(map(int,re.findall(r'\d+',a['bounds']))))
    if len(found)!=1: raise ValueError(tr('choice_error'))
    x,y,u,v=found[0]
    screen()
    adb('shell','input','tap',str((x+u)//2),str((y+v)//2))
    time.sleep(1.6)

def share(text):
    cmd='am start -W -a android.intent.action.SEND -t text/plain -p '+PKG+' --es android.intent.extra.TEXT '+shlex.quote(text)+'\n'
    s=adb('shell','-T','sh',script=cmd)
    if 'Status: ok' not in s: raise ValueError(tr('share_error'))
    time.sleep(1.5)
    return screen()

class App:
    def __init__(self,w):
        self.w=w
        global LANG
        LANG = read_language()
        self.raw = False
        self.bindings = []
        self.actions = []
        w.geometry('800x675')
        w.configure(bg='#f0f5f8')
        self.notes={};self.events=queue.Queue();self.stop=threading.Event()
        self.plan=None;self.busy=False
        self.label=lambda t,size=11:tk.Label(w,text=t,font=('Segoe UI',size),bg='#f0f5f8',fg='#153651',anchor='w',justify='left',wraplength=710)
        header = tk.Frame(w, bg='#f0f5f8')
        header.pack(fill='x', padx=24, pady=(18,6))
        self.language = ttk.Combobox(header, values=list(LANGUAGES.values()), state='readonly', width=12)
        self.language.set(LANGUAGES[LANG])
        self.language.bind('<<ComboboxSelected>>', self.switch)
        self.language.pack(side='right')
        self.bindings.append((tk.Label(header, font=('Segoe UI',20),bg='#f0f5f8',fg='#153651'), 'heading'))
        self.bindings[-1][0].pack(side='left')
        def label(key):
            widget = self.label('')
            self.bindings.append((widget,key))
            return widget
        label('intro').pack(fill='x',padx=24)
        def row():
            f=tk.Frame(w,bg='#f0f5f8');f.pack(fill='x',padx=24,pady=9);return f
        def add(f,t,fn):
            b=ttk.Button(f,text=t,command=fn,padding=6);b.pack(side='left',padx=(0,6));self.actions.append(b);self.bindings.append((b,t))
        f=row();add(f,'open',self.load);add(f,'trial',lambda:self.run(False));add(f,'batch',lambda:self.run(True))
        stop=ttk.Button(f,command=self.stop.set,padding=6)
        stop.pack(side='right')
        self.bindings.append((stop,'stop'))
        f=row();add(f,'raw_open',lambda:self.load(True))
        self.status=self.label(tr('no_file'));self.status.pack(fill='x',padx=24)
        self.bar=ttk.Progressbar(w);self.bar.pack(fill='x',padx=24,pady=6)
        f=row()
        self.lst=tk.Listbox(f,width=34,height=11,exportselection=False,font=('Segoe UI',10))
        self.lst.pack(side='left',fill='y')
        sb=ttk.Scrollbar(f,command=self.lst.yview);sb.pack(side='left',fill='y');self.lst.config(yscrollcommand=sb.set)
        self.lst.bind('<<ListboxSelect>>',self.preview)
        self.txt=tk.Text(f,height=10,wrap='word',font=('Segoe UI',10),state='disabled',padx=8,pady=8)
        self.txt.pack(side='left',fill='both',expand=True)
        f=row();add(f,'saved',lambda:self.resolve(True));add(f,'retry',lambda:self.resolve(False))
        label('legend').pack(fill='x',padx=24)
        self.translate()
        w.protocol('WM_DELETE_WINDOW',self.close);w.after(150,self.poll)
    def translate(self):
        for widget,key in self.bindings:
            widget.config(text=tr(key))
        mode = ('raw' if self.raw else 'parsed') if self.notes else 'title'
        self.w.title(f'MiTransfer {VERSION} • {tr(mode)}')
        if self.notes:
            done = sum(self.state.get(k) in ('✓','→') for k in self.notes)
            self.status.config(text=tr('summary') % (done,len(self.notes)))
        else:
            self.status.config(text=tr('no_file'))

    def switch(self, event=None):
        global LANG
        LANG = list(LANGUAGES)[self.language.current()]
        self.translate()
        try:
            save_language(LANG)
        except OSError:
            self.dialog('MiTransfer', tr('pref'))

    def dialog(self, title, text, question=False):
        window = tk.Toplevel(self.w)
        window.title(title)
        window.transient(self.w)
        window.resizable(False,False)
        ttk.Label(window,text=text,wraplength=460,justify='left').pack(padx=22,pady=20)
        controls = ttk.Frame(window)
        controls.pack(pady=(0,16))
        answer = False
        def confirm():
            nonlocal answer
            answer = True
            window.destroy()
        button = ttk.Button(controls,text=tr('yes' if question else 'ok'),command=confirm)
        button.pack(side='left',padx=5)
        if question:
            button = ttk.Button(controls,text=tr('no'),command=window.destroy)
            button.pack(side='left',padx=5)
        window.bind('<Escape>',lambda e: window.destroy())
        window.update_idletasks()
        x = self.w.winfo_rootx() + (self.w.winfo_width()-window.winfo_reqwidth())//2
        y = self.w.winfo_rooty() + (self.w.winfo_height()-window.winfo_reqheight())//2
        window.geometry(f'+{max(0,x)}+{max(0,y)}')
        window.grab_set()
        button.focus_set()
        window.wait_window()
        return answer

    def confirm(self,title,text):
        return self.dialog(title,text,True)

    def close(self):
        if self.busy:self.stop.set()
        else:self.w.destroy()
    def load(self, raw=False):
        name=filedialog.askopenfilename(title=tr('open'),filetypes=[('Xiaomi JSON','*.json')])
        if not name:return
        try:
            p=Path(name);notes=read_notes(p, raw)
            log=p.parent/'MiTransfer-progress.json'
            state=json.loads(log.read_text('utf8')) if log.exists() else {}
            if not isinstance(state,dict):raise ValueError(tr('bad_log'))
            self.raw=raw
            self.log=log;self.notes=notes;self.state=state;self.plan=None;self.translate()
            self.refresh()
        except (json.JSONDecodeError,UnicodeError,AttributeError,TypeError):self.dialog(tr('file'),tr('json_error'))
        except Exception as e:self.dialog(tr('file'),str(e))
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
        self.status.config(text=tr('summary')%(done,len(self.notes)))
    def preview(self,*_):
        if self.lst.curselection():
            self.txt.config(state='normal');self.txt.delete('1.0','end')
            self.txt.insert('end',list(self.notes.values())[self.lst.curselection()[0]]);self.txt.config(state='disabled')
    def resolve(self,ok):
        for i,k in enumerate(self.notes):
            if self.state.get(k)=='?':
                if self.confirm(tr('check'),tr('number')%(i+1)+(tr('saved_confirm') if ok else tr('retry_confirm'))):
                    self.mark(k,'✓' if ok else '');self.refresh()
                return
        self.dialog(tr('check'),tr('no_pending'))
    def run(self,mass):
        if not self.notes:return
        if any(self.state.get(k)=='?' for k in self.notes):return self.dialog(tr('check'),tr('pending'))
        keys=[k for k in self.notes if not self.state.get(k)]
        if not keys:return self.dialog(tr('check'),tr('empty'))
        if mass and not self.plan:return self.dialog(tr('test'),tr('first'))
        if not mass:
            sel=list(self.notes)[self.lst.curselection()[0]] if self.lst.curselection() else None
            keys=[sel if sel in keys else keys[0]];self.plan=None
        if not self.confirm('Samsung Notes',tr('confirm')%len(keys)):return
        self.stop.clear();self.busy=True
        self.language.config(state='disabled')
        for b in self.actions:b.config(state='disabled')
        threading.Thread(target=self.worker,args=(keys,mass),daemon=True).start()
    def ask(self,q):
        reply=queue.Queue();self.events.put(('ask',q,reply));return reply.get()
    def worker(self,keys,mass):
        try:
            device=adb('get-serialno')
            if adb('shell','getprop','ro.product.manufacturer').lower()!='samsung':raise ValueError(tr('connect'))
            base=screen()
            if mass and (device,base)!=self.plan[:2]:raise ValueError(tr('same'))
            for i,k in enumerate(keys):
                if self.stop.is_set():break
                if screen()!=base or adb('get-serialno')!=device:raise ValueError(tr('changed'))
                self.events.put(('progress',tr('progress')%(i+1,len(keys))))
                self.mark(k,'?')
                first=share(self.notes[k])
                if mass and first!=self.plan[2]:raise ValueError(tr('receive'))
                pick=self.plan[3] if mass else self.ask(tr('chooser'))
                if pick:choose()
                edit=screen()
                if edit==base or mass and edit!=self.plan[4]:raise ValueError(tr('editor'))
                if not mass and not self.ask(tr('new_note')):raise ValueError(tr('cancelled'))
                for j in range(3):
                    if screen()!=edit:break
                    adb('shell','input','keyevent','4');time.sleep(1.35)
                if screen()!=base:raise ValueError(tr('return'))
                if not mass:
                    if not self.ask(tr('verify')):raise ValueError(tr('manual'))
                    self.plan=(device,base,first,pick,edit)
                self.mark(k,'→' if mass else '✓')
                self.events.put(('bar',))
            self.events.put(('end',tr('stopped') if self.stop.is_set() else tr('finished')))
        except subprocess.TimeoutExpired:self.events.put(('end',tr('timeout')+tr('warning')))
        except Exception as e:self.events.put(('end',str(e)[:250]+tr('warning')))
    def poll(self):
        while not self.events.empty():
            a=self.events.get()
            if a[0]=='ask':a[2].put(self.confirm(tr('screen'),a[1]))
            elif a[0]=='progress':self.status.config(text=a[1])
            elif a[0]=='bar':self.bar.step()
            else:
                self.busy=False
                self.language.config(state='readonly')
                for b in self.actions:b.config(state='normal')
                self.refresh();self.dialog(tr('transfer'),a[1])
        self.w.after(150,self.poll)
if __name__=='__main__':
    root=tk.Tk();App(root);root.mainloop()
