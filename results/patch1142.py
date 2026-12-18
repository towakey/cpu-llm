from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''        for adv in ("ばっかり", "ばっか", "なんか", "なんて", "くらい", "ぐらい", "こそ", "すら", "さえ", "しか", "など", "ほんと", "マジ", "めちゃ", "すごく", "とか", "だけ"):
            if parsed and parsed[0].endswith(adv) and len(parsed[0]) > len(adv) and parsed[0][:-len(adv)] in parsed[1]:
                parsed = (parsed[0][:-len(adv)], parsed[1])
                break
    return parsed'''
new='''        for adv in ("ばっかり", "ばっか", "なんか", "なんて", "くらい", "ぐらい", "こそ", "すら", "さえ", "しか", "など", "ほんと", "マジ", "めちゃ", "すごく", "とか", "だけ"):
            if parsed and parsed[0].endswith(adv) and len(parsed[0]) > len(adv) and parsed[0][:-len(adv)] in parsed[1]:
                parsed = (parsed[0][:-len(adv)], parsed[1])
                break
    if parsed and re.match(r"^(?:毎日|毎朝|毎晩|毎週|毎月)", parsed[0]):
        # freq-prefixed episodic writes (`毎日走った`/`毎日映画を見た`) are past-habitual
        # statements outside the supported habitual frames (progressive てる/している forms
        # only) — the object/intransitive frames fused the frequency word into the topic
        # (`毎日走った` wrote `毎日を走った` keyed under the fake object `毎日`, chain input
        # fused `毎日映画`), a write-ack lying corruption. honest-None until a past-habitual
        # frame exists
        return None
    return parsed'''
assert s.count(old)==1
s=s.replace(old,new,1)
p.write_text(s)
print('patch1142 applied')
