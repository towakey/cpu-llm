src = open('memory_server.py').read()
# bare-negative conversions at the end of the conversion block (before return)
import re
m = re.search(r'(    for hh_vehicle, kanji_vehicle in \(.+?\n(?:.+\n)*?)    return content\n', src)
assert m, 'vehicle loop end not found'
wave = '''    # #1728: bare unambiguous negative verb forms — correction inputs are typically
    # objectless (`いや、たべなかった` refers to discourse). keyed loops upstream
    # already consumed object-marked forms
    # NOTE: み-negative bare conversions deliberately EXCLUDED — み-nouns (休み/痛み)
    # end in み and 休みなかった/痛みなかった are existence negatives of the noun,
    # not 見なかった — converting reintroduces the pinned game961 corruption exactly.
    # たべ/のむ have no such noun class (たべもの/のみもの don't precede なかった)
    for bare_hh, bare_kanji in (
        ("たべなかった", "食べなかった"), ("たべない", "食べない"),
        ("のまなかった", "飲まなかった"), ("のまない", "飲まない"),
    ):
        content = content.replace(bare_hh, bare_kanji)
'''
src = src[:m.end()-len('    return content\n')] + wave + src[m.end()-len('    return content\n'):]
open('memory_server.py','w').write(src)
print('patch1728 applied')
