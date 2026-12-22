# #1717: uniform hh canonicalization — the deep-arc fix.
# extract the conversion pre-pass from parse_event_write into canonicalize_hh_event_input
# and apply it at the query cascade entry, so every downstream query parser sees canonical
# kanji verb forms. iso-validated: full event suite false 5 (environmental baseline only)
lines = open('memory_server.py').readlines()
assert lines[5916].startswith('def parse_event_write(content):'), lines[5916]
# find the seasonal logic start dynamically (line numbers shift with edits)
seasonal_idx = None
for i in range(5917, len(lines)):
    if 'seasonal = SEASONAL_COMPOUND_RE.match' in lines[i]:
        seasonal_idx = i
        break
assert seasonal_idx, 'seasonal logic not found'
block = lines[5917:seasonal_idx]
new_func = ['def canonicalize_hh_event_input(content):\n',
            '    # meaning-preserving hh→kanji conversion pre-pass, extracted from parse_event_write\n',
            '    # so the query path can canonicalize uniformly (the deep-arc fix). all conversions\n',
            '    # are keyed/indiscriminate-safe per the collision enumeration discipline; idempotent\n',
            '    # by construction (hh sources never appear in kanji targets)\n']
new_func.extend(block)
new_func.append('    return content\n')
new_func.append('\n\n')
out = lines[:5916]
out.extend(new_func)
out.append('def parse_event_write(content):\n')
out.append('    content = canonicalize_hh_event_input(content)\n')
out.extend(lines[seasonal_idx:])
src = ''.join(out)
# insert the cascade canonicalization
anchor = '''                    c = re.sub(r"[?？]{2,}$", "？", c)'''
assert src.count(anchor) == 1
new = '''                    # uniform hh canonicalization (deep-arc fix): the write pre-pass conversions
                    # are meaning-preserving and idempotent, so applying them at the cascade entry
                    # lets every downstream query parser (verification/cancellation/count/adjunct)
                    # see canonical kanji verb forms. write parsing is unaffected — parse_event_write
                    # applies the same conversions itself and the operation is idempotent
                    c = canonicalize_hh_event_input(c)
                    c = re.sub(r"[?？]{2,}$", "？", c)'''
src = src.replace(anchor, new, 1)
open('memory_server.py','w').write(src)
print('patch1717 applied — uniform conversion')
