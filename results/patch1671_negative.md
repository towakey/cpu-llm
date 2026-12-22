#1671 NEGATIVE RESULT (2026-12-22, 実験中止・未適用):
suru-noun parity を orthography table sync で開通する構想は**無効**と判明。
分離copy検証で kanji-write+hh-query / hh-write+kanji-query 共に不開通——
suru-frame の write topic extraction と verification comparison の両方が
canonical_event_topic を経由しない。table は object-topic 比較には効くが
suru-activity 比較には届かない。same-script pair は元々開通していたため
table entries は inert——追加しても benefit ゼロ、revert。
suru-noun cross-script parity は documented deep arc(comparison層の
topic/verb 正規化)に帰属——専arc級の深さであることを再確認。
