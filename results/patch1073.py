from pathlib import Path
p=Path('memory_server.py')
s=p.read_text()
old='''def normalize_event_text(content):'''
new='''def reorder_postposed_suru_quantity(text):
    # postposed-quantity wo-drop suru (`確認3回した`): without reordering the write corrupts —
    # digit-splitting objectifies the count (`確認3を回した`) or fuses the quantity into a fake
    # topic (`確認2時間`/`確認25メートル`), neither reachable by any query (write-ack lying).
    # hoisting the quantity before the suru noun converges onto the proven canonical path
    # (`3回確認した`/`2時間確認した`/`25メートル確認した`). the topic must not end in a numeral —
    # same digit-split guard as the ni-drop movement reorder. negatives/futures converge onto
    # the canonical path's own handling (negative count is an honest reject there)
    suru_quantity_core = r"(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:時間半|時間|分間|分半|分|回|キロメートル|センチメートル|ミリメートル|メートル|キロ|センチ|km|cm|mm|m)"
    return re.sub(
        r"(?P<topic>[^をはがにへでと、。]{1,15})(?<![0-9０-９一二三四五六七八九十百千万])(?P<quantity>" + suru_quantity_core + r")(?=(?:した|しました|やった|やりました|しなかった|しませんでした|する|します)(?:。|$))",
        r"\\g<quantity>\\g<topic>",
        text,
    )


def normalize_event_text(content):'''
assert s.count(old)==1
s=s.replace(old,new,1)
# apply in normalize_event_text next to the movement reorder
old2='reorder_after_particle_movement_quantity(rest))))'
assert s.count(old2)==2
s=s.replace(old2,'reorder_postposed_suru_quantity(reorder_after_particle_movement_quantity(rest)))))',2)
p.write_text(s)
print('patch1073 applied')
