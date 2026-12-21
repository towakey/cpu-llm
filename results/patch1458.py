# #1458: manner-target correction dead zone — `いや、のんびり泳いだ` after
# `昨日そっと泳いだ` never paired (scan 1045): the particle-in-manner guard
# `re.search(r"[とでにへがは]", t_manneradj)` naive-matches the と INSIDE mimetic
# manner words (そっと/ざっと/きっちり/きっぱり — much of the lexicon). the manner
# slot is filled only by peel_event_manner_prefix/quantity candidates, both
# lexicon-exact — arbitrary adjunct strings can never reach it, so the guard only
# ever false-fires. remove it in both the intransitive and object branches
from pathlib import Path
p = Path("memory_server.py")
text = p.read_text()
old1 = '''                    if (
                        t_bare and in_bare == t_bare
                        and not re.search(r"[とでにへがは]", t_manneradj)
                        and composition_match and manner_differs
                    ):
                        manner_dates = sorted(event_date_counts(manner_target))
                        manner_new = (manner_time or mt_prefix) + mt_object + "を" + qty_preserve + mannerish + t_bare
                        return "event_rewrite", obj_topic, manner_target, manner_new, manner_dates[-1] if manner_dates else None, None'''
new1 = '''                    if (
                        t_bare and in_bare == t_bare
                        and composition_match and manner_differs
                    ):
                        manner_dates = sorted(event_date_counts(manner_target))
                        manner_new = (manner_time or mt_prefix) + mt_object + "を" + qty_preserve + mannerish + t_bare
                        return "event_rewrite", obj_topic, manner_target, manner_new, manner_dates[-1] if manner_dates else None, None'''
assert old1 in text, "anchor1 missing"
assert text.count(old1) == 1
text = text.replace(old1, new1, 1)
old2 = '''                    if (
                        t_bare and in_bare == t_bare
                        and not re.search(r"[とでにへがは]", t_manneradj)
                        and composition_match and manner_differs
                    ):
                        manner_dates = sorted(event_date_counts(manner_target))
                        manner_new = (manner_time or mt_prefix) + qty_preserve + mannerish + t_bare
                        return "event_rewrite", topic_for_event(manner_target) or "", manner_target, manner_new, manner_dates[-1] if manner_dates else None, None'''
new2 = '''                    if (
                        t_bare and in_bare == t_bare
                        and composition_match and manner_differs
                    ):
                        manner_dates = sorted(event_date_counts(manner_target))
                        manner_new = (manner_time or mt_prefix) + qty_preserve + mannerish + t_bare
                        return "event_rewrite", topic_for_event(manner_target) or "", manner_target, manner_new, manner_dates[-1] if manner_dates else None, None'''
assert old2 in text, "anchor2 missing"
assert text.count(old2) == 1
text = text.replace(old2, new2, 1)
p.write_text(text)
print("patch1458 applied")
