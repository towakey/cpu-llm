src = open('memory_server.py').read()
wave = '''    # #1779: はいって→入って te-form + chain-end いった lookbehind keying — `たべていった`
    # chain-end is movement-dominant (行った); 言った chain-end is rare in episodic input
    # (same discrimination rationale as chain-end ねた/かえった)
    content = content.replace("はいって", "入って")
    content = re.sub(r"([てで])いった", r"\\g<1>行った", content)
    content = re.sub(r"([てで])いく", r"\\g<1>行く", content)
'''
marker = '    # #1778: household device/verb wave'
idx = src.index(marker)
src = src[:idx] + wave + src[idx:]
open('memory_server.py','w').write(src)
print('patch1779 applied')
