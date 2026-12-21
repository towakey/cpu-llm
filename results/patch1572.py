src = open('memory_server.py').read()
old = '''            if plan_in_body.endswith("予定"):
                plan_in_body = plan_in_body[:-len("予定")]'''
assert src.count(old) == 1
new = old + '''
            # に-residue after time extraction (`いや、正月に見る` — scan 1501): the time
            # prefix regex consumes 正月 but leaves the delimiter に, and the leading particle
            # breaks every fragment regex so the correction fell through to an independent
            # objectless write. the write path canonicalizes the に away, so stripping the
            # residue here mirrors the same surface design
            if plan_in_time and plan_in_body.startswith("に") and raw_rest.startswith(plan_in_time + "に"):
                plan_in_body = plan_in_body[1:]'''
src = src.replace(old, new)
open('memory_server.py','w').write(src)
print('applied1572')
