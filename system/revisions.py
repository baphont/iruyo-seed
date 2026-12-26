"""Every installed OS stores its upstream ancestor and personal tree together."""
import difflib, hashlib, json, os, re, tempfile
from pathlib import Path
from disk import encode,decode

REQUIRED={'init','main.py','desktop.py','services.py','agent.py','supervisor.py'}
def check(tree):
    if not isinstance(tree,dict) or not REQUIRED<=set(tree) or len(tree)>64:
        raise ValueError('系統來源不完整')
    for path,src in tree.items():
        if not re.fullmatch(r'init|[a-z][a-z0-9_]{0,39}\.(py|sh|json|txt)',path):
            raise ValueError('不支援的檔名')
        if not isinstance(src,str) or '\0' in src or len(src)>64000 or src.count('\n')>2400:
            raise ValueError('程式內容不符合限制')
    if len(json.dumps(tree))>240000:raise ValueError('來源太大')
    return tree

def identity(tree):
    return hashlib.sha256(json.dumps(tree,sort_keys=True).encode()).hexdigest()

def version(base,local,sequence):
    if type(sequence)!=int or not 0<=sequence<=10**8:raise ValueError('版次錯誤')
    return dict(base=check(base),local=check(local),sequence=sequence,abi=2)

def bundle(v):
    return encode(b'seed-guest-2',b'',version(v['base'],v['local'],v['sequence']))

def unpack(blob):
    tag,_,v=decode(blob)
    if tag!=b'seed-guest-2' or v['abi']!=2:raise ValueError('版本格式不合')
    return version(v['base'],v['local'],v['sequence'])

def save(path,d):
    tmp=None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
            tmp=Path(f.name)
            f.write(json.dumps(d,ensure_ascii=False).encode());f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
        fd=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(fd)
        finally:os.close(fd)
    finally:
        if tmp:tmp.unlink(missing_ok=True)

def edits(base,changed):
    lines=changed.splitlines(True)
    return [(i,j,lines[a:b]) for tag,i,j,a,b in difflib.SequenceMatcher(
        None,base,lines,autojunk=False).get_opcodes() if tag!='equal']

def merge_file(base,mine,new):
    if mine==new or new==base:return mine
    if mine==base:return new
    if None in (base,mine,new):raise ValueError('新增或刪除衝突')
    lines=base.splitlines(True)
    a=edits(lines,mine);b=edits(lines,new)
    combined=list(a)
    for patch in b:
        if patch in a:continue
        i,j,_=patch
        for x,y,_ in a:
            overlap=max(x,i)<min(y,j)
            # At a boundary the order of insertions can change the meaning.
            if overlap or (x==y and i<=x<=j) or (i==j and x<=i<=y):
                raise ValueError('同一段被修改')
        combined.append(patch)
    for i,j,repl in sorted(combined,reverse=True):lines[i:j]=repl
    return ''.join(lines)

def integrate(current,release):
    if release.get('abi')!=2 or release.get('sequence',0)<=current['sequence']:
        raise ValueError('需要相容的較新版')
    old,mine,new=current['base'],current['local'],check(release['tree'])
    conflicts=[];merged={}
    for n in sorted(set(old)|set(mine)|set(new)):
        try:s=merge_file(old.get(n),mine.get(n),new.get(n))
        except ValueError:conflicts.append(n);continue
        if s is not None:merged[n]=s
    if conflicts:raise ValueError('保留現版，修改衝突：'+'、'.join(conflicts))
    return version(new,merged,release['sequence'])

def diff(old,new):
    lines=[]
    for n in sorted(set(old)|set(new)):
        lines.extend(difflib.unified_diff(old.get(n,'').splitlines(),new.get(n,'').splitlines(),
                    'current/'+n,'candidate/'+n,lineterm=''))
    return lines or ['本次只有官方基底更新。']

def apply(tree,changes):
    res=dict(tree)
    if not isinstance(changes,list) or len(changes)>64:raise ValueError('修改數量異常')
    for change in changes:
        n,old,new=(change[k] for k in ('path','before','after'))
        if not all(isinstance(x,str) for x in (n,old,new)):raise ValueError('修補格式錯誤')
        if n not in res and old=='':res[n]=new
        elif old and res.get(n,'').count(old)==1:res[n]=res[n].replace(old,new,1)
        else:raise ValueError('請提供唯一原文 '+n)
    return check(res)

class Store:
    def __init__(self,disk,folder):
        self.disk=disk
        self.path=Path(folder)/'draft.json'
        self.draft=None
        if self.path.exists():
            try:self.draft=json.loads(self.path.read_text('utf8'))
            except (ValueError,OSError):pass
    def read(self,name='SYSTEM'):return unpack(self.disk.read(name))
    def stage(self,current,v,kind,**args):
        draft=dict(parent=identity(current),value=v,kind=kind,**args)
        save(self.path,draft);self.draft=draft
        return identity(v)
    def candidate(self):
        d=self.draft
        if not d or d['parent']!=identity(self.read()):raise ValueError('無適用草稿，現版可能已更換')
        return unpack(bundle(d['value']))
    def commit(self,token):
        v=self.candidate()
        if not token or identity(v)!=token:raise ValueError('請重做試跑')
        self.disk.install(bundle(v))
        self.clear()
    def clear(self):
        self.path.unlink(missing_ok=True);self.draft=None
