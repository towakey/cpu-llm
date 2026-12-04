

## Q15: 表面形式不変性と個別fact識別性をhidden key内で両立できるか

variety学習でwrite/query表現一般化は完全に解決したが、canonical 100件capacityは99→62/100に低下。β8で99/100まで戻すとcopy系(scaling/episodic/ack)が劣化する。splitkeyの鋭いkeyとvarietyの不変keyは同じ容量を奪い合っているように見える。

聞きたいこと:
- これはkey次元不足か、invariance学習がdiscriminationを破壊する本質的問題か
- fact選択keyとcopy keyを明示分離するアーキテクチャは有効か
- メトリック学習的なcontrastive lossをhidden keyに入れるべきか

