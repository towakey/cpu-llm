# #1449: habitual write coverage — companion/quantity/full-form progressive extensions.
# the bare-verb habitual frame was a bare closed te-lexicon with no adjunct slots and
# contraction-only endings: `毎日母と泳いでる`/`毎日2時間泳いでる`/`毎日泳いでいる` all
# honest-None (scan 996-998 audit). slots mirror the sibling habitual frames (same
# verbatim-no-inference design — a habit memory asserts the habit, never occurrences)
from pathlib import Path
p = Path("memory_server.py")
text = p.read_text()
old = '''    habitual_verb = re.fullmatch(
        r"(?P<freq>毎日|毎朝|毎晩|毎週|毎月)(?P<te>走って|泳いで|働いて|通って|遊んで|歩いて|飲んで|食べて|読んで|書いて|聞いて|見て)る(?:の)?。?",
        normalized,
    )'''
new = '''    habitual_verb = re.fullmatch(
        r"(?P<freq>毎日|毎朝|毎晩|毎週|毎月)(?P<companion>" + EVENT_COMPANION_CORE + r"と)?(?P<quantity>" + EVENT_QUANTITY_CORE + r")?(?P<te>走って|泳いで|働いて|通って|遊んで|歩いて|飲んで|食べて|読んで|書いて|聞いて|見て)(?:る|いる|います)(?:の)?。?",
        normalized,
    )'''
assert old in text, "anchor missing"
assert text.count(old) == 1
text = text.replace(old, new, 1)
p.write_text(text)
print("patch1449 applied")
