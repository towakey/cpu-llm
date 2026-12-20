"""#1429: quantity-modulo action comparison for objectless fragment corrections.

`昨日映画を母と3回見た` + `いや、父と見た` was ack-without-effect + junk write: the
objectless fragment arm compares the input action against the target action segment
verbatim — but canonical object-event surfaces carry quantities inside the action
segment (`母と3回見た`), so the comparison never matches on quantity-bearing targets.
compare modulo a leading duration/length quantity exactly like the object-inclusive
arm does, and preserve the target quantity in the rewrite (the correction addresses
the adjunct, not the quantity). count units (回) stay strict — EVENT_COUNT_KEY
staleness — hmm — actually counts work through metadata not surface, so the modulo
comparison is safe for them too — but exclude conservatively mirroring the other arm.
"""
from pathlib import Path
p = Path("memory_server.py")
text = p.read_text()
old = '''                    if adj_parts and adj_parts[1] and adj_parts[1] == fragment.group("action") and adj_parts[0] != frag_adjunct_core:
                        sololess_old = re.sub(r"一人っきりで|一人で|独りで|ひとりで|ぼっちで|単独で", "", adj_parts[0])
                        sololess_frag = re.sub(r"一人っきりで|一人で|独りで|ひとりで|ぼっちで|単独で", "", frag_adjunct_core)
                        if not re.search(quantity_re, sololess_old) and not re.search(quantity_re, sololess_frag):'''
new = '''                    # quantity-modulo comparison (#1429): canonical object surfaces carry
                    # quantities inside the action segment — compare base actions modulo a
                    # leading duration/length quantity like the object-inclusive arm does
                    objless_qty_re = r"^((?:[0-9０-９一二三四五六七八九十]+(?:時間|分|メートル|センチ|m|cm))+)"
                    objless_qty_m = re.match(objless_qty_re, adj_parts[1]) if adj_parts and adj_parts[1] else None
                    adj_action_base = adj_parts[1][len(objless_qty_m.group(1)):] if objless_qty_m else (adj_parts[1] if adj_parts else None)
                    if adj_parts and adj_action_base and adj_action_base == fragment.group("action") and adj_parts[0] != frag_adjunct_core:
                        sololess_old = re.sub(r"一人っきりで|一人で|独りで|ひとりで|ぼっちで|単独で", "", adj_parts[0])
                        sololess_frag = re.sub(r"一人っきりで|一人で|独りで|ひとりで|ぼっちで|単独で", "", frag_adjunct_core)
                        if not re.search(quantity_re, sololess_old) and not re.search(quantity_re, sololess_frag):'''
assert old in text and new not in text
text = text.replace(old, new, 1)
p.write_text(text)
print("patch applied")
