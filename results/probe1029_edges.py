import sys
sys.path.insert(0,'.')
import memory_server as srv
for text in [
    '5回確認した','昨日5回確認した','母と5回確認した','5回確認しました','5回予約した','五回確認した','3個確認した','確認した',
    '昨日5回点検した','5回連絡した','5回掃除した','5回チェックした',
]:
    print(repr(text),'=>',srv.parse_event_write(text))
