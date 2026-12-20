#!/bin/bash
set -e
cd /home/ubuntu/repos/cpu-llm
cp memory_server.py /tmp/ms_final4.py
cp test_server_event_memory.py /tmp/test_final4.py
mkdir -p /tmp/docs_final4
cp docs/research-log.md /tmp/docs_final4/research-log.md
cp docs/handover.md /tmp/docs_final4/handover.md
git checkout HEAD -- memory_server.py test_server_event_memory.py docs/research-log.md docs/handover.md
python3 results/patch1209_code.py
python3 results/patch1209_fixture.py
python3 results/patch1209_docs.py
git add memory_server.py test_server_event_memory.py docs/research-log.md docs/handover.md results/patch1209_code.py results/patch1209_fixture.py results/patch1209_docs.py
git commit -q -m "Duration+count double quantity guard (#1209)"
echo "committed 1209"
python3 results/patch1210_code.py
python3 results/patch1210_fixture.py
python3 results/patch1210_docs.py
git add memory_server.py test_server_event_memory.py docs/research-log.md docs/handover.md results/patch1210_code.py results/patch1210_fixture.py results/patch1210_docs.py
git commit -q -m "Relative-clause subject inversion guard (#1210)"
echo "committed 1210"
python3 results/patch1211_code.py
python3 results/patch1211_fixture.py
python3 results/patch1211_docs.py
git add memory_server.py test_server_event_memory.py docs/research-log.md docs/handover.md results/patch1211_code.py results/patch1211_fixture.py results/patch1211_docs.py
git commit -q -m "Te-manner movement particle strip (#1211)"
echo "committed 1211"
python3 results/patch1212_code.py
python3 results/patch1212_fixture.py
python3 results/patch1212_docs.py
git add memory_server.py test_server_event_memory.py docs/research-log.md docs/handover.md results/patch1212_code.py results/patch1212_fixture.py results/patch1212_docs.py results/run_battery10.sh
git commit -q -m "Activity-tsuide fusion guard (#1212)"
echo "committed 1212"
diff <(git show HEAD:memory_server.py) /tmp/ms_final4.py > /dev/null && echo "memory_server MATCHES final" || echo "WARNING: memory_server DIFFERS"
diff <(git show HEAD:test_server_event_memory.py) /tmp/test_final4.py > /dev/null && echo "test file MATCHES final" || echo "WARNING: test file DIFFERS"
