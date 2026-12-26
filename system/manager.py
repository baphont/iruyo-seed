"""Privileged, immutable maintenance UI. Never imports the editable tree."""
from pathlib import Path
import os,json,time,sys,threading,subprocess as sp,select,signal,struct,glob,fcntl,tempfile,shutil,textwrap
from revisions import Store,version,apply,integrate,identity,diff,save
from disk import Disk
import auth,local
from ui import Screen

root=Path('/system')
jobs=Path('/var/seed/jobs')
edition=(root/'edition').read_text().strip()
online=edition!='local' and Path('/sys/class/net/eth0').exists()
store=Store(Disk(),jobs)
screen=Screen()
cancel=threading.Event()
keys=[os.open(p,os.O_RDONLY|os.O_NONBLOCK) for p in glob.glob('/dev/input/event*')]
mx,my=1242,780
proc=None
worker=None
token=None
mode='menu'
note=''
code=''
page=0
request=''
goal=0
shift=False
dirty=True
work=Path('/run/view')
def stop():
    global proc
    if proc:
        try:os.killpg(proc.pid,signal.SIGKILL)
        except ProcessLookupError:pass
        proc.wait()
        proc.stdin.close();proc.stdout.close()
        proc=None

def spawn(tree,*args):
    global proc
    stop()
    if work.exists():shutil.rmtree(work)
    work.mkdir(mode=0o755)
    for k,v in tree.items():
        file=work/k;file.write_text(v);file.chmod(0o644)
    proc=sp.Popen(['/usr/bin/unshare','--net','--pid','--fork','--mount-proc','/usr/bin/python3','-IB','/system/drop.py',*args],
        cwd=work,stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.DEVNULL,start_new_session=True,bufsize=0)

def verify(tree,*args):
    spawn(tree,*args)
    try:
        marker=b'METRIC_OK' if '--metric' in args else b'SELFTEST'
        if not select.select([proc.stdout],[],[],10)[0] or marker not in os.read(proc.stdout.fileno(),100):
            raise ValueError('候選版測試未通過')
        if proc.wait(timeout=5):raise ValueError('測試未完成')
    finally:stop()

def desktop(trial=False):
    global mode,token
    v=store.candidate() if trial else store.read()
    spawn(v['local'])
    if not select.select([proc.stdout],[],[],10)[0] or b'READY' not in os.read(proc.stdout.fileno(),100):
        raise ValueError('桌面啟動失敗，請還原')
    mode='trial' if trial else 'home'
    token=identity(v) if trial else None
    if trial:screen.banner()
    print('TRIAL' if trial else 'DESKTOP_READY')

def menu(msg=''):
    global mode,token,note,dirty,page
    stop();mode='menu';token=None;note=msg;dirty=True;page=0
    print('MAINT')

def display():
    global dirty
    if mode in ('home','trial'):return
    dirty=False
    title='系統維護'
    detail=note or '先檢查修改，再試跑。按 F9 套用時才會寫入系統並備份前一版。'
    rows=['F5     使用 ChatGPT 登入' if online else 'F5     已離線，登入功能關閉',
          'F6     自訂開發需求' if edition!='local' else 'F6     輸入開發需求（英文）',
          'F7     '+(local.GOALS[goal] if edition=='local' else '試做資源總覽與診斷頁（內建範例）'),
          'Tab    切換時間與記憶體任務' if edition=='local' else '       自訂開發會傳送本版可編輯原始碼及需求，使用訂閱額度。',
          '', 'D       檢閱上次草稿'+('   •   已有草稿' if store.draft else ''),
          'U       檢查手動附加的更新，保留個人修改','','B       回復上一份備份','R       重置為出廠版本，保留帳號與資料',
          '', '試跑中按 F9 才會套用，按 Esc 放棄試跑。']
    if mode=='review':
        title='變更檢閱'
        lines=diff(store.read()['local'],store.candidate()['local'])
        chunks=[s for line in lines for s in textwrap.wrap(line,76,replace_whitespace=False,drop_whitespace=False) or ['']]
        detail=f'第 {page+1} / {(len(chunks)+13)//14} 頁     ← → 翻頁     F8 試跑     試跑時 F9 套用或 Esc 返回'
        rows=chunks[page*14:page*14+14]
    if mode=='edit':
        title='開發需求'
        detail='輸入英文，Enter 開始本機派工' if edition=='local' else 'Enter 送出需求與可編輯原始碼給 Codex，將使用訂閱額度。'
        rows=textwrap.wrap(request,86) or ['_']
    if mode=='busy':
        title='執行中'
        rows=['請等候，Esc 可取消。'] if not code else ['請用手機相機掃碼，登入後輸入下方代碼。',auth.URL]
    if mode in ('BACKUP','FACTORY'):
        title='確認回復備份' if mode=='BACKUP' else '確認重置系統'
        detail='Enter 確認，Esc 返回'
        rows=['將取代現行系統並移除維護草稿。帳號資料會保留。']
    screen.show(edition,title,detail,rows,code)

