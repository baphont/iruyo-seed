"""Exercise the model function inside an unprivileged, isolated child."""
from pathlib import Path
import ast,sys,os
assert os.getuid()==1000
assert not any(os.access(f,os.R_OK) for f in ('/var/seed/account','/var/seed/jobs','/dev/vda','/dev/vdb'))
code=Path('panel.py').read_text()
tree=ast.parse(code)
for node in ast.walk(tree):
    if isinstance(node,(ast.Import,ast.ImportFrom,ast.Global,ast.Nonlocal)):raise ValueError('unsupported')
    if isinstance(node,ast.Attribute) and node.attr not in ('format','zfill'):raise ValueError('unsupported attribute')
env={'__builtins__':dict(divmod=divmod,str=str,int=int,round=round,float=float)}
exec(compile(tree,'panel.py','exec'),env)
cases={'UPTIME':[(0,'00:00:00'),(73,'00:01:13'),(3661,'01:01:01'),(90061,'25:01:01'),(360000,'100:00:00')],
       'RAM':[(0,'0.00 GiB'),(512,'0.50 GiB'),(1536,'1.50 GiB'),(25600,'25.00 GiB'),(1025,'1.00 GiB')]}
for n,s in cases[sys.argv[-1]]:
    if env['metric'](n)!=s:raise ValueError('wrong result')
print('METRIC_OK')
