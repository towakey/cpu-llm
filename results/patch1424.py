"""#1424: time-carrying objectless adjunct correction pass-through.

`昨日映画を母と計測館で見た` + `いや、おととい父と見た`: the objectless fragment arm
skipped time-carrying inputs entirely (`if not frag_time`) — the correction fell through
to an independent write keyed under the fake stem `見` while the retracted original
survived (correction-ack without effect + junk write). the adjunct_replace application
already rebuilds date metadata from the tuple's time element (#1092) — strip the time
prefix off the fragment adjunct and pass it through.
"""
from pathlib import Path
p = Path("memory_server.py")
text = p.read_text()
old = '''            if fragment and "を" in adjacent and not event_is_negative(adjacent):
                frag_time = event_time_prefix(fragment.group("adjunct") + fragment.group("action"))
                if not frag_time:
                    adj_parts = object_event_action_parts(topic_for_event(adjacent) or "", adjacent)
                    quantity_re = r"[0-9０-９一二三四五六七八九十]+(?:時間|分|回|メートル|m|cm|センチ|個|本|枚|人)"
                    if adj_parts and adj_parts[1] and adj_parts[1] == fragment.group("action") and adj_parts[0] != fragment.group("adjunct"):
                        if not re.search(quantity_re, adj_parts[0]) and not re.search(quantity_re, fragment.group("adjunct")):
                            dates = sorted(event_date_counts(adjacent))
                            target_date = dates[-1] if dates else None'''
new = '''            if fragment and "を" in adjacent and not event_is_negative(adjacent):
                frag_time = event_time_prefix(fragment.group("adjunct") + fragment.group("action"))
                # time-carrying fragments (`いや、おととい父と見た`) used to be skipped whole —
                # the correction fell to an independent write under the fake stem key while the
                # retracted original survived. the time prefix embeds in the first adjunct
                # segment; strip it before all segment/quantity logic and pass it through the
                # tuple exactly like the object-inclusive arm (#1092) does
                frag_adjunct_core = fragment.group("adjunct")
                if frag_time and frag_adjunct_core.startswith(frag_time):
                    frag_adjunct_core = frag_adjunct_core[len(frag_time):]
                if frag_adjunct_core:
                    adj_parts = object_event_action_parts(topic_for_event(adjacent) or "", adjacent)
                    quantity_re = r"[0-9０-９一二三四五六七八九十]+(?:時間|分|回|メートル|m|cm|センチ|個|本|枚|人)"
                    if adj_parts and adj_parts[1] and adj_parts[1] == fragment.group("action") and adj_parts[0] != frag_adjunct_core:
                        if not re.search(quantity_re, adj_parts[0]) and not re.search(quantity_re, frag_adjunct_core):
                            dates = sorted(event_date_counts(adjacent))
                            target_date = dates[-1] if dates else None'''
assert old in text and new not in text
text = text.replace(old, new, 1)
# rewrite downstream uses of fragment.group("adjunct") in this block to the stripped core and pass frag_time
old2 = '''                            # composite-adjunct segment-wise substitution (#1422, mirroring
                            # the intransitive #1421 fix): a single-segment input adjunct
                            # replaces only the same-particle segment — whole replacement
                            # drops segments the user never retracted (`母と計測館で` +
                            # `いや、父と見た` must keep the place)
                            frag_adjunct = fragment.group("adjunct")'''
new2 = '''                            # composite-adjunct segment-wise substitution (#1422, mirroring
                            # the intransitive #1421 fix): a single-segment input adjunct
                            # replaces only the same-particle segment — whole replacement
                            # drops segments the user never retracted (`母と計測館で` +
                            # `いや、父と見た` must keep the place)
                            frag_adjunct = frag_adjunct_core'''
assert old2 in text and new2 not in text
text = text.replace(old2, new2, 1)
old3 = '''                            return "adjunct_replace", topic_for_event(adjacent), adjacent, eff_adjunct, target_date, ""'''
new3 = '''                            return "adjunct_replace", topic_for_event(adjacent), adjacent, eff_adjunct, target_date, frag_time or ""'''
assert old3 in text and new3 not in text
text = text.replace(old3, new3, 1)
p.write_text(text)
print("patch applied")
