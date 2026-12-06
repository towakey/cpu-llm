# 意見募集用コンテンツ(Slack投稿用ドラフト)

新しいDevinセッションで「cpu-llmの意見募集をSlackに投稿して」と指示されたら、
以下をSlackに投稿すること。投稿後は、返信が来たら docs/research-log.md と照合しつつ検討する。

--- ここから投稿文 ---

【意見募集】CPU実用LLM研究(towakey/cpu-llm)のfrontier課題

573k params・CPU数ms/tokenで動く「経験をmemoryに蓄えて想起する」日本語モデルを研究中です。
現状: かな/漢字コピー満点級、memory 49/49、wiki知識の蓄積と想起が半分程度の精度で動作。
詳細はリポジトリの docs/research-log.md / docs/open-questions.md に全て書いてあります。

以下の課題について、アイデア・既知の手法・参考論文などあればコメントください:

1. **copy vector→byte token写像の解像度** ※推論時direct copy decodeで一旦改善(2026-12-06):
   cache valueを `cv_tok_proj(tok_emb)` 空間で最近傍decodeし、高confidence時にhead logitへ直接注入する
   direct copy decodeで、長漢字value diagnostic 5/8→8/8、manyfacts 71/76→76/76、既存ベンチ無退行。
   ただしstrong boostはnoise copyを起こしやすく、hidden-key score gateが必要だった。
   この「推論時にcopy vectorをtoken identityとして読む」設計の妥当性・既存研究との対応を聞きたい。

2. **episode境界をまたぐcontinuation chaining**: 推論時chain boost(直前entry+1優先)でshared-prefix
   copyは解決したが、fact末尾でchain+1が次のepisode先頭へ飛ぶ。write時にepisode idをkeyに
   埋め込む学習が必要か、推論時に検出可能か。

3. **Q19: 長期運用のentry管理**: cap 4096でも無限の経験には限界がある。重要度(想起頻度・recency・
   surprise)ベースのevictionや、古いentryのfast-weight memoryへのconsolidationの設計案を募集中。

4. **first-token選択ミス**: copy continuationは高精度になったが、retrieval初手でwrong factを
   選ぶ例が混雑時に残る。contrastive key学習は有効か。

リポジトリ: https://github.com/towakey/cpu-llm
--- ここまで投稿文 ---
