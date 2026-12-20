"""#1428: quantity-preserving adjunct substitution for composite targets.

`昨日母と2時間泳いだ` + `いや、父と泳いだ` was ack-without-effect + junk write: the
intransitive adjunct substitution gate rejected quantity-bearing targets wholesale —
but canonical intransitive surfaces compose as <adjunct><quantity><action>, so a
quantity-free adjunct input substitutes only the adjunct segment and the quantity
is preserved (the correction doesn't address it). input-carrying quantities stay
count-correction territory (those arms fire earlier); count units (回) in target
quantities stay excluded — their metadata lives in EVENT_COUNT_KEY and a surface
rewrite would leave it stale.
"""
from pathlib import Path
p = Path("memory_server.py")
text = p.read_text()
old = '''                    if intr_rest.endswith(intr_action) and intr_rest != intr_action:
                        intr_old_adjunct = intr_rest[:-len(intr_action)]
                        adjunct_shape = r"(?:[^をはがにへ、。]{1,10}(?:に|で|と|へ))+"
                        quantity_re = r"[0-9０-９一二三四五六七八九十]+(?:時間|分|回|メートル|m|cm|センチ|個|本|枚|人)"
                        solo_strip = lambda s: re.sub(r"一人っきりで|一人で|独りで|ひとりで|ぼっちで|単独で", "", s)
                        if (
                            intr_old_adjunct != frag_adjunct
                            and re.fullmatch(adjunct_shape, intr_old_adjunct)
                            and re.fullmatch(adjunct_shape, frag_adjunct)
                            and not re.search(quantity_re, solo_strip(intr_old_adjunct))
                            and not re.search(quantity_re, solo_strip(frag_adjunct))
                        ):'''
new = '''                    if intr_rest.endswith(intr_action) and intr_rest != intr_action:
                        intr_old_adjunct = intr_rest[:-len(intr_action)]
                        adjunct_shape = r"(?:[^をはがにへ、。]{1,10}(?:に|で|と|へ))+"
                        quantity_re = r"[0-9０-９一二三四五六七八九十]+(?:時間|分|回|メートル|m|cm|センチ|個|本|枚|人)"
                        solo_strip = lambda s: re.sub(r"一人っきりで|一人で|独りで|ひとりで|ぼっちで|単独で", "", s)
                        # quantity-preserving composition (#1428): canonical intransitive
                        # surfaces are <adjunct><quantity><action> — a trailing duration/length
                        # quantity strips off the adjunct comparison and reattaches to the
                        # rewrite. count units stay excluded (EVENT_COUNT_KEY staleness)
                        intr_qty_tail = ""
                        qty_tail_match = re.search(r"((?:[0-9０-９一二三四五六七八九十]+(?:時間|分|メートル|m|cm|センチ))+)$", intr_old_adjunct)
                        if qty_tail_match:
                            intr_qty_tail = qty_tail_match.group(1)
                            intr_old_adjunct = intr_old_adjunct[:-len(intr_qty_tail)]
                        if (
                            intr_old_adjunct != frag_adjunct
                            and re.fullmatch(adjunct_shape, intr_old_adjunct)
                            and re.fullmatch(adjunct_shape, frag_adjunct)
                            and not re.search(quantity_re, solo_strip(intr_old_adjunct))
                            and not re.search(quantity_re, solo_strip(frag_adjunct))
                        ):'''
assert old in text and new not in text
text = text.replace(old, new, 1)
# compose the quantity into the rewrite
old2 = '''                            intr_new = (frag_time or intr_prefix) + eff_adjunct + intr_action'''
new2 = '''                            intr_new = (frag_time or intr_prefix) + eff_adjunct + intr_qty_tail + intr_action'''
assert old2 in text and new2 not in text
text = text.replace(old2, new2, 1)
p.write_text(text)
print("patch applied")
