src = open('memory_server.py').read()
old = '''        if beq_adj != "疲れた" and beq_adj not in beq_exclamations:
            beq_topic = topic_for_event(DISCOURSE_WRITE_ADJACENT_EVENT)
            if beq_topic:
                return beq_topic'''
assert src.count(old) == 1, src.count(old)
new = '''        if beq_adj != "疲れた" and beq_adj not in beq_exclamations:
            # adjective-match gate: the anaphoric resolution exists to CONFIRM the eval
            # just written (`美味しかった` write → `美味しかった？`). resolving a different
            # adjective (`寒かった？` after a 眠かった write) echoes memory that does not
            # answer the question — misleading-by-implication. mismatched adjectives fall
            # through to honest denial instead
            if beq_adj in DISCOURSE_WRITE_ADJACENT_EVENT:
                beq_topic = topic_for_event(DISCOURSE_WRITE_ADJACENT_EVENT)
                if beq_topic:
                    return beq_topic'''
src = src.replace(old, new)
open('memory_server.py','w').write(src)
import ast; ast.parse(src)
print('patched1611')
