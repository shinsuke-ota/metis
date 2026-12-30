# NestDAQ プラグイン

[NestDAQ](https://github.com/spadi-alliance/nestdaq) の FairMQ プロセス群を、NestDAQ の Redis に直接つないで監視・制御します。NestDAQ 付属の daq-webctl と同じキーとチャネルを使うので、両方を同時に使えます。

仕様策定の方針（理念）と仕様は [SPEC.md](SPEC.md) にまとめています。

## 設定

ノードの担当デバイスを `nestdaq` にし、画面の「接続設定」または `configure` 操作で次を指定します。

| 項目 | 既定値 | 内容 |
| --- | --- | --- |
| registry_url | `redis://127.0.0.1:6379/0` | `--registry-uri` に渡している Redis（`tcp://` 表記も可） |
| metrics_url | `redis://127.0.0.1:6379/1` | `--metrics-uri` の Redis。空欄ならメトリクスを読まない |
| separator | `:` | `--separator` |
| step_timeout | 60 | ラン開始・停止の各段階で全プロセスの状態遷移を待つ秒数 |
| auto_increment | true | ラン停止後に `run_info:run_number` を 1 増やす（daq-webctl の Auto increment と同じ） |
| stop_to_idle | true | 停止時に STOP の後 RESET TASK・RESET DEVICE まで進めて IDLE にする（以前の metis_vue と同じ） |
| restore_ip_seconds | 5 | Redis から消えた IP アドレスを確かめて書き戻す間隔（秒、1〜300）。0 なら書き戻さず警告だけ出す |
| no_data_seconds | 10 | RUNNING のプロセスにデータが流れないまま、この秒数（3〜3600）が過ぎたら知らせる。0 なら知らせない |
| hook_timeout | 60 | pre/post スクリプトの制限時間（秒） |

## 監視値 `nestdaq`

1 秒ごとに `daq_service:<service>:<instance>:fair-mq-state` などを読み、サービスごとの状態数、各プロセスの状態・ホスト・CPU・メモリ・メッセージレート（`metrics:cpu-stat`、`metrics:ram-stat`、`metrics:num-msg`、`metrics:mb`）、ラン番号、トポロジー（5 秒ごと）を流します。監視履歴には、これらの監視値がすべて入ります。

状態判定: Redis に届かなければ `unknown`、ERROR のプロセスか、RUNNING なのにデータを出していない源（Sampler など、入力のないプロセス）があれば `critical`（途中のプロセスだけなら `warning`）、直前のラン開始・停止ジョブが失敗していれば `warning`（IP アドレスが Redis から消えたプロセスがあるときも `warning`）、それ以外は `healthy`。

## 操作

- `start_run {run_number?, services?}`: 足並みの確認 → 番号を設定 → pre-start スクリプト → INIT DEVICE → INITIALIZED 待ち → BIND → BOUND と接続先アドレスの確定待ち → CONNECT → DEVICE READY 待ち → INIT TASK → READY 待ち → `latest_run_number` と `run_start_unix_time` を記録 → RUN → RUNNING 待ち → post-start スクリプト。すでに済んでいる状態遷移は飛ばします。各段階で全プロセスがそろうまで次へ進みません（確かめる内容は [SPEC.md](SPEC.md) の 2.7）。
- `stop_run {services?, increment?}`: pre-stop スクリプト → STOP → RUNNING がなくなるまで待つ →（stop_to_idle なら）RESET TASK → RESET DEVICE → IDLE 待ち → post-stop スクリプト → 番号を 1 増やす。
- `cancel_job`: 待機を打ち切ります。送ったコマンドは取り消しません。
- `set_run_number`、`increment_run_number`、`set_run_comment`（`run_info:run_comment`）、`change_state {command, services?, instances?}`（1 回送るだけで待たない）
- `set_endpoint`、`delete_endpoint`、`add_link`、`delete_link`: `daq_service:topology:*` を書き換えます。プロセスが次に CONNECT するときに使われます。

ラン開始・停止は数秒以上かかるので非同期です。操作はすぐに `{"job_id", "status": "accepted"}` を返し、進捗と結果は監視値の `job` に出ます。どこかのプロセスが時間内に目的の状態にならなければジョブは失敗し、遅れているプロセス名と状態を表示します。自動で再試行はしません。失敗の種類は以前の metis_vue と同じく `run_info:daq_error_status`（`script_error:<キー>`、`wait_for_state_change`、`publish_error`）にも書きます。

## 開始・停止の前後に実行するスクリプト

以前の metis_vue / metis_fastapi と同じ Redis キー `run_info:pre_start_script`、`run_info:post_start_script`、`run_info:pre_stop_script`、`run_info:post_stop_script` にコマンドを置きます。画面の「開始・停止の前後に実行するスクリプト」か `set_hook {name, command}` で設定し、`run_hook {name}` で 1 つだけ実行することもできます。

- スクリプトは NestDAQ プラグインを担当するノードのホストで実行します。実行ファイルは絶対パスで、そのノードの設定（`/setup` の「プログラムを実行できるディレクトリ」、または環境変数 `METIS_PROCESS_ALLOWED_DIRS`）に挙げたディレクトリの中にあるものに限ります（設定時と実行時の両方で確かめます）。引数は続けて書けますが、シェルは通しません。パイプなどが必要ならスクリプトの中に書いてください。
- 環境変数 `METIS_HOOK`、`METIS_RUN_NUMBER`、`METIS_SERVICES`、`NESTDAQ_REGISTRY_URL`、`NESTDAQ_METRICS_URL` を渡します。出力と終了コードは操作ログに残ります。
- pre-start が失敗（0 以外で終了、制限時間超過）すると、状態遷移コマンドを送らずに開始を中止します。post-start、pre-stop、post-stop の失敗は報告して続けます（停止を止めないため）。
- auto run は METIS 側の設定です。旧版の run_info:auto_run_change_* キーやブラウザタブの「制御権」は使いません。

## auto run（一定時間ごとのラン切り替え）

`configure {"auto_run_enabled": true, "auto_run_seconds": 3600}` で有効にします（間隔は 60 秒〜7 日）。画面ではラン制御の「auto run」の行から操作します。

- すべてのプロセスが RUNNING で、`run_info:run_start_unix_time` から間隔以上たつと、ジョブ `auto_run_change` が「停止（番号 +1）→ 開始」を実行します。停止・開始の手順、スクリプト、スケーラー記録、heartbeat frame の切り替えは手動の場合と同じです。
- 切り替えが失敗したら auto run は自動で無効になり、再試行しません。結果はジョブ欄と操作記録に出ます。
- 回線断などで Redis に見えなくなったプロセスがある間は、最長 300 秒、戻るのを待ってから切り替えます。
- 途切れの間に Redis から消えた IP アドレスは、METIS が控えから書き戻します（間隔は `restore_ip_seconds`。操作ログの `restore_ip`。条件は [SPEC.md](SPEC.md) の 2.7）。
- 手動でランを止めると、RUNNING でなくなるので切り替えは起きません。有効のまま次にランを開始すれば、そこから数え直します。

## heartbeat frame の ON/OFF

`configure {"hbf_devices": ["RCNP:clockroot"]}` に AMANEQ プラグインのデバイス（通常はクロック網の root、MikumariClock-Root）を指定すると、ラン開始では RUN で全プロセスが RUNNING になった後に ON、停止では STOP の前に OFF にします。AMANEQ ガイドの「先に TCP 接続、後からフレーム状態をアクティブに／止めるときは先にフレームを idle に」という順序に合わせています。

- 各デバイスには `set_hbf_state {"on": true|false}` を送ります（hul-common-lib の `set_hbfstate` と同じ、MIKUMARI Utility の 0x00B0'0000 への書き込みと読み戻し）。
- 開始時に ON にできなければ、プロセスは RUNNING のままジョブを失敗とし、`daq_error_status` を `hbf_error` にします。停止時に OFF にできなくても STOP は送ります。
- 対象は NestDAQ プラグインのノードから見て下流（子孫）にあるデバイスです。

## 開始・停止時のスケーラー記録（scrdump.sh の置き換え）

`configure` の `snapshot_devices`（例 `["Akeno:amaneq"]`）に挙げたデバイスへ、各段階（`snapshot_stages`、既定は 4 段階すべて）で `read_scalers` 操作を送り、その場で読み直したスケーラー値を記録します。段階ごとの順序は「記録 → スクリプト」です。

- 形式は旧 metis_fastapi の `/scaler/read/data` と同じ `{"header": {"status", "message"}, "payload": {"<IP>-<番号>": {"data", "hbfn", "ts", "diff", "diffHbfn", "diffTs"}}}` です。AMANEQ プラグインの `read_scalers` がこの形で返します（HRTDC の up が `-0`、low が `-1`）。
- 記録はノードの SQLite（`run_snapshots` 表）に残り、`list_snapshots {limit?, run_number?}` で取り出せます。`snapshot_dir` を指定すると `scaler.txt.run001016.post_stop.20261031_011236` のような名前のファイルにも書きます（時刻はノードの現地時刻）。
- スケーラーを読むのは AMANEQ プラグインだけなので、旧版のような suspend/resume は要りません。
- 読めないデバイスがあっても開始・停止は止めず、読めた分を `status: -1` で記録し、ジョブの結果に警告を出します。
- `take_snapshot {stage?}` で今すぐ記録することもできます。

送ったコマンドや書き換えたキーは、すべてノードの操作ログ（`GET /api/operation-log`）に `action` として残ります。

## 試験用の擬似 NestDAQ

`tests/fake_nestdaq.py` は DaqServicePlugin と MetricsPlugin の振る舞いをまねる小さなプログラムです。FairMQ なしで画面を試せます。

```bash
redis-server --port 6379 &
python tests/fake_nestdaq.py --redis redis://127.0.0.1:6379/0 --metrics redis://127.0.0.1:6379/1 --delay 0.3 Sampler=2 Sink=1
```

## 止まったときに IDLE に戻す（reset_to_idle）

ジョブが失敗してプロセスの状態がそろわないときは、画面の「IDLE に戻す」（`reset_to_idle`）を使います。RUNNING には STOP、READY には RESET TASK、DEVICE READY・BOUND・INITIALIZED には RESET DEVICE を、インスタンスごとに送ります。
遷移の途中（INITIALIZING TASK など）で止まったプロセスはコマンドを受け付けないので対象外です。名前を報告するので、そのプロセスを再起動してください。

AmQStrTdcSampler は InitTask で FEMInfo を STFBuilder へ送り終えるまで、STFBuilder は受け取るまで待ち続けます（nestdaq-user-impl、時間切れなし）。両者のチャネルがつながっていないと、2 つとも INITIALIZING TASK のまま止まります。

## デバイスパラメータ

`parameters:<サービス名>` と `parameters:<インスタンス ID>` のハッシュ（ParameterConfigPlugin が InitTask で読む値）を一覧・編集します。
読み先は設定の「パラメータの Redis」です。プロセスに渡している `--parameter-config-uri` と同じ URL を入れてください。
nestdaq の `start_device.sh` と `mq-param.sh` の既定は DB 2（`redis://127.0.0.1:6379/2`）です。
空欄のときは daq_service の Redis（通常 DB 0）をそのまま読むので、既定の構成では一覧が空になります。
