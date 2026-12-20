# #1450: bare progressive query synthetic-freq contamination — the habitual-probe path
# prepends 毎日 to parse bare progressive queries (`歩いてる？`), but the synthetic
# frequency stayed in the query surface. against bare progressive memories the
# habitual-strip gate never opens (it requires the MEMORY to carry the freq), and the
# flat comparison then mismatched on the synthetic prefix — neutral fallback while the
# memory existed (verb-dependent visibility: で-euphony verbs escaped the probe regex).
# the prepended freq is purely synthetic — strip it back off; the matcher's habitual
# freq-strip already handles the habitual-memory direction by design
from pathlib import Path
p = Path("memory_server.py")
text = p.read_text()
old1 = '''                    if re.search(r"(?:てる|ている|てます|ています|してます|します|んでる|ってる|いでる|いてる)$", body):
                        habitual_probe = parse_event_write("毎日" + body)
                        if habitual_probe and habitual_probe[0] == topic:
                            return habitual_probe[0], habitual_probe[1], explicit_time'''
new1 = '''                    if re.search(r"(?:てる|ている|てます|ています|してます|します|んでる|ってる|いでる|いてる)$", body):
                        habitual_probe = parse_event_write("毎日" + body)
                        if habitual_probe and habitual_probe[0] == topic:
                            return habitual_probe[0], habitual_probe[1][len("毎日"):], explicit_time'''
assert old1 in text, "anchor1 missing"
assert text.count(old1) == 1
text = text.replace(old1, new1, 1)
old2 = '''    if re.search(r"(?:てる|ている)$", probe):
        habitual_probe = parse_event_write("毎日" + probe)
        if habitual_probe:
            return habitual_probe[0], habitual_probe[1], explicit_time'''
new2 = '''    if re.search(r"(?:てる|ている)$", probe):
        habitual_probe = parse_event_write("毎日" + probe)
        if habitual_probe:
            return habitual_probe[0], habitual_probe[1][len("毎日"):], explicit_time'''
assert old2 in text, "anchor2 missing"
assert text.count(old2) == 1
text = text.replace(old2, new2, 1)
p.write_text(text)
print("patch1450 applied")
