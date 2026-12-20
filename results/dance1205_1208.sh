#!/bin/bash
set -e
cd /home/ubuntu/repos/cpu-llm
cp memory_server.py /tmp/ms_final2.py
cp test_server_event_memory.py /tmp/test_final2.py
cp docs/research-log.md /tmp/docs_final2/research-log.md 2>/dev/null || (mkdir -p /tmp/docs_final2 && cp docs/research-log.md /tmp/docs_final2/research-log.md)
cp docs/handover.md /tmp/docs_final2/handover.md
git checkout HEAD -- memory_server.py test_server_event_memory.py docs/research-log.md docs/handover.md
python3 results/patch1205_code.py
python3 results/patch1205_fixture.py
python3 results/patch1205_docs.py
git add memory_server.py test_server_event_memory.py docs/research-log.md docs/handover.md results/patch1205_code.py results/patch1205_fixture.py results/patch1205_docs.py
git commit -q -m "Mimetic adverb steal batch (#1205)"
echo "committed 1205"
python3 results/patch1206_code.py
python3 results/patch1206_fixture.py
python3 results/patch1206_docs.py
git add memory_server.py test_server_event_memory.py docs/research-log.md docs/handover.md results/patch1206_code.py results/patch1206_fixture.py results/patch1206_docs.py
git commit -q -m "Kakete duration conversion (#1206)"
echo "committed 1206"
python3 results/patch1207_code.py
python3 results/patch1207_fixture.py
python3 results/patch1207_docs.py
git add memory_server.py test_server_event_memory.py docs/research-log.md docs/handover.md results/patch1207_code.py results/patch1207_fixture.py results/patch1207_docs.py
git commit -q -m "Concessive/cause adjunct fusion guard (#1207)"
echo "committed 1207"
python3 results/patch1208_code.py
python3 results/patch1208_fixture.py
python3 results/patch1208_docs.py
git add memory_server.py test_server_event_memory.py docs/research-log.md docs/handover.md results/patch1208_code.py results/patch1208_fixture.py results/patch1208_docs.py results/run_battery7.sh
git commit -q -m "List-etc/until-clause/tsutsu fusion guard (#1208)"
echo "committed 1208"
diff <(git show HEAD:memory_server.py) /tmp/ms_final2.py > /dev/null && echo "memory_server MATCHES final" || echo "WARNING: memory_server DIFFERS"
diff <(git show HEAD:test_server_event_memory.py) /tmp/test_final2.py > /dev/null && echo "test file MATCHES final" || echo "WARNING: test file DIFFERS"
