#!/bin/bash
# commit dance: sequential per-experiment commits reconstructing validated final state
set -e
cd /home/ubuntu/repos/cpu-llm
# stash final validated state
cp memory_server.py /tmp/ms_final.py
cp test_server_event_memory.py /tmp/test_final.py
cp docs/research-log.md /tmp/docs_final/research-log.md
cp docs/handover.md /tmp/docs_final/handover.md
# reset to HEAD (#1199 state)
git checkout HEAD -- memory_server.py test_server_event_memory.py docs/research-log.md docs/handover.md
# #1200
python3 results/patch1200_code.py
python3 results/patch1200_fixture.py
python3 results/patch1200_docs.py
git add memory_server.py test_server_event_memory.py docs/research-log.md docs/handover.md results/patch1200_code.py results/patch1200_fixture.py results/patch1200_docs.py
git commit -q -m "Composite/decimal duration (#1200)"
echo "committed 1200"
# #1201 negative result (docs only)
python3 results/patch1201_docs.py
git add docs/research-log.md docs/handover.md results/patch1201_code.py results/patch1201_fixture.py results/patch1201_docs.py
git commit -q -m "Date+daypart composite negative result (#1201)"
echo "committed 1201"
# #1202
python3 results/patch1202_code.py
python3 results/patch1202_fixture.py
python3 results/patch1202_docs.py
git add memory_server.py test_server_event_memory.py docs/research-log.md docs/handover.md results/patch1202_code.py results/patch1202_fixture.py results/patch1202_docs.py
git commit -q -m "Frequency adverb rejection consistency (#1202)"
echo "committed 1202"
# #1203
python3 results/patch1203_code.py
python3 results/patch1203_fixture.py
python3 results/patch1203_docs.py
git add memory_server.py test_server_event_memory.py docs/research-log.md docs/handover.md results/patch1203_code.py results/patch1203_fixture.py results/patch1203_docs.py
git commit -q -m "Object-first topicalization guard (#1203)"
echo "committed 1203"
# #1204
python3 results/patch1204_code.py
python3 results/patch1204_fixture.py
python3 results/patch1204_docs.py
git add memory_server.py test_server_event_memory.py docs/research-log.md docs/handover.md results/patch1204_code.py results/patch1204_fixture.py results/patch1204_docs.py
git commit -q -m "Count-do fusion guard (#1204)"
echo "committed 1204"
# verify reconstruction matches validated final
diff <(git show HEAD:memory_server.py) /tmp/ms_final.py > /dev/null && echo "memory_server MATCHES final" || echo "WARNING: memory_server DIFFERS"
diff <(git show HEAD:test_server_event_memory.py) /tmp/test_final.py > /dev/null && echo "test file MATCHES final" || echo "WARNING: test file DIFFERS"
