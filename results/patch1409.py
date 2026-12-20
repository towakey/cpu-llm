from pathlib import Path
p = Path('memory_server.py')
src = p.read_text()
old = '''                            intr_topic_key = topic_for_event(adjacent) or ""
                            intr_rekey = None
                            if intr_topic_key and intr_old_adjunct in (intr_topic_key + "に", intr_topic_key + "へ"):
                                intr_dest_match = re.fullmatch(r"([^をはがにへでと、。]{1,15})(?:に|へ)", frag_adjunct)
                                if intr_dest_match:
                                    intr_rekey = intr_dest_match.group(1)'''
assert src.count(old) == 1, src.count(old)
new = '''                            intr_topic_key = topic_for_event(adjacent) or ""
                            intr_rekey = None
                            # composite adjuncts (`弟と計測館に`) vacate the key the same way —
                            # the destination is the adjunct's final に/へ-marked noun
                            if intr_topic_key and (intr_old_adjunct.endswith(intr_topic_key + "に") or intr_old_adjunct.endswith(intr_topic_key + "へ")):
                                intr_dest_match = re.search(r"([^をはがにへでと、。]{1,15})(?:に|へ)$", frag_adjunct)
                                if intr_dest_match:
                                    intr_rekey = intr_dest_match.group(1)'''
src = src.replace(old, new, 1)
compile(src, 'memory_server.py', 'exec')
p.write_text(src)
print('patch1409 applied')
