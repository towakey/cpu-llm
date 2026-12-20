# #1438: 実は/本当は filler in correction inputs (`いや、実は一人で見た`) — write-ack lying
# corruption (scan 972): the filler defeats every correction arm's fragment regex, the
# input falls through to an independent objectless write with junk stem key (`見`) while
# the correction target survives. 実は is the highest-frequency correction filler and
# content-free — strip right after raw_rest extraction, same pattern as そうじゃなくて
from pathlib import Path
p = Path("memory_server.py")
text = p.read_text()
old = '''    raw_rest = normalize_te_negative(prefix.group("rest").strip())
    # `そうじゃなくてX` — the そう points at the prior statement; it is not the negative object.'''
new = '''    raw_rest = normalize_te_negative(prefix.group("rest").strip())
    # 実は/本当は correction fillers (#1438): content-free modality openers — unstripped
    # they defeat every fragment regex and the input falls through to a junk-key
    # objectless write while the correction target survives (write-ack lying)
    raw_rest = re.sub(r"^(?:実は|本当は|ほんとは)[、]?", "", raw_rest)
    # `そうじゃなくてX` — the そう points at the prior statement; it is not the negative object.'''
assert old in text, "anchor missing"
text = text.replace(old, new, 1)
p.write_text(text)
print("patch1438 applied")
