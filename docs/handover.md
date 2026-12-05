# 引き継ぎメモ (2026-12-05時点)

## 現在地

CPU実用の小型日本語memoryモデル(573k params)が完成段階にある。
**任意のかな・カナ・漢字を経験から覚えて想起できる**開語彙memoryが成立。
OpenAI互換API(memory_server)経由でHermesAgentから利用可能。XAMPP CGI・純粋CGI(共用サーバ向け)のデプロイ経路も実証済み。

## 現行bestモデルと運用

- **採用checkpoint**: `checkpoints/japanese_greedy640_mem64_v7_seed1337.pt`(v7digit、v6の全能力+数字)
  - kanji copy 10/10・realword 10/10・scaling 49/49・multiturn全level 10/10・interference全満点・canonical 100件93/100・200件198/200(v4時点)
- serverは `memory_server.py`、v6+generic canonicalizeで稼働中(port 8000)
- 語彙: `data/japanese_greedy512/`(512 tokens、先頭384はgreedy384と完全一致、末尾128がbyte fallback tokens)
- **v7(wiki LM)・v8(generic schema学習)は不採用**。詳細はresearch-log 15/16項

## 重要な技術的教訓(再発防止)

1. **連鎖学習必須**: copy-cacheのkey構造はゼロからの単段階学習では形成されない。INIT_CHECKPOINTによるtransplant連鎖を使う。語彙拡張時はfirst-N index整列を維持すればembedding/headが引き継げる(prepare scriptはbyte tokensを末尾配置でこれを実現)
2. **語彙にあるだけでは不十分**: 文字は学習分布(VALUE_CHARS等)に載っていないとcopy学習信号がゼロ
3. **retrieval失敗はまずentry喪失を疑え**: 200件の壁はkey容量でなくFIFO evictionだった。write-order相関が切り分けテスト
4. **memory機構はsemanticsを持たない**: 「好きなX」schemaは機械的なkey構造として任意factに転用できる(server canonicalizeがこれを利用)
5. **parametric vs episodic干渉**: byte列を予測する回路とcopyする回路は競合する(v7 wiki実験)。小容量モデルで両立は難しい
6. Windows VMではheredocでバックスラッシュエスケープが壊れる——ファイル編集はeditツールを使いast.parseで検証

## 学習レシピ(v6再現、連鎖の最終段)

```
DATA_DIR=data/japanese_greedy512 TOKEN_KEY=1 MEMORY_DIM=64 QUERY_UPDATE=0 MEMORY_AFTER_ATTENTION=1 \
NGRAM_KEY=1 TRIGRAM_KEY=1 SPARSE_KEY=1 REPEAT_KEY=1 LENGTH_KEY=1 COPY_CACHE=1 CACHE_GATE=1 \
HIDDEN_KEY=1 SPLIT_KEY_SCORE=1 MEMORY_KIND=dual ASSOC_RATIO=0 EPISODIC_RATIO=0.4 NEGATIVE_RATIO=0.6 \
DELIM_RATIO=0.35 REPEAT_RATIO=0.25 NOVEL_KIND_RATIO=0.8 CANONICAL_WRITE_RATIO=0 VARIETY_RATIO=0.5 \
PREFIX_RATIO=0.5 WIDE_MULTI=1 WIDE_MAX=20 VALUE_CHARS_FULL=1 KANJI_RATIO=0.3 MAX_ITERS=1500 \
INIT_CHECKPOINT=<前段checkpoint> python train_japanese_instruction.py
```

連鎖系譜: greedy256 wide → (transplant) greedy384 v3 → v4(VALUE_CHARS_FULL) → (transplant512) v5(byte fallback+KANJI_RATIO) → v6(in-vocab漢字mixed)

## 評価スイート

```
CHECKPOINT=<ckpt> MAX_COPY_ENTRIES=4096 python test_memory_scaling.py     # 49問
CHECKPOINT=<ckpt> MAX_COPY_ENTRIES=4096 python test_multiturn.py          # noise 0-8
CHECKPOINT=<ckpt> MAX_COPY_ENTRIES=4096 python test_memory_interference.py
CHECKPOINT=<ckpt> MAX_COPY_ENTRIES=4096 WRITE_MODE=canonical COUNTS=100 python test_memory_manyfacts.py
CHECKPOINT=<ckpt> python test_realword_copy.py / test_kanji_copy.py / test_generic_recall.py
```

## デプロイ

- 直接常駐: `python memory_server.py`(port 8000) — VPS向け
- XAMPP CGI: `cgi-bin/memory_chat.py`(自動backend起動+中継) — 手順は`docs/xampp-setup.md`
- 純粋CGI: `cgi-bin/memory_chat_pure.py`(常駐不要、~2.2s/req) — さくら共用サーバ向け
- HermesAgent: `docs/hermes-agent.md`。baseURLをCGIなら`http://localhost/llm/memory_chat.py`に

## 次の候補(優先度順の目安)

1. **長文passage memory化**: 単純factでなく文章をmemoryに書いて参照する仕組み。RAG的運用の核心。memory write形式の設計が必要
2. **Q19重要度eviction**: 無限の経験に対しcap4096を超えた時の重要度ベース淘汰/階層memory
3. **増分decode**: 生成がO(n²)再計算。KVキャッシュで高速化(CPU実用性のさらなる向上)
4. copy termination/schema両立(Q22の本質解)、大きめモデルでの再挑戦

## 未解決の制約

- 自由な質問への賢い応答はparametric容量の根本限界。memory運用で補う方針
- generic canonicalizeはX≦15文字の単純文のみ
- 同時リクエストでmemoryファイルlost update(純粋CGI版)
- 漢字は語彙外でもbytesで動くが、語彙内漢字との混合表現は copyを困難にすることがある

---

## 2026-12-06追記: Q23セッション

### 完了
- write-echo干渉の特定・修正(commit 7738e89): fact write turnがcontextに残るとfirst-token選択が壊れる。server側で過去のwrite turnをpromptから除去
- SELECTIVE_WRITE=1導入(b31c3a2): fact形以外(query/noise)はmemoryに書かない。失敗がnear-miss化
- HIDDEN_BETA_SCALE/CROWD_BETA_FACTORのenv overrideをmemory_serverに追加(推論時実験用)
- test_hardnegative_copy.py: 接頭共有value対のcopy混線テスト。baseline v7digit 5/6

### Q23の核心(次ターンの主課題)
接頭共有value(日本の首都/日本一高い山)でcopy continuationが混線。copy keyが局所n-gramのみなので構造的に区別不可能(research-log #22)。hard-negative学習はnegative result(#23)。

### 次の本命: continuation keyへのfact binding
write時にepisode/fact識別情報をcopy keyに混ぜるアーキテクチャ改修。候補:
1. write episodeのhidden要約(最初のtoken位置のhidden等)をkey生成時にconcat——key次元+α、要学習
2. 推論時のみのhack: first-token位置の勝者entry spanを特定し、continuationはそのspan後続に重み付け——学習不要だがforward改修が必要
3. WIDE_MULTI学習でbyte-level漢字prefix共有pairを直接混入(かなのみだった前回の改良)——cheapだがtrade-off(scaling -3)の見通し不明

### 注意
- trainingはcheckpoints/japanese_instruction_seed1337.ptに固定出力されるので即rename必須
- test_memory_scaling等はCHECKPOINT env依存——新shell毎にexportが要る(未設定だと旧checkpointで測定してしまう)
- hardneg/hardneg2 checkpointは残っているが不採用
