"""This file is immutable; it runs before switching into the editable session."""
import os,sys,resource,ctypes
if ctypes.CDLL(None).prctl(38,1,0,0,0)!=0:raise SystemExit(77)
os.setgroups([])
os.setgid(1000)
os.setuid(1000)
os.umask(0o077)
for key,value in [(resource.RLIMIT_NPROC,48),(resource.RLIMIT_CORE,0),
                  (resource.RLIMIT_AS,384*1024*1024),(resource.RLIMIT_FSIZE,8*1024*1024)]:
    resource.setrlimit(key,(value,value))
if '--metric' in sys.argv:os.execv(sys.executable,[sys.executable,'-IB','/system/assertions.py',sys.argv[-1]])
os.execv('/bin/sh',['sh','init',*sys.argv[1:]])
