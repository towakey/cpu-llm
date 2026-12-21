src = open('memory_server.py').read()

# movement hiragana closure: extend MOVEMENT_PAST_ACTIONS with hiragana variants and
# canonicalize in construction. あった excluded (会った/あった existence homophone — same
# boundary as the intransitive arc). destinations canonicalize through the existing
# EVENT_TOPIC_ORTHOGRAPHY in the topic derivation path
old = 'MOVEMENT_PAST_ACTIONS = ("行けました", "行けた", "来られました", "来られた", "来れました", "来れた", "帰れました", "帰れた", "会えました", "会えた", "入れました", "入れた", "乗れました", "乗れた", "連れて行きました", "連れて行った", "連れてきました", "連れてきた", "行ってきました", "行ってきた", "行きました", "行った", "来ました", "来た", "帰りました", "帰った", "向かいました", "向かった", "寄りました", "寄った", "着きました", "着いた", "乗りました", "乗った", "会いました", "会った", "入りました", "入った", "入ってきました", "入ってきた", "出ました", "出た", "出かけました", "出かけた", "戻りました", "戻った", "通いました", "通った", "登りました", "登った", "出掛けました", "出掛けた")'
assert src.count(old) == 1
hira = '"いきました", "いった", "きました", "きた", "かえりました", "かえった", "むかいました", "むかった", "よりました", "よった", "つきました", "ついた", "のりました", "のった", "はいりました", "はいった", "でました", "でた", "でかけました", "でかけた", "もどりました", "もどった", "かよいました", "かよった", "のぼりました", "のぼった", "いってきました", "いってきた", "はいってきました", "はいってきた"'
new = old.replace(')', ', ' + hira + ')', 1)
src = src.replace(old, new)

# canonicalization map — module level right after the tuple
anchor = 'MOVEMENT_VERB_PAST = "(?:" + "|".join(MOVEMENT_PAST_ACTIONS) + ")"'
assert src.count(anchor) == 1
src = src.replace(anchor, '''MOVEMENT_HIRAGANA_PAST_FORMS = {
    "いきました": "行きました", "いった": "行った",
    "きました": "来ました", "きた": "来た",
    "かえりました": "帰りました", "かえった": "帰った",
    "むかいました": "向かいました", "むかった": "向かった",
    "よりました": "寄りました", "よった": "寄った",
    "つきました": "着きました", "ついた": "着いた",
    "のりました": "乗りました", "のった": "乗った",
    "はいりました": "入りました", "はいった": "入った",
    "でました": "出ました", "でた": "出た",
    "でかけました": "出かけました", "でかけた": "出かけた",
    "もどりました": "戻りました", "もどった": "戻った",
    "かよいました": "通いました", "かよった": "通った",
    "のぼりました": "登りました", "のぼった": "登った",
    "いってきました": "行ってきました", "いってきた": "行ってきた",
    "はいってきました": "入ってきました", "はいってきた": "入ってきた",
}
''' + anchor)
open('memory_server.py','w').write(src)
import ast; ast.parse(src)
print('applied1595 stage1 — construction canonicalize still needed')
