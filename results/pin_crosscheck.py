"""pin-cross-check: verify staged keys don't violate pin inventory.
usage: python3 pin_crosscheck.py <keys-file>  (tsv: key\ttarget\tinput)
extracts unchanged-guards from test_server_event_memory.py and flags any
key that would convert a pinned input."""
import re, sys

def pins():
    src = open('/home/ubuntu/repos/cpu-llm/test_server_event_memory.py').read()
    guards = re.findall(r'canonicalize_hh_event_input\("([^"]+)"\) == "([^"]+)"', src)
    return guards

def check(keys_file):
    rows = [l.rstrip('\n').split('\t') for l in open(keys_file) if l.strip()]
    guard_list = pins()
    violations = []
    for k, t, inp in rows:
        for ginp, gexpect in guard_list:
            # if pin input contains the key string, key would fire inside it
            if k in ginp:
                # simulate: would conversion change the pinned output?
                if ginp.replace(k, t) != gexpect:
                    violations.append((k, t, ginp, gexpect))
    return violations

if __name__ == '__main__':
    viol = check(sys.argv[1])
    print(f'pin violations: {len(viol)}')
    for v in viol:
        print('VIOLATION: key', v[0], '->', v[1], '| fires in pinned input:', v[2])
    sys.exit(1 if viol else 0)
