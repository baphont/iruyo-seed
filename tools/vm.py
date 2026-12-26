"""Linux build and launch. Only assembles data, never executes editable guest code."""
import argparse,hashlib,json,os,shutil,socket,subprocess as sp,sys,tempfile,time
from pathlib import Path
sys.path.insert(0,str(Path('system').resolve()))
from revisions import apply,version,save,check,unpack
from disk import Disk
p=argparse.ArgumentParser()
p.add_argument('mode',choices=['run','test','release'])
p.add_argument('edition',choices=['core','studio','local'])
p.add_argument('--ram-test',action='store_true')
p.add_argument('--online',action='store_true')
p.add_argument('--update',nargs=2,metavar=('FILE','SHA256'))
p.add_argument('--sequence',type=int,default=2)
a=p.parse_args()
ed=a.edition
test=a.mode=='test'
if a.online and (test or ed=='local'):p.error('network unavailable')
root=Path(os.environ['SEED_RUNTIME']).resolve()
rt=root/'offline' if ed=='local' else root
if a.ram_test and (not test or ed!='local'):p.error('local test only')
out=root/('check-'+ed+('-ram' if a.ram_test else '') if test else ed)
out.mkdir(exist_ok=True)
tree={n.name:n.read_text('utf8') for n in Path('guest').iterdir() if n.is_file() and not n.name.startswith('.')}
if ed=='studio':tree=apply(tree,json.loads(Path('system/dashboard.json').read_text())['edits'])
if ed=='local':
    tree['panel.py']="def metric(seconds):\n    return str(seconds)+' 秒'\n"
    tree['desktop.py']="import panel\n"+tree['desktop.py'].replace('        if view==',"""        self.text(62,391,'開機時間',19,'087f78',True)
        self.text(62,454,panel.metric(s['seconds']),42,'163a51',True)
        if view==""")
check(tree)
if a.mode=='release':
    target=out/('update-%d.json'%a.sequence)
    if target.exists():raise FileExistsError(target)
    save(target,dict(abi=2,edition=ed,sequence=a.sequence,tree=tree))
    print(target,hashlib.sha256(target.read_bytes()).hexdigest());sys.exit()

def build(folder):
    disk=Disk(folder)
    if not disk.path.exists():disk.create(b'seed-guest-2',b'',version(tree,tree,1))
    data=folder/'data.ext4'
    if not data.exists():
        with data.open('xb') as f:f.truncate(512<<20 if test else 20<<30)
        sp.run(['mkfs.ext4','-q','-F','-m','0',data],check=True)
    base=tmp/'overlay'
    system=base/'system'
    system.mkdir(parents=True)
    for n in ('ui.py','drop.py','auth.py','assertions.py','disk.py','local.py','revisions.py','manager.py','dashboard.json','device.qr'):
        shutil.copyfile(Path('system')/n,system/n)
    if test:(system/'testing').touch()
    (system/'edition').write_text(ed)
    shutil.copyfile('system/init',base/'init')
    (base/'init').chmod(0o755)
    if test and ed=='core' and not a.update:
        (system/'update.json').write_text(json.dumps(dict(abi=2,edition=ed,sequence=2,tree=dict(tree,**{'about.txt':'v2'}))))
    if a.update:
        f,h=a.update
        if Path(f).stat().st_size>1048576:raise ValueError('update too large')
        b=Path(f).read_bytes()
        if hashlib.sha256(b).hexdigest()!=h.lower():raise ValueError('SHA256 mismatch')
        (system/'update.json').write_bytes(b)
    if ed=='local':
        lib=base/'opt/llama'
        lib.mkdir(parents=True)
        for n in 'llama-completion libggml-base.so.0 libggml.so.0 libllama.so.0 libggml-cpu-x64.so libggml-cpu-haswell.so'.split():
            shutil.copyfile(Path(os.environ['LLAMA_DIR'])/n,lib/n)
        for n in 'libssl.so.3 libcrypto.so.3 libgcc_s.so.1 libm.so.6 libgomp.so.1 libstdc++.so.6'.split():
            shutil.copyfile(Path('/lib/x86_64-linux-gnu')/n,lib/n)
        (lib/'llama-completion').chmod(0o755)
    initrd=tmp/'initrd'
    with initrd.open('wb') as dest,(rt/'runtime.gz').open('rb') as src:
        shutil.copyfileobj(src,dest)
        sp.run(['bash','-o','pipefail','-c','find . -print0 | cpio --null -o --quiet -H newc --owner=0:0 | gzip -1'],cwd=base,stdout=dest,check=True)
    return [disk.path,data]+([Path(os.environ['MODEL_IMAGE'])] if ed=='local' else [])

