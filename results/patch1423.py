"""#1423: composite-adjunct segment-wise substitution for object-inclusive restatements.

`昨日映画を母と計測館で見た` + `いや、父と映画を見た` dropped the place 計測館で — the
object-inclusive restatement arm's whole-adjunct replacement, the third instance of the
same design flaw (#1421 intransitive, #1422 objectless fragment). same mirror fix.
"""
from pathlib import Path
p = Path("memory_server.py")
text = p.read_text()
old = '''                if adj_parts and vo_parts and adj_parts[1] and adj_parts[1] == vo_parts[1] and adj_parts[0] != vo_parts[0]:
                    quantity_re = r"[0-9０-９一二三四五六七八九十]+(?:時間|分|回|メートル|m|cm|センチ|個|本|枚|人)"
                    if adj_parts[0] and vo_parts[0] and not re.search(quantity_re, adj_parts[0]) and not re.search(quantity_re, vo_parts[0]):
                        dates = sorted(event_date_counts(adjacent))
                        target_date = dates[-1] if dates else None
                        # a correction input carrying its own time prefix (`いや、おととい父に…`)
                        # restates the date too — the rewrite honors it and rebuilds the date
                        # metadata exactly like a redate correction
                        return "adjunct_replace", topic_for_event(adjacent), adjacent, vo_parts[0], target_date, event_time_prefix(vo_event)'''
new = '''                if adj_parts and vo_parts and adj_parts[1] and adj_parts[1] == vo_parts[1] and adj_parts[0] != vo_parts[0]:
                    quantity_re = r"[0-9０-９一二三四五六七八九十]+(?:時間|分|回|メートル|m|cm|センチ|個|本|枚|人)"
                    if adj_parts[0] and vo_parts[0] and not re.search(quantity_re, adj_parts[0]) and not re.search(quantity_re, vo_parts[0]):
                        dates = sorted(event_date_counts(adjacent))
                        target_date = dates[-1] if dates else None
                        # composite-adjunct segment-wise substitution (#1423, mirroring
                        # #1421/#1422): single-segment input adjuncts replace only the
                        # same-particle segment, preserving never-retracted segments
                        vo_adjunct = vo_parts[0]
                        vo_segs = re.findall(r"[^をはがにへでと、。]{1,15}(?:に|で|と|へ)", vo_adjunct)
                        old_segs = re.findall(r"[^をはがにへでと、。]{1,15}(?:に|で|と|へ)", adj_parts[0])
                        eff_adjunct = vo_adjunct
                        if (
                            len(vo_segs) == 1 and "".join(vo_segs) == vo_adjunct
                            and len(old_segs) > 1 and "".join(old_segs) == adj_parts[0]
                        ):
                            vo_particle = vo_segs[0][-1]
                            same_type = [s for s in old_segs if s[-1] == vo_particle or (vo_particle in "にへ" and s[-1] in "にへ")]
                            if len(same_type) == 1:
                                eff_adjunct = adj_parts[0].replace(same_type[0], vo_segs[0], 1)
                        # a correction input carrying its own time prefix (`いや、おととい父に…`)
                        # restates the date too — the rewrite honors it and rebuilds the date
                        # metadata exactly like a redate correction
                        return "adjunct_replace", topic_for_event(adjacent), adjacent, eff_adjunct, target_date, event_time_prefix(vo_event)'''
assert old in text and new not in text
text = text.replace(old, new, 1)
p.write_text(text)
print("patch applied")
