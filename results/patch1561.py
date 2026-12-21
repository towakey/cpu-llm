src = open('memory_server.py').read()
old = '''def status_retimed_event_text(event, time_word, count=None, future_query=False, past_reference=True):
    text = retimed_event_text(event, time_word, count)
    if future_query or not past_reference or not event_is_future(event):
        return text'''
assert src.count(old) == 1
new = '''def status_retimed_event_text(event, time_word, count=None, future_query=False, past_reference=True):
    text = retimed_event_text(event, time_word, count)
    # a plan whose occurrence is still upcoming is a LIVE plan — rendering it `予定でした`
    # (`12月31日そばを食べる予定でした` in the December inventory, asked before the 31st)
    # claims the plan lapsed when it has not — the past-reference rendering is only for
    # plans whose date has actually passed
    if event_is_future(event) and event_has_upcoming_occurrence(event):
        return text
    if future_query or not past_reference or not event_is_future(event):
        return text'''
src = src.replace(old, new)
open('memory_server.py','w').write(src)
print('applied1561')
