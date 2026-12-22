"""systematic write-ack-lying fusion detector.
leads x forms matrix probe — flags any parse whose topic differs from the expected
object (fusion junk = memory unreachable by natural queries = write-ack lying).
usage: .venv/bin/python results/fusion_detector.py
"""
import sys
sys.path.insert(0, '.')
import memory_server as srv

TIME_LEADS = ['先週末', '来週末', '今週末', '週末', '月末', '月初', '年末', '年始', '年明け', '週明け',
    '年度末', '今月末', '来月末', '先月末', '今月半ば', '来月半ば', '先月半ば', '今月初め', '来月初め', '先月初め',
    'そのうち', '近日中', '来週以降', '今度', '年内', '今年中', '来年中', '近いうち', 'いつか',
    '夏休み', '冬休み', '春休み', '連休', 'お盆', 'GW', '年末年始', '誕生日',
    '朝', '昼', '夜', '午前', '午後', '昼間', '夜間', '夕方', '晩', '宵', '未明', '明け方',
    '月頭', '半ば', '中頃', '半ばごろ', '日中', '終日', '朝一', '昼前', '午前中', '夕方ごろ',
    '夕刻', '黄昏', '夜中', '夜更け', '明け方ごろ', '早朝', '深夜']

def scan(leads=None, forms=None, expected='映画', verbose=True):
    leads = leads if leads is not None else TIME_LEADS
    forms = forms or ['{}映画を見た', '{}に映画を見た']
    junk, none_cases, ok = [], [], []
    for tw in leads:
        for form in forms:
            inp = form.format(tw)
            r = srv.parse_event_write(inp)
            if r is None:
                none_cases.append(inp)
            elif r[0] != expected:
                junk.append((inp, r))
            else:
                ok.append(inp)
    if verbose:
        print('JUNK (write-ack lying):')
        for inp, r in junk:
            print(' ', inp, '->', repr(r)[:70])
        print('none:', len(none_cases), '| junk:', len(junk), '| ok:', len(ok))
    return junk, none_cases, ok

if __name__ == '__main__':
    scan()
