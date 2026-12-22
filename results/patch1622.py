# #1622: あす (casual hh 明日) registration — unregistered hh writes fused it into junk
# topics (`あす映画`) — write-ack lying. homophone-free in practice (casual 明日 reading
# dominant). bare ねんまつ/げつまつ compounds stay excluded: 年末 pin lesson 28 deliberate
# non-registration, 月末 composite is a uniform kanji-level design gap
src = open('memory_server.py').read()

old1 = '"きのう", "きょう", "あした", "あさって",'
new1 = '"きのう", "きょう", "あした", "あす", "あさって",'
assert src.count(old1) == 1, 'anchor1 ' + str(src.count(old1))
src = src.replace(old1, new1, 1)

old2 = '''    if time_word == "すこしまえ":
        return "少し前"'''
new2 = '''    if time_word == "すこしまえ":
        return "少し前"
    if time_word == "あす":
        return "明日"'''
assert src.count(old2) == 1, 'anchor2 ' + str(src.count(old2))
src = src.replace(old2, new2, 1)
open('memory_server.py','w').write(src)
print('applied')
