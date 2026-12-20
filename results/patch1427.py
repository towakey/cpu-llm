"""#1427: solo-marker correction exclusion from the quantity gate.

`昨日母と計測館に行った` + `いや、一人で行った`: solo markers (一人で/独りで/ひとりで etc)
match the quantity regex's 人-counter (`一人` = numeral+人) — the adjunct substitution gates
blocked the correction into ack-without-effect + junk write. solo markers are anti-companions,
not quantities: numeric multi-person markers (2人で/3人で) are true group-size quantities and
stay gated. strip the solo lexicon before the quantity test in both substitution arms.
"""
from pathlib import Path
p = Path("memory_server.py")
text = p.read_text()
# intr arm gate
old = '''                        if (
                            intr_old_adjunct != frag_adjunct
                            and re.fullmatch(adjunct_shape, intr_old_adjunct)
                            and re.fullmatch(adjunct_shape, frag_adjunct)
                            and not re.search(quantity_re, intr_old_adjunct)
                            and not re.search(quantity_re, frag_adjunct)
                        ):'''
new = '''                        solo_strip = lambda s: re.sub(r"一人っきりで|一人で|独りで|ひとりで|ぼっちで|単独で", "", s)
                        if (
                            intr_old_adjunct != frag_adjunct
                            and re.fullmatch(adjunct_shape, intr_old_adjunct)
                            and re.fullmatch(adjunct_shape, frag_adjunct)
                            and not re.search(quantity_re, solo_strip(intr_old_adjunct))
                            and not re.search(quantity_re, solo_strip(frag_adjunct))
                        ):'''
assert old in text and new not in text
text = text.replace(old, new, 1)
# objectless fragment arm gate
old2 = '''                    if adj_parts and adj_parts[1] and adj_parts[1] == fragment.group("action") and adj_parts[0] != frag_adjunct_core:
                        if not re.search(quantity_re, adj_parts[0]) and not re.search(quantity_re, frag_adjunct_core):'''
new2 = '''                    if adj_parts and adj_parts[1] and adj_parts[1] == fragment.group("action") and adj_parts[0] != frag_adjunct_core:
                        sololess_old = re.sub(r"一人っきりで|一人で|独りで|ひとりで|ぼっちで|単独で", "", adj_parts[0])
                        sololess_frag = re.sub(r"一人っきりで|一人で|独りで|ひとりで|ぼっちで|単独で", "", frag_adjunct_core)
                        if not re.search(quantity_re, sololess_old) and not re.search(quantity_re, sololess_frag):'''
assert old2 in text and new2 not in text
text = text.replace(old2, new2, 1)
p.write_text(text)
print("patch applied")
