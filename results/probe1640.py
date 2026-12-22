# #1640 sizing: upstream object pre-pass conversion — if えいが→映画 (and other common
# objects) convert at parse entry, the drop-wo auxiliary/chain gaps close wholesale
# instead of frame-by-frame whack-a-mole. risk assessment probe: what currently depends
# on hh objects staying hh
import sys
sys.path.insert(0, '.')
import memory_server as srv
# inventory of hh-verbatim surfaces that pins might rely on — search test file for hh expectations
import re
fx = open('test_server_event_memory.py').read()
hh_expectations = re.findall(r'"([^"]*(?:えいが|ほん|けーき)[^"]*)"', fx)
print('fixture strings containing hh objects:', len(hh_expectations))
for s in sorted(set(hh_expectations))[:20]:
    print(' ', s)
