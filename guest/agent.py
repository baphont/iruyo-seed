"""Maintainable pre-flight checks. Independent core checks still run."""
from pathlib import Path
import services
def check():
    assert Path('init').is_file()
    for p in Path('.').glob('*.py'):
        compile(p.read_text('utf8'),p.name,'exec')
    values=services.snapshot()
    assert values['cpu']>=1 and values['memory']>0
