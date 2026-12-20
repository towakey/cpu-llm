"""#1421: composite-adjunct segment-wise substitution in the intransitive restate arm.

`昨日母と計測館に行った` + `いや、父と行った` replaced the WHOLE adjunct `母と計測館に`
with `父と` — the destination 計測館に the user never retracted silently dropped, and the
cascade consequence: the followup destination correction `いや、水族館だった` can't find
a destination to correct (information loss write-ack lying). user corrections are minimal
edits — a single-segment input adjunct (companion と / place で / destination に/へ)
substitutes only the same-type segment of a composite old adjunct, preserving the rest.
multi-segment inputs keep the conservative whole-replacement behavior.
"""
from pathlib import Path
p = Path("memory_server.py")
text = p.read_text()
old = '''                            dates = sorted(event_date_counts(adjacent))
                            target_date = dates[-1] if dates else None
                            intr_new = (frag_time or intr_prefix) + frag_adjunct + intr_action'''
new = '''                            dates = sorted(event_date_counts(adjacent))
                            target_date = dates[-1] if dates else None
                            # composite-adjunct segment-wise substitution (#1421): a
                            # single-segment input adjunct replaces only the same-particle
                            # segment of a composite old adjunct — whole replacement would
                            # silently drop segments the user never retracted (`母と計測館に`
                            # + `いや、父と` input must keep the destination). multi-segment
                            # inputs stay whole-replacement conservative
                            frag_segs = re.findall(r"[^をはがにへでと、。]{1,15}(?:に|で|と|へ)", frag_adjunct)
                            old_segs = re.findall(r"[^をはがにへでと、。]{1,15}(?:に|で|と|へ)", intr_old_adjunct)
                            eff_adjunct = frag_adjunct
                            if (
                                len(frag_segs) == 1 and "".join(frag_segs) == frag_adjunct
                                and len(old_segs) > 1 and "".join(old_segs) == intr_old_adjunct
                            ):
                                frag_particle = frag_segs[0][-1]
                                same_type = [s for s in old_segs if s[-1] == frag_particle or (frag_particle in "にへ" and s[-1] in "にへ")]
                                if len(same_type) == 1:
                                    eff_adjunct = intr_old_adjunct.replace(same_type[0], frag_segs[0], 1)
                            intr_new = (frag_time or intr_prefix) + eff_adjunct + intr_action'''
assert old in text and new not in text
text = text.replace(old, new, 1)
p.write_text(text)
print("patch applied")
