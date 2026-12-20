# #1457: manner lexicon dead-zone alignment — 速く/おそく/急いで/お腹いっぱい/腹いっぱい
# exist only in the write-side EVENT_QUANTITY_CORE (scan 1042 three-lexicon diagnosis):
# writes accept them as quantity but neither correction pathway recognizes them, so
# manner-swap corrections (`いや、速く泳いだ`) fell to coexistence+date-losing writes.
# incremental alignment into EVENT_MANNER_PREFIX_WORDS — the manner pathway already
# substitutes correctly for lexicon members; full three-lexicon centralization stays
# the documented deferral
from pathlib import Path
p = Path("memory_server.py")
text = p.read_text()
old = '''EVENT_MANNER_PREFIX_WORDS = (
    "こっそり", "きっちり", "のんびり", "ばたばた", "じっくり", "ぐったり", "さくっと", "ちらっと", "ざっと", "そっと",'''
new = '''EVENT_MANNER_PREFIX_WORDS = (
    "お腹いっぱい", "腹いっぱい", "速く", "おそく", "急いで",
    "こっそり", "きっちり", "のんびり", "ばたばた", "じっくり", "ぐったり", "さくっと", "ちらっと", "ざっと", "そっと",'''
assert old in text, "anchor missing"
assert text.count(old) == 1
text = text.replace(old, new, 1)
p.write_text(text)
print("patch1457 applied")
