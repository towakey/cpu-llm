src = open('memory_server.py').read()

# hiragana negative registrations — without them hiragana negative input falls through to
# the existence-negative frame: `昨日およがなかった` wrote topic `およ` ("there was no およ" —
# write-ack lying, unreachable by 泳がなかった？). explicit enumeration: godan negative stems
# are lexicon-specific. canonicalize the reconstruction to kanji negatives (hh/kk convergence)
anchor = '''for activity_topic, activity_forms in OBJECTLESS_ACTIVITY_VERBS.items():
    INTRANSITIVE_NEGATIVE_TO_POSITIVE[activity_forms[5]] = activity_forms[0]
    INTRANSITIVE_NEGATIVE_TO_POSITIVE[activity_forms[3][:-2] + "ませんでした"] = activity_forms[1]'''
assert src.count(anchor) == 1
addition = anchor + '''

# hiragana negative forms — same coverage closure as the positive arc. keys map to the
# KANJI positive so the surrogate path canonicalizes through the existing machinery
NEGATIVE_HIRAGANA_TO_KANJI = {
    "およがなかった": "泳がなかった", "およぎませんでした": "泳ぎませんでした",
    "はしらなかった": "走らなかった", "はしりませんでした": "走りませんでした",
    "あるかなかった": "歩かなかった", "あるきませんでした": "歩きませんでした",
    "かえらなかった": "帰らなかった", "かえりませんでした": "帰りませんでした",
    "うたわなかった": "歌わなかった", "うたいませんでした": "歌いませんでした",
    "おどらなかった": "踊らなかった", "おどりませんでした": "踊りませんでした",
    "あそばなかった": "遊ばなかった", "あそびませんでした": "遊びませんでした",
    "やすまなかった": "休まなかった", "やすみませんでした": "休みませんでした",
    "ねなかった": "寝なかった", "ねませんでした": "寝ませんでした",
    "おきなかった": "起きなかった", "おきませんでした": "起きませんでした",
    "たべなかった": "食べなかった", "たべませんでした": "食べませんでした",
    "のまなかった": "飲まなかった", "のみませんでした": "飲みませんでした",
    "みなかった": "見なかった", "みませんでした": "見ませんでした",
    "よまなかった": "読まなかった", "よみませんでした": "読みませんでした",
    "つくらなかった": "作らなかった", "つくりませんでした": "作りませんでした",
    "きかなかった": "聞かなかった", "ききませんでした": "聞きませんでした",
    "つかわなかった": "使わなかった", "つかいませんでした": "使いませんでした",
    "あらわなかった": "洗わなかった", "あらいませんでした": "洗いませんでした",
    "おくらなかった": "送らなかった", "おくりませんでした": "送りませんでした",
    "はらわなかった": "払わなかった", "はらいませんでした": "払いませんでした",
    "はなさなかった": "話さなかった", "はなしませんでした": "話しませんでした",
    "いかなかった": "行かなかった", "いきませんでした": "行きませんでした",
    "でかけなかった": "出かけなかった", "でかけませんでした": "出かけませんでした",
    "つかれなかった": "疲れなかった", "つかれませんでした": "疲れませんでした",
}
# positive counterparts for the surrogate: the positive form the kanji negative already
# maps to — reuse so registrations stay consistent with the curated table
_KANJI_NEG_TO_POS = dict(INTRANSITIVE_NEGATIVE_TO_POSITIVE)
for _hira_neg, _kanji_neg in NEGATIVE_HIRAGANA_TO_KANJI.items():
    if _kanji_neg in _KANJI_NEG_TO_POS:
        INTRANSITIVE_NEGATIVE_TO_POSITIVE[_hira_neg] = _KANJI_NEG_TO_POS[_kanji_neg]'''
src = src.replace(anchor, addition)

# canonicalize the reconstruction: negative_action verbatim → kanji negative when registered
old_recon = '''        topic = EVENT_INTRANSITIVE_ACTION_TOPICS[intransitive.group("action")]
        event = time_word + event_adjunct_from_match(intransitive) + quantity + negative_action
        return topic, event
    return None'''
assert src.count(old_recon) == 1
new_recon = '''        topic = EVENT_INTRANSITIVE_ACTION_TOPICS[intransitive.group("action")]
        canonical_negative = NEGATIVE_HIRAGANA_TO_KANJI.get(negative_action, negative_action)
        event = time_word + event_adjunct_from_match(intransitive) + quantity + canonical_negative
        return topic, event
    return None'''
src = src.replace(old_recon, new_recon)
open('memory_server.py','w').write(src)
import ast; ast.parse(src)
print('applied1594')
