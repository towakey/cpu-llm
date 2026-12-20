# #1451: copula/state event date-verification gap — `今日雨だった？` echoed
# `昨日雨だった` because the state-surface comparison matched time-stripped rests with
# no date check, while movement/object events verify dates by pinned contract
# (game1089). same explicit_time_date_ok() gate as the neighboring comparisons;
# timeless bare queries (`雨だった？`) still echo — the gate passes when no explicit
# time is asked
from pathlib import Path
p = Path("memory_server.py")
text = p.read_text()
old = '''        if state_surface and event_rest == query_rest:
            return True'''
new = '''        if state_surface and event_rest == query_rest and explicit_time_date_ok():
            return True'''
assert old in text, "anchor missing"
assert text.count(old) == 1
text = text.replace(old, new, 1)
p.write_text(text)
print("patch1451 applied")
