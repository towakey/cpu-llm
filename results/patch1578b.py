src = open('memory_server.py').read()
# revert 1577b lexicon extension — e2e retrieval failure beyond the peel mechanism (そと系)
old = '''    "こたつ", "ふとん", "いす", "まくら", "うみ", "まち", "かわ", "うち", "へや", "やま",
    "はま", "もり", "つくえ", "ゆか", "おふろ", "そと", "なか", "いえ", "みせ", "じむしょ",
    "すなば",'''
assert src.count(old) == 1
src = src.replace(old, '''    "こたつ", "ふとん", "いす", "まくら", "うみ", "まち", "かわ", "うち", "へや", "やま",
    "はま", "もり", "つくえ", "ゆか", "おふろ",''')
# verb orthography: を-marked object write path keeps the verb verbatim (`のんだ`), so a kanji
# query (`水を飲んだ？`) fails verification even though topic now canonicalizes — same lying
# class the wo-drop table already closes. apply the same table on the main write path
old2 = '''        event = canonical_time_word(match.group("time") or "") + clock_only_place(match) + surface_topic + "を" + event_adjunct_from_match(match, skip_clock_place=True) + quantity + match.group("action")
        return topic, event'''
assert src.count(old2) == 1
src = src.replace(old2, '''        event = canonical_time_word(match.group("time") or "") + clock_only_place(match) + surface_topic + "を" + event_adjunct_from_match(match, skip_clock_place=True) + quantity + HIRAGANA_DROP_WO_TO_KANJI.get(match.group("action"), match.group("action"))
        return topic, event''')
open('memory_server.py','w').write(src)
print('applied1578b')
