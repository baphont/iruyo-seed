"""Local chat routes a request to a distinct coding model. No services or keys."""
import textwrap,os,subprocess as sp,re,time
from pathlib import Path
TASKS={
 'UPTIME':('seconds','Convert nonnegative integer seconds to an HH:MM:SS string. Hours may exceed 24. Pad each part to at least two digits, e.g. 3723 becomes 01:02:03.'),
 'RAM':('mib','Convert available memory from integer MiB to GiB dividing by 1024. Return a string with exactly two decimal places and suffix " GiB". Example: 1536 becomes "1.50 GiB".')
}
GOALS=['主視窗幫我把開機到現在的秒數改成時分秒，超過一天也照算。','把可用記憶體改成 GiB 顯示，保留兩位小數。']

def run(template,model,bin,uid,cancel,limit):
    flags=['--offline','--no-display-prompt','--no-conversation','--no-escape','--simple-io','--color','off',
           '-m',model,'-t','3','-c','2048','-n',str(limit),'--temp','0','-s','17','-p',template]
    proc=sp.Popen([bin+'/llama-completion',*flags],stdout=sp.PIPE,stdin=sp.DEVNULL,stderr=sp.DEVNULL,
        env={'LD_LIBRARY_PATH':bin,'HOME':'/tmp','LANG':'C.UTF-8'},cwd='/tmp',
        **(dict(user=uid,group=uid,extra_groups=[]) if uid else {}))
    until=time.monotonic()+150
    try:
        while time.monotonic()<until:
            if cancel.is_set():raise ValueError('已暫停')
            try:output,_=proc.communicate(timeout=.3);break
            except sp.TimeoutExpired:pass
        else:raise ValueError('本機模型逾時')
        if proc.returncode:raise ValueError('本機推理未完成')
    finally:
        if proc.poll() is None:proc.kill();proc.wait()
    return output.decode('utf8','replace').split('<|im_end|>')[0].split('[end of text]')[0].rstrip()

def plan(goal,cancel,model='/models/chat.gguf',bin='/opt/llama',uid=1002):
    prompt=('<|im_start|>system\nClassify the user request as UPTIME (time, hours, minutes, seconds), RAM (memory) or OTHER. Output the label only.<|im_end|>\n'
        '<|im_start|>user\n顯示系統運作了幾個小時<|im_end|>\n<|im_start|>assistant\nUPTIME<|im_end|>\n'
        '<|im_start|>user\n換背景<|im_end|>\n<|im_start|>assistant\nOTHER<|im_end|>\n'
        '<|im_start|>user\n可用記憶體換算容量單位<|im_end|>\n<|im_start|>assistant\nRAM<|im_end|>\n'
        '<|im_start|>user\n'+goal.replace('<|','< |')+
        ' /no_think<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n')
    label=run(prompt,model,bin,uid,cancel,12).strip().upper()
    if Path('/system/testing').exists():print('LABEL',repr(label))
    label={'時間':'UPTIME','記憶體':'RAM','其他':'OTHER'}.get(label.strip('「」。'),label)
    if label not in TASKS:raise ValueError('聊天模型無法判斷需求，請改用時間或記憶體任務')
    param,task=TASKS[label]
    return dict(label=label,path='panel.py',param=param,goal=task)

def generate(order,previous,feedback,cancel,model='/models/coder.gguf',bin='/opt/llama',uid=1002):
    question=('Complete one Python function. '+order['goal']+
        '\nBuiltins only. No imports. Only output the indented Python function body, no markdown.'
        + ('\nYour last attempt:\n'+previous[:500]+'\nCheck failed: '+feedback[:250] if feedback else ''))
    prefix='def metric('+order['param']+'):\n'
    template=('<|im_start|>system\nYou are a Python code completion engine.<|im_end|>\n<|im_start|>user\n'+
        question.replace('<|','< |')+'<|im_end|>\n<|im_start|>assistant\n'+prefix+'    ')
    raw=run(template,model,bin,uid,cancel,220)
    body=textwrap.dedent('    '+raw.split('```')[0].rstrip()).strip()
    if body.startswith('import ') or not body:raise ValueError('未取得有效函式')
    return prefix+textwrap.indent(body,'    ')+'\n',raw
