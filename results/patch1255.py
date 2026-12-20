from pathlib import Path
p = Path('memory_server.py')
s = p.read_text()
old = '    if len(topic) >= 4 and topic.endswith("さんと"):\n        return None\n'
assert s.count(old) == 1
new = '''    if len(topic) >= 4 and topic.endswith("さんと"):
        return None
    # adjunct-led compound fusion (`昨日母と読み終わった` → junk key `母と読み` + nonsense
    # surface `母と読みが終わった` — write-ack lying): the occurrence/completion frames split
    # the compound at the adjunct boundary when a companion leads, fusing person+と+stem into
    # one fake object noun. no real object noun opens with person+と — the truthful parse
    # (companion adjunct + compound completion) is beyond the current frames, so honest-None
    # is the strict improvement. simple intransitives (`母と寝た`) never produce this shape
    for companion_word in EVENT_COMPANION_WORDS:
        if topic.startswith(companion_word + "と") and len(topic) > len(companion_word) + 1:
            return None
'''
s = s.replace(old, new, 1)
p.write_text(s)
compile(s, 'x', 'exec')
print('1255 applied')
