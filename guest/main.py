"""Editable main window and event handling; F4 is the recovery key."""
import sys,os,json
import desktop,services,agent

assert os.getuid()==1000
screen=desktop.Screen()
view='home'
mx,my=1242,780
def draw():
    screen.render(view,services.snapshot(),mx,my)
draw()
if '--check' in sys.argv:
    agent.check()
    for view in ('status','home'):draw()
    print('SELFTEST')
    sys.exit()
print('READY')
for line in sys.stdin:
    k,mx,my=json.loads(line)
    target=screen.click(mx,my) if k==272 else {59:'home',60:'status',68:'off'}.get(k)
    if target=='off':break
    if target:view=target
    draw()
    print('DRAW '+view)
