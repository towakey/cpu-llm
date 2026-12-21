src = open('memory_server.py').read()

# 1. hiragana form map + registration into the intransitive table, placed right after the
# OBJECTLESS_ACTIVITY_VERBS merge loop so every consumer regex picks them up uniformly
old = '''for activity_topic, activity_forms in OBJECTLESS_ACTIVITY_VERBS.items():
    EVENT_INTRANSITIVE_ACTION_TOPICS[activity_forms[0]] = activity_topic
    EVENT_INTRANSITIVE_ACTION_TOPICS[activity_forms[1]] = activity_topic'''
assert src.count(old) == 1
new = old + '''

# hiragana surface forms of the registered intransitive actions — bare objectless casual
# input (`昨日ねた`/`きのうおよいだ`) is the highest-frequency self-logging shape and every
# one of them was honest-None. keys carry the same topics as their kanji forms; the write
# construction canonicalizes the surface through this map, so hh/kk writes converge
EVENT_INTRANSITIVE_HIRAGANA_FORMS = {
    "ねた": "寝た", "ねました": "寝ました",
    "おきた": "起きた", "おきました": "起きました",
    "およいだ": "泳いだ", "およぎました": "泳ぎました",
    "はしった": "走った", "はしりました": "走りました",
    "あるいた": "歩いた", "あるきました": "歩きました",
    "かえった": "帰った", "かえりました": "帰りました",
    "うたった": "歌った", "うたいました": "歌いました",
    "おどった": "踊った", "おどりました": "踊りました",
    "はたらいた": "働いた", "はたらきました": "働きました",
    "あそんだ": "遊んだ", "あそびました": "遊びました",
    "やすんだ": "休んだ", "やすみました": "休みました",
    "いった": "行った", "いきました": "行きました",
    "たべた": "食べた", "たべました": "食べました",
    "のんだ": "飲んだ", "のみました": "飲みました",
    "みた": "見た", "みました": "見ました",
    "よんだ": "読んだ", "よみました": "読みました",
    "かきました": "書きました",  # かいた excluded: 書いた/描いた/掻いた homophone — semantic disambiguation, not orthography
    "つくった": "作った", "つくりました": "作りました",
    "かいました": "買いました",  # かった excluded: 買った/勝った/飼った homophone boundary
    "きいた": "聞いた", "ききました": "聞きました",
    "つかった": "使った", "つかいました": "使いました",
    "あらった": "洗った", "あらいました": "洗いました",
    "おくった": "送った", "おくりました": "送りました",
    "もらった": "もらいました",  # ambiguity: もらった is itself hiragana-complete — forward maps below
    "はらった": "払った", "はらいました": "払いました",
    "あいました": "会いました",  # あった excluded: 会った/あった(existence) homophone ambiguity
    "でかけた": "出かけた", "でかけました": "出かけました",
    "つかれた": "疲れた", "つかれました": "疲れました",
}
# もらった is script-invariant (no kanji in the standard form) — the forward map is pointless
del EVENT_INTRANSITIVE_HIRAGANA_FORMS["もらった"]
for _hira, _kanji in EVENT_INTRANSITIVE_HIRAGANA_FORMS.items():
    if _kanji in EVENT_INTRANSITIVE_ACTION_TOPICS:
        EVENT_INTRANSITIVE_ACTION_TOPICS[_hira] = EVENT_INTRANSITIVE_ACTION_TOPICS[_kanji]'''
src = src.replace(old, new)

# 2. write construction canonicalizes the action surface
old2 = '''            topic = EVENT_INTRANSITIVE_ACTION_TOPICS[intransitive.group("action")]
            quantity = intransitive.groupdict().get("quantity") or ""
            event = canonical_time_word(intransitive.group("time") or "") + event_adjunct_from_match(intransitive) + quantity + intransitive.group("action")
            return topic, event'''
assert src.count(old2) == 1
new2 = '''            topic = EVENT_INTRANSITIVE_ACTION_TOPICS[intransitive.group("action")]
            quantity = intransitive.groupdict().get("quantity") or ""
            action = EVENT_INTRANSITIVE_HIRAGANA_FORMS.get(intransitive.group("action"), intransitive.group("action"))
            event = canonical_time_word(intransitive.group("time") or "") + event_adjunct_from_match(intransitive) + quantity + action
            return topic, event'''
src = src.replace(old2, new2)
open('memory_server.py','w').write(src)
import ast; ast.parse(src)
print('applied1593')


# ---- time-は strip lookahead extension: hiragana は-initial verb continuations ----
# the strip eats the first char of は-initial hiragana verbs (はしった→しった corruption,
# same systemic root as the はは companion residual). continuations after the eat are
# non-words, so the lookahead is safe — same design as the existing やく/やい/じめて entries
src2 = open('memory_server.py').read()
old_strip = 'time_match = re.match(r"^(" + EVENT_TIME_PATTERN + r")(?:は(?!やく|やい|じめて))?[、]?", text)'
assert src2.count(old_strip) == 1
new_strip = 'time_match = re.match(r"^(" + EVENT_TIME_PATTERN + r")(?:は(?!やく|やい|じめて|しった|しりました|しって|たらいた|たらきました|たらいて|なした|なしました|なさなかった|なして|らった|らいました|らって))?[、]?", text)'
src2 = src2.replace(old_strip, new_strip)
# also extend the hiragana forms map with 話した family (bare-use registered in the table)
src2 = src2.replace(
    '    "はらった": "払った", "はらいました": "払いました",',
    '    "はらった": "払った", "はらいました": "払いました",
    "はなした": "話した", "はなしました": "話しました",'
)
open('memory_server.py','w').write(src2)
import ast; ast.parse(src2)
print('applied1593 lookahead')
