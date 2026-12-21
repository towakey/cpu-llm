src = open('memory_server.py').read()
old = """        if query_range and future and query_range[1] < current_date().isoformat():"""
assert src.count(old) == 1
new = """        if query_range and not future and query_range[0] > current_date().isoformat():
            # mirror of the future shift below: annual-span words (正月) infer the NEXT
            # occurrence in time_range, but a past-tense query (`正月に何した？`) means the
            # most recent one — without this the scan forward-scans next year's span and
            # false-denies memories from last 正月 (write side fixed in #1538)
            try:
                query_range = (
                    date(int(query_range[0][:4]) - 1, int(query_range[0][5:7]), int(query_range[0][8:10])).isoformat(),
                    date(int(query_range[1][:4]) - 1, int(query_range[1][5:7]), int(query_range[1][8:10])).isoformat(),
                )
            except ValueError:
                pass
        if query_range and future and query_range[1] < current_date().isoformat():"""
src = src.replace(old, new)
open('memory_server.py','w').write(src)
print('applied')
