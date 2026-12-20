"""#1422: composite-adjunct segment-wise substitution for objectless fragment corrections.

`昨日映画を母と計測館で見た` + `いや、父と見た` replaced the whole composite adjunct
`母と計測館で` with `父と` — the place 計測館で silently dropped (same design flaw as the
intransitive arm fixed in #1421). mirror fix: single-segment input adjuncts substitute
only the same-particle segment, preserving the rest of a composite old adjunct.
"""
from pathlib import Path
p = Path("memory_server.py")
text = p.read_text()
old = '''                    if adj_parts and adj_parts[1] and adj_parts[1] == fragment.group("action") and adj_parts[0] != fragment.group("adjunct"):
                        if not re.search(quantity_re, adj_parts[0]) and not re.search(quantity_re, fragment.group("adjunct")):
                            dates = sorted(event_date_counts(adjacent))
                            target_date = dates[-1] if dates else None
                            return "adjunct_replace", topic_for_event(adjacent), adjacent, fragment.group("adjunct"), target_date, ""'''
new = '''                    if adj_parts and adj_parts[1] and adj_parts[1] == fragment.group("action") and adj_parts[0] != fragment.group("adjunct"):
                        if not re.search(quantity_re, adj_parts[0]) and not re.search(quantity_re, fragment.group("adjunct")):
                            dates = sorted(event_date_counts(adjacent))
                            target_date = dates[-1] if dates else None
                            # composite-adjunct segment-wise substitution (#1422, mirroring
                            # the intransitive #1421 fix): a single-segment input adjunct
                            # replaces only the same-particle segment — whole replacement
                            # drops segments the user never retracted (`母と計測館で` +
                            # `いや、父と見た` must keep the place)
                            frag_adjunct = fragment.group("adjunct")
                            frag_segs = re.findall(r"[^をはがにへでと、。]{1,15}(?:に|で|と|へ)", frag_adjunct)
                            old_segs = re.findall(r"[^をはがにへでと、。]{1,15}(?:に|で|と|へ)", adj_parts[0])
                            eff_adjunct = frag_adjunct
                            if (
                                len(frag_segs) == 1 and "".join(frag_segs) == frag_adjunct
                                and len(old_segs) > 1 and "".join(old_segs) == adj_parts[0]
                            ):
                                frag_particle = frag_segs[0][-1]
                                same_type = [s for s in old_segs if s[-1] == frag_particle or (frag_particle in "にへ" and s[-1] in "にへ")]
                                if len(same_type) == 1:
                                    eff_adjunct = adj_parts[0].replace(same_type[0], frag_segs[0], 1)
                            return "adjunct_replace", topic_for_event(adjacent), adjacent, eff_adjunct, target_date, ""'''
assert old in text and new not in text
text = text.replace(old, new, 1)
p.write_text(text)
print("patch applied")
