"""Editable user-space entry. Rescue and update policy live outside this layer."""
import os,sys
os.execv(sys.executable,[sys.executable,'-EBsu','main.py',*sys.argv[1:]])
