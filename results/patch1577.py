src = open('memory_server.py').read()
anchor = '''def _refuse_trailing_hiragana_place(match):
    if not match or not match.groupdict().get("place") or match.groupdict().get("subject"):
        return match'''
assert src.count(anchor) == 1
new = '''# common pure-hiragana place nouns: the trailing-hiragana peel assumes pre-object places are
# kanji/katakana proper nouns, but everyday furniture/nature places are written in hiragana
# (`こたつでみかんを食べた`/`うみで泳いだ`). peeling them fuses the whole place into the topic
# (`こたつでみかん` junk key, write-ack lying — scan1558). closed lexicon: frequency-justified
# everyday places only — the fragment peel stays for everything else
EVENT_HIRAGANA_PLACE_LEXICON = frozenset((
    "こたつ", "ふとん", "いす", "まくら", "うみ", "まち", "かわ", "うち", "へや", "やま",
    "はま", "もり", "つくえ", "ゆか", "おふろ",
))

def _refuse_trailing_hiragana_place(match):
    if not match or not match.groupdict().get("place") or match.groupdict().get("subject"):
        return match'''
src = src.replace(anchor, new)
anchor2 = '''    trailing = re.search(r"((?:(?![でにへ])[ぁ-んー]){1,6}(?:で|に|へ))$", match.group("place"))
    if not trailing:
        return match
    seg = trailing.group(1)'''
assert src.count(anchor2) == 1
src = src.replace(anchor2, '''    trailing = re.search(r"((?:(?![でにへ])[ぁ-んー]){1,6}(?:で|に|へ))$", match.group("place"))
    if not trailing:
        return match
    seg = trailing.group(1)
    # lexicon place nouns are real locations, not object fragments (`こたつで`/`うみで`):
    # the whole-segment match means the hiragana place IS the place — peeling it would
    # fuse it into the topic. chained real places (`うちのこたつで`) still peel correctly
    # because the lexicon word is then not the trailing segment boundary
    if seg[:-1] in EVENT_HIRAGANA_PLACE_LEXICON and match.group("place") == seg:
        return match
''')
open('memory_server.py','w').write(src)
print('applied1577')
