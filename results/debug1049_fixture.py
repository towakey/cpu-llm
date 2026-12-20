exec(open('results/probe1049_edges.py').read().split("scenario('basic'")[0])
text=open('test_server_event_memory.py').read()
start=text.index('#1049 object negative duration exact scope')
end=text.index('print("game1049_object_negative_duration_ok:',start)
code=text[start:end]
exec(code,globals())
for name in sorted(n for n in globals() if n.startswith('game1049_')):
 val=globals()[name]
 if isinstance(val,bool) and not val: print('FALSE',name,val)
print('ok',globals().get('game1049_ok'))
for name in ['game1049_write','game1049_exact_lead','game1049_negative_correction_ack','game1049_bare_correction_ack','game1049_positive_quantity_correction_ack','game1049_positive_positive_correction_ack']:
 print(name,repr(globals().get(name)))
server.shutdown()
