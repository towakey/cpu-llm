import sys
f = 'memory_server.py'
src = open(f).read()
start = src.index('def canonicalize_hh_event_input')
func_end = src.index('\n\ndef ', start)
ret_pos = src.rindex('    return content', start, func_end)
lines = [l.rstrip() for l in open('results/patch1817_queue.txt').read().splitlines() if 'replace' in l]
add = []
for l in lines:
    stmt = l.strip()
    if stmt not in src[start:func_end]:
        add.append('    ' + stmt)
block = '\n'.join(add) + '\n'
src = src[:ret_pos] + block + src[ret_pos:]
open(f, 'w').write(src)
print('applied', len(add))
