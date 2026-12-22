# #1630: daypart long-tail residue — detector scan junk class closure by conservative
# reject. two sub-shapes: bare-only corrupting (日中/終日/昼前/夕刻/黄昏/朝一 — their
# に-forms parse fine, keep the に exemption like 月末) and fully-corrupting
# (夕方ごろ/夜更け/明け方ごろ — に-forms mangle too, reject delimited like 半ば)
src = open('memory_server.py').read()
old = '''    if re.match(r"^(?:半ばごろ|半ば|中頃|宵)(?![はごの]|頃)", normalized):
        return None'''
new = '''    if re.match(r"^(?:半ばごろ|半ば|中頃|宵|夜更け|明け方ごろ|夕方ごろ)(?![はごの]|頃)", normalized):
        return None
    # bare-only corrupting dayparts: に-forms parse (`昼前に`/`日中に` inverted-truthful or
    # `夜中に` today-conversion), so keep the に exemption — same shape as 月末
    if re.match(r"^(?:日中|終日|昼前|夕刻|黄昏|朝一)(?![に、はごの]|頃)", normalized):
        return None'''
assert src.count(old) == 1, 'anchor'
src = src.replace(old, new, 1)
open('memory_server.py','w').write(src)
print('applied')
