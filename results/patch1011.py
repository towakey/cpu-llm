from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''            if chain_parts and ((chain_parts[3] and chain_parts[1] in INTRANSITIVE_NEGATIVE_TO_POSITIVE) or CHAIN_INTRANSITIVE_NEGATIVE_LEAD_RE.search(chain_parts[2])):
                # `映画を見て寝なかった` is not a negative movie event, and `見ないで寝た`
                # is not a positive one; mixed-polarity chains need a real multi-event schema
                return None
'''
new='''            if chain_parts and ((chain_parts[3] and chain_parts[1] in INTRANSITIVE_NEGATIVE_TO_POSITIVE) or CHAIN_INTRANSITIVE_NEGATIVE_LEAD_RE.search(chain_parts[2])):
                # `映画を見て寝なかった` is not a negative movie event, and `見ないで寝た`
                # is not a positive one; mixed-polarity chains need a real multi-event schema.
                # `連れて行かなかった` is the single transport compound 連れて行く instead
                transport_compound_negative = chain_parts[2] == "連れて" and chain_parts[1] in ("行かなかった", "行きませんでした")
                if not transport_compound_negative:
                    return None
'''
assert s.count(old)==1
p.write_text(s.replace(old,new,1))
print('patched')
