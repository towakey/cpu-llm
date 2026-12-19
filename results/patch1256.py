from pathlib import Path
p = Path('memory_server.py')
s = p.read_text()

# 1. post-extraction re-guard in the occurrence frame
old = '''        if occurrence and re.search(r"[^てで][てで].", occurrence_topic):
            occurrence = None'''
assert s.count(old) == 1
new = '''        if occurrence and re.search(r"[^てで][てで].", occurrence_topic):
            occurrence = None
        # adjunct-led compound fusion, post-extraction edition (`家で読み終わった` /
        # `一人で食べ終わった` → scrambled nonsense surface `読みが家で終わった`): the bare
        # exact-concat guard runs on the RAW topic (`家で読み`) and misses; place extraction
        # strips the adjunct only afterwards. re-apply the concatenation guard on the peeled
        # topic — the stem+verb compound is visible only now. genuine place+occurrence
        # (`コンビニで荷物が届いた`) never concatenates into a registered compound stem
        if occurrence and not occurrence.groupdict().get("particle") and (occurrence_topic + occurrence.group("verb")) in OCCURRENCE_COMPOUND_GUARD_SET:
            occurrence = None'''
s = s.replace(old, new, 1)

# 2. composite registration for unregistered X-終わる stems — bare `泳ぎ終わった` corrupts
# into occurrence nonsense `泳ぎが終わった` (the swimming ended?!). composite registration
# owns the correct compound parse like registered 読み終わった/食べ終わった
anchor2 = '    "見逃しました", "見逃した", "寝過ごしました", "寝過ごした",\n)'
assert s.count(anchor2) == 1
stems = ["泳ぎ終わ", "走り終わ", "書き終わ", "聞き終わ", "歌い終わ", "遊び終わ", "働き終わ", "話し終わ"]
entries = []
for st in stems:
    entries.append('    "%sりました", "%sった",' % (st, st))
add2 = '    "見逃しました", "見逃した", "寝過ごしました", "寝過ごした",\n' + \
    '    # unregistered X-終わる completion stems — bare forms corrupted into occurrence\n' + \
    '    # nonsense (`泳ぎ終わった` → `泳ぎが終わった` — the swimming ended?!) because 終わった\n' + \
    '    # is in the occurrence verb lexicon. composite registration owns the compound parse\n' + \
    '\n'.join(entries) + '\n)'
s = s.replace(anchor2, add2, 1)

# 3. occurrence guard stems — same stems in the stem+った surface table
anchor3 = '        "思い当た", "心当た",\n'
assert s.count(anchor3) == 1
s = s.replace(anchor3, anchor3 + '        # unregistered X-終わる stems — adjunct-led forms fuse even when bare composite\n        # registration owns the bare parse; the occurrence split is always nonsense\n        "泳ぎ終わ", "走り終わ", "書き終わ", "聞き終わ", "歌い終わ", "遊び終わ", "働き終わ", "話し終わ",\n', 1)

p.write_text(s)
compile(s, 'x', 'exec')
print('1256 applied')
