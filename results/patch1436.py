# #1436: polite masu-form plan correction inputs (`いや、父と泳ぎます`) — honest-None
# register gap (scan 967). normalize masu inputs to dictionary form before the fragment
# regex: godan i-stem inversion via MASU_GODAN_DICTIONARY_ENDINGS. wrong inversions
# (ichidan stems like 見ます→見む) simply fail the structure comparison and stay
# honest-None — no corruption risk, godan majority covered
from pathlib import Path
import re as _re
p = Path("memory_server.py")
text = p.read_text()
old = '''            plan_in_time = event_time_prefix(raw_rest)
            plan_in_body = raw_rest[len(plan_in_time):] if plan_in_time else raw_rest
            plan_frag = re.fullmatch'''
new = '''            plan_in_time = event_time_prefix(raw_rest)
            plan_in_body = raw_rest[len(plan_in_time):] if plan_in_time else raw_rest
            # polite register normalization (#1436): 泳ぎます→泳ぐ — godan i-stem inversion.
            # wrong inversions on ichidan stems (見ます→見む) fail the comparison and stay
            # honest-None — no corruption risk, the godan majority is covered
            _pmasu = _re_unused = None
            _pmasu_m = re.fullmatch(r"(?P<head>[^をはがにへでと、。]{0,15}?(?:に|で|と|へ)?)(?P<stem>[^をはがにへでと、。]{1,12}?)(?P<irow>[いきぎしちにびみり])ます(?P<period>[。]?)", plan_in_body)
            if _pmasu_m and _pmasu_m.group("irow") in MASU_GODAN_DICTIONARY_ENDINGS:
                plan_in_body = _pmasu_m.group("head") + _pmasu_m.group("stem") + MASU_GODAN_DICTIONARY_ENDINGS[_pmasu_m.group("irow")] + _pmasu_m.group("period")
            plan_frag = re.fullmatch'''
assert old in text, "anchor missing"
text = text.replace(old, new, 1)
p.write_text(text)
print("patch1436 applied")