def status(msg):
    global note,dirty
    note=msg;dirty=True

def show(value):
    global code,dirty
    code=value;dirty=True

def develop(kind):
    global mode,dirty,page
    try:
        if kind=='login':
            ok=auth.device(show,cancel) and auth.login_ok()
            menu('已登入 ChatGPT' if ok else '未完成登入');return
        v=store.read();tree=v['local']
        if kind=='update':
            release=json.loads((root/'update.json').read_text())
            if release['edition']!=edition:raise ValueError('分支不符')
            new=integrate(v,release)
        else:
            if kind=='ai':
                status('聊天模型正在選擇任務')
                order=local.plan(request,cancel)
                label=order['label']
                print('ORDER',label)
                if request in local.GOALS and label!=['UPTIME','RAM'][local.GOALS.index(request)]:
                    raise ValueError('派工與需求不符，已中止')
                prev=feedback=''
                for attempt in range(2):
                    status('程式模型正在修改主視窗的顯示函式   '+label)
                    src,raw=local.generate(order,prev,feedback,cancel)
                    if (root/'testing').exists():print('SOURCE',repr(src))
                    save(jobs/'attempt.json',dict(order=order,raw=raw,attempt=attempt+1))
                    fresh=dict(tree);fresh[order['path']]=src
                    try:verify(fresh,'--metric',label);break
                    except ValueError:
                        if attempt:raise
                        prev=src;feedback='Check indentation, formatting and edge cases. Return only valid Python statements.'
                print('METRIC_OK',label,attempt+1)
                ui=tree['desktop.py']
                old="self.text(62,391,"
                if ui.count(old)!=1:raise ValueError('主視窗已自訂，請手動整合')
                start=ui.index(old);end=ui.index('\n',ui.index('\n',start)+1)
                key,name=('seconds','開機時間') if label=='UPTIME' else ('free','可用記憶體')
                fresh['desktop.py']=ui[:start]+f"self.text(62,391,'{name}',19,'087f78',True)\n        self.text(62,454,panel.metric(s['{key}']),42,'163a51',True)"+ui[end:]
            else:
                answer=(json.loads((root/'dashboard.json').read_text()) if kind=='demo'
                        else auth.ask(dict(request=request,tree=tree),cancel))
                fresh=apply(tree,answer['edits'])
            new=version(v['base'],fresh,v['sequence'])
        if new==v:raise ValueError('沒有變更')
        verify(new['local'],'--check')
        if cancel.is_set():raise ValueError('已取消')
        store.stage(v,new,kind)
        page=0;mode='review';dirty=True
        print('STAGED')
    except Exception as e:
        print('FAILED',type(e).__name__,str(e)[:100] if edition=='local' else '')
        menu(str(e)[:55] if type(e)==ValueError else '操作失敗，現版保留。請檢查是否附加更新或模型。')

def begin(kind):
    global mode,worker
    if kind in ('login','codex') and not online:
        print('OFFLINE');menu('目前未連網，沒有送出任何資料。');return
    if kind=='update' and not (root/'update.json').exists():menu('尚未附加更新檔');return
    mode='busy';cancel.clear();status('處理中')
    worker=threading.Thread(target=develop,args=(kind,),daemon=True);worker.start()

