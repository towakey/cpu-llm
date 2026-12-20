from pathlib import Path
path=Path('memory_server.py')
text=path.read_text()
old='''                                elif "を" in event:
                                    if not event.endswith(accepted_surfaces) and not event.endswith(("する予定", "します")):
                                        continue
                                    if yn_event_topics is None:
'''
new='''                                elif "を" in event or "に" in event or "へ" in event:
                                    if yn_event_topics is None:
'''
assert text.count(old)==1
path.write_text(text.replace(old,new))
print('patched')
