"""#1426: quantity-preserving + degree-substituting manner correction extension.

two target shapes the pure manner arm skipped:
- `昨日2時間泳いだ` + `いや、ゆっくり泳いだ`: numeral quantities are not what a manner
  correction addresses — preserve them (`2時間ゆっくり泳いだ`)
- `昨日ゆっくり泳いだ` + `いや、楽しく泳いだ` (double manner chain): numeral-less degree
  words ARE manner — the substitution replaces them, never duplicates
  (`ゆっくり楽しく泳いだ` would be nonsense)
adjunct-carrying targets stay honest scope boundary.
"""
from pathlib import Path
p = Path("memory_server.py")
text = p.read_text()
old = '''                    if (
                        t_bare and in_bare == t_bare and not t_qty
                        and not re.search(r"[とでにへがは]", t_manneradj)
                        and t_manneradj != mannerish
                        and mt_rest == (t_manneradj or "") + t_bare
                    ):
                        manner_dates = sorted(event_date_counts(manner_target))
                        manner_new = (manner_time or mt_prefix) + mannerish + t_bare
                        return "event_rewrite", topic_for_event(manner_target) or "", manner_target, manner_new, manner_dates[-1] if manner_dates else None, None'''
new = '''                    # quantity/degree composition (#1426): numeral quantities are not what
                    # a manner correction addresses — preserve them; numeral-less degree
                    # words (ゆっくり etc, which land in the quantity slot) ARE manner —
                    # the substitution replaces them and must never duplicate
                    t_qty_numeral = bool(t_qty and re.search(r"[0-9０-９一二三四五六七八九十]", t_qty))
                    t_qty_degree = bool(t_qty and not t_qty_numeral)
                    qty_preserve = t_qty if t_qty_numeral else ""
                    composition_match = mt_rest == (t_qty or "") + (t_manneradj or "") + t_bare
                    manner_differs = (t_qty_degree and t_qty != mannerish) or (t_manneradj and t_manneradj != mannerish) or (not t_qty_degree and not t_manneradj)
                    if (
                        t_bare and in_bare == t_bare
                        and not re.search(r"[とでにへがは]", t_manneradj)
                        and composition_match and manner_differs
                    ):
                        manner_dates = sorted(event_date_counts(manner_target))
                        manner_new = (manner_time or mt_prefix) + qty_preserve + mannerish + t_bare
                        return "event_rewrite", topic_for_event(manner_target) or "", manner_target, manner_new, manner_dates[-1] if manner_dates else None, None'''
assert old in text and new not in text
text = text.replace(old, new, 1)
p.write_text(text)
print("patch applied")