letters={i+j:c for i,row in [(2,'1234567890-='),(16,'qwertyuiop[]'),(30,"asdfghjkl;'"),(44,'zxcvbnm,./'),(57,' ')] for j,c in enumerate(row)}
def event(k):
    global mode,page,request,dirty,goal
    if worker and worker.is_alive():
        if k in (1,68):cancel.set()
        return
    if k==68:raise SystemExit
    if k==62 or k==1 and mode!='home':menu();return
    if k==59 and mode!='home':desktop();return
    if mode in ('home','trial'):
        if mode=='trial' and k==67:
            stop();store.commit(token);print('INSTALLED');desktop();return
        if not select.select([],[proc.stdin],[],.1)[1]:raise ValueError('桌面沒有回應')
        proc.stdin.write((json.dumps([k,mx,my])+'\n').encode())
        if not select.select([proc.stdout],[],[],3)[0]:raise ValueError('桌面沒有回應')
        data=os.read(proc.stdout.fileno(),64)
        if not data and k==272:raise SystemExit
        if not data:raise ValueError('桌面意外停止')
        if mode=='trial':screen.banner()
        if k and data.strip() in (b'DRAW diagnostics',b'DRAW home',b'DRAW status'):print(data.decode().strip())
        return
    dirty=True
    if mode=='edit':
        if k==14:request=request[:-1]
        elif k==28 and request.strip():begin('ai' if edition=='local' else 'codex')
        elif k in letters and len(request)<480:request+=letters[k].upper() if shift else letters[k]
    elif mode in ('BACKUP','FACTORY'):
        if k==28:
            store.disk.restore(mode);print('RESTORED',mode);store.clear();desktop()
    elif mode=='menu':
        if k==63:begin('login')
        elif k==64:
            if online or edition=='local':mode='edit';request=''
            else:menu('未啟用連線')
        elif k==15:goal=1-goal
        elif k==65:
            request=local.GOALS[goal]
            begin('ai' if edition=='local' else 'demo')
        elif k==32:store.candidate();mode='review';page=0
        elif k==22:begin('update')
        elif k==48:mode='BACKUP'
        elif k==19:mode='FACTORY'
    elif mode=='review':
        if k==66:
            verify(store.candidate()['local'],'--check');desktop(True)
        elif k==105:page=max(0,page-1)
        elif k==106:
            lines=diff(store.read()['local'],store.candidate()['local'])
            if sum(max(1,len(textwrap.wrap(s,76,replace_whitespace=False,drop_whitespace=False))) for s in lines)>(page+1)*14:page+=1

def position(fd,axis,value):
    info=fcntl.ioctl(fd,0x80184540+axis,bytes(24))
    _,lo,hi,_,_,_=struct.unpack('6i',info)
    return round((1279 if axis==0 else 799)*min(1,max(0,(value-lo)/max(1,hi-lo))))

print('START',edition,'NIC',online,'CLI',auth.installed())
if auth.installed() and not online:
    print('LOGIN_STATUS',auth.login_ok())
try:desktop()
except Exception as ex:menu('無法啟動，請選擇備份或重置。');print(type(ex).__name__)
tick=time.monotonic()
try:
    while True:
        try:
            if dirty and mode not in ('home','trial'):display()
            moved=False
            for fd in select.select(keys,[],[],.1)[0]:
                for _,_,kind,k,val in struct.iter_unpack('llHHi',os.read(fd,24*64)):
                    if kind==3 and k in (0,1):
                        if k==0:mx=position(fd,k,val)
                        else:my=position(fd,k,val)
                        moved=True
                    if kind==1 and k in (42,54):shift=bool(val)
                    elif kind==1 and val==1:event(k)
            if mode in ('home','trial') and (moved or time.monotonic()-tick>1):
                tick=time.monotonic();event(0)
        except Exception as e:
            print('ERROR',type(e).__name__);menu('操作未完成，請檢查現版或使用備份。')
finally:stop()
