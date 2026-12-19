# 負荷・復帰ベンチマーク

現行版の限界（スループット、デバイス数、中継段数、操作タイムアウト、停止からの復帰）を1台のホスト上で測るスクリプトです。実ノードは `serve.py` で起動し、最上位ノードの親として *sink*（受信時刻を記録する偽の親）を、負荷源として *偽の子*（`/ws/children` に接続して合成の monitor を送る）を使います。

```bash
pip install -r requirements.txt psutil httpx
python -m bench.throughput --devices 10 --rate 1 10 100      # E1 中継1台の処理量
python -m bench.throughput --devices 10 50 100 200 500       # E1 デバイス数依存
python -m bench.throughput --devices 10 --sse 0 10 50        # E5 画面（SSE）接続数
python -m bench.catalog --devices 100 1000 4800 5200         # E2 カタログ量と 16 MiB 上限
python -m bench.depth --depths 0 1 2 4 8 12 --timeouts       # E3 中継段数と操作タイムアウト
python -m bench.recovery                                     # E4 停止・再起動からの復帰
python -m bench.real_tree                                    # E6 実ノード構成での確認
```

各スクリプトは1条件ごとに1行の JSON を出力します。2026-12-19 の結果は `results/2026-12-19/` にあります（4コアのクラウド環境、ループバック通信、Python 3.13）。`pr2_*` は PR #2 のブランチで同じ計測をした結果です。

`depth.py` は一時コピーしたリポジトリに試験用の `sleeper` プラグイン（counter に `sleep`、`block`、`echo` 操作を追加）を置いて使います。リポジトリ本体には追加しません。
