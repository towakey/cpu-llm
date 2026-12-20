from pathlib import Path
p = Path('memory_server.py')
src = p.read_text()
old = '''                            dates = sorted(event_date_counts(adjacent))
                            target_date = dates[-1] if dates else None
                            intr_new = (frag_time or intr_prefix) + frag_adjunct + intr_action
                            return "event_rewrite", topic_for_event(adjacent) or "", adjacent, intr_new, target_date, None'''
assert src.count(old) == 1, src.count(old)
new = '''                            dates = sorted(event_date_counts(adjacent))
                            target_date = dates[-1] if dates else None
                            intr_new = (frag_time or intr_prefix) + frag_adjunct + intr_action
                            # movement destinations ride this arm too (`いや、図書館に行った`) —
                            # but movement topics ARE the destination, so the substitution
                            # vacates the index key exactly like the copula arm documented:
                            # without rekey the corrected memory stays filed under the retracted
                            # destination and `図書館の経験は？` denies a memory that exists
                            intr_topic_key = topic_for_event(adjacent) or ""
                            intr_rekey = None
                            if intr_topic_key and intr_old_adjunct in (intr_topic_key + "に", intr_topic_key + "へ"):
                                intr_dest_match = re.fullmatch(r"([^をはがにへでと、。]{1,15})(?:に|へ)", frag_adjunct)
                                if intr_dest_match:
                                    intr_rekey = intr_dest_match.group(1)
                            return "event_rewrite", topic_for_event(adjacent) or "", adjacent, intr_new, target_date, intr_rekey'''
src = src.replace(old, new, 1)
compile(src, 'memory_server.py', 'exec')
p.write_text(src)
print('patch1408 applied')
