from pathlib import Path
p = Path('memory_server.py')
src = p.read_text()

# vague-time correction closure: the verb-change family gates on
# `len(stored_event_dates(x)) == 1` — exactly-one-date as the ambiguity test. vague-time
# events (`子供の頃泳いだ`) and bare undated writes carry NO dates, so `いや、走った` after
# them acked while the original survived and the input wrote timeless beside it — the
# #1276 corruption class in undated shape. the rewrite machinery is surface-based and
# already tolerates None dates (`dates[-1] if dates else None`); zero dates means exactly
# one undated instance — inherently unambiguous. relax the five verb-change-family gates
# (chain restatement, object→intransitive, movement↔intransitive both directions, bare
# intransitive) from `== 1` to `<= 1`. redate/time-correction arms keep `== 1` — a
# redate genuinely needs a resolvable date on both sides
count = 0
for needle in (
    'and len(stored_event_dates(ci_adj)) == 1\n',
    'and "て" not in it_adjacent and not event_is_negative(it_adjacent) and len(stored_event_dates(it_adjacent)) == 1:',
    'and len(stored_event_dates(it_adjacent)) == 1 and not re.search(xm_quantity, it_adjacent):',
    'and not past_action_surface_match(it_input_rest, it_adj_stem_action) and len(stored_event_dates(it_adjacent)) == 1:',
):
    n = src.count(needle)
    assert n >= 1, 'missing: ' + needle[:60]
    src = src.replace(needle, needle.replace(' == 1', ' <= 1'))
    count += n
assert count >= 5, f'only {count} replacements'
p.write_text(src)
print(f'#1400 patched ({count} gates)')
compile(src, 'memory_server.py', 'exec')
print('compiles')
