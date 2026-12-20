# #1447: progressive register asymmetry (`泳いでいる` write vs `泳いでる?` query and
# vice versa) — same aspect+tense, contraction-only difference, but the normalized-flat
# equality in casual_positive_query_event_match compared verbatim register forms and
# every cross-register query fell to neutral fallback while the memory existed.
# NOT the documented cross-aspect boundary (scan/#677 — different aspects) — てる/ている
# are the same aspect. positive-progressive endings only: negative-progressive forms
# keep their polarity suffix so polarity inversion stays impossible
from pathlib import Path
p = Path("memory_server.py")
text = p.read_text()
old = '''def transitivity_normalized_flat(surface):
    flat = re.sub(r"[をにへがは]", "", surface)'''
new = '''def progressive_register_flat(surface):
    # `泳いでる`/`泳いでいる` are the same aspect+tense differing only in contraction —
    # the flat comparison must not distinguish registers. positive endings only:
    # negative-progressive (`泳いでない`) keeps its polarity suffix so a positive query
    # can never flat-match a negative memory by stem reduction
    return re.sub(r"(?:ている|てる|でいる|でる)$", "", surface)


def transitivity_normalized_flat(surface):
    flat = re.sub(r"[をにへがは]", "", surface)'''
assert old in text, "anchor missing"
text = text.replace(old, new, 1)
# apply at the flat-equality comparison point in casual_positive_query_event_match
old2 = '''        if transitivity_normalized_flat(early_event_rest) == transitivity_normalized_flat(early_query_rest):
            return True'''
new2 = '''        if transitivity_normalized_flat(early_event_rest) == transitivity_normalized_flat(early_query_rest):
            return True
        if progressive_register_flat(transitivity_normalized_flat(early_event_rest)) == progressive_register_flat(transitivity_normalized_flat(early_query_rest)) and progressive_register_flat(transitivity_normalized_flat(early_event_rest)):
            return True'''
assert old2 in text, "anchor2 missing"
assert text.count(old2) == 1
text = text.replace(old2, new2, 1)
p.write_text(text)
print("patch1447 applied")