def boot(tmp,drives,repeat=False):
    log=tmp/'serial'
    log.write_bytes(b'')
    ctl=tmp/'qmp'
    ctl.unlink(missing_ok=True)
    kvm=os.access('/dev/kvm',os.W_OK)
    cmd=[os.getenv('SEED_QEMU','qemu-system-x86_64'),'-machine','pc','-accel','kvm' if kvm else 'tcg',
        '-cpu','host' if kvm else 'max','-m','8192','-smp','4','-nodefaults','-no-reboot','-nic','none',
        '-device','VGA','-usb','-device','usb-tablet','-display','none' if test else 'gtk',
        '-kernel',rt/'linux','-initrd',tmp/'initrd','-append','console=ttyS0,115200 rdinit=/init panic=1 quiet fbcon=nodefer',
        '-serial','file:'+str(log),'-qmp',f'unix:{ctl},server=on,wait=off']
    if a.online:cmd+=['-netdev','user,id=nat','-device','e1000,netdev=nat,romfile=']
    if os.getenv('SEED_DATA'):cmd+=['-L',os.environ['SEED_DATA']]
    if os.getenv('SEED_BIOS'):cmd+=['-bios',os.environ['SEED_BIOS']]
    for i,f in enumerate(drives):
        serial=['SEED-OS02','SEED-DATA02','SEED-MODELS'][i]
        cmd+=['-drive',f'file={f},format=raw,if=none,id=d{i}'+(',readonly=on' if i==2 else ''),
              '-device',f'virtio-blk-pci,drive=d{i},serial={serial},romfile=']
    proc=sp.Popen(cmd,stdin=sp.DEVNULL)
    if not test:sys.exit(proc.wait())
    def logs():return log.read_text(errors='replace')
    cursor=0
    def wait(marker,timeout=60):
        nonlocal cursor
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            data=logs()
            pos=data.find(marker,cursor)
            if pos>=0:
                cursor=pos+len(marker);print(ed,marker,flush=True);return
            if proc.poll()!=None:break
            time.sleep(.1)
        raise RuntimeError(marker+' '+logs()[-1600:])
    try:
        wait('DESKTOP_READY')
        monitor=socket.socket(socket.AF_UNIX)
        monitor.settimeout(20);monitor.connect(str(ctl))
        stream=monitor.makefile('rb')
        def qmp(command,**args):
            monitor.sendall((json.dumps(dict(execute=command,arguments=args))+'\n').encode())
            while True:
                ev=json.loads(stream.readline())
                if 'error' in ev:raise ValueError(ev)
                if 'return' in ev:return
        qmp('qmp_capabilities')
        def key(k):
            qmp('send-key',keys=[dict(type='qcode',data=k)],**{'hold-time':55});time.sleep(.18)
        def snap(n):
            time.sleep(.3)
            qmp('screendump',filename=str(out/(n+'.png')),format='png')
        if repeat:
            snap('reboot')
            key('f4');wait('MAINT')
            if ed=='core' and not a.update:
                key('u');wait('STAGED');key('f8');wait('TRIAL');key('f9');wait('INSTALLED');wait('DESKTOP_READY')
                state=unpack(Disk(tmp).read('SYSTEM'))
                assert state['sequence']==2 and state['local']['about.txt']=='v2'
                assert 'diagnostics' in state['local']['main.py']
                print('MERGE_PRESERVED')
                key('f4');wait('MAINT')
            key('b');key('ret');wait('RESTORED BACKUP');wait('DESKTOP_READY')
            if ed=='core' and not a.update:
                key('f4');wait('MAINT');key('r');key('ret');wait('RESTORED FACTORY');wait('DESKTOP_READY')
        elif ed=='studio':
            key('f3');wait('DRAW diagnostics');snap('diagnostics')
        else:
            snap('before');key('f4');wait('MAINT');snap('maintenance')
            key('f5');wait('OFFLINE')
            if a.ram_test:key('tab')
            key('f7');wait('STAGED',480);snap('diff')
            key('f8');wait('TRIAL');snap('trial')
            key('f9');wait('INSTALLED');wait('DESKTOP_READY')
        key('f10');wait('DATA_UNMOUNTED');proc.wait(timeout=15)
    finally:
        if proc.poll() is None:proc.kill();proc.wait()
        with (out/'results.txt').open('a') as f:f.write(logs())
with tempfile.TemporaryDirectory() as name:
    tmp=Path(name)
    if test:(out/'results.txt').write_text('')
    if not test:
        # Persistent disk set, temporary overlay.
        import fcntl
        lock=(out/'lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    drives=build(tmp if test else out)
    boot(tmp,drives)
    if test and ed!='studio':
        disk=Disk(tmp)
        now=unpack(disk.read('SYSTEM'))['local']
        assert now!=tree and unpack(disk.read('BACKUP'))['local']==tree
        if ed=='local':
            print(now['panel.py'])
            (out/'generated.txt').write_text(now['panel.py'])
        boot(tmp,drives,True)
        assert disk.read('SYSTEM')==disk.read('FACTORY')
        print('REBOOT + ROLLBACK OK')
