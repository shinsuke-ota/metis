# NestDAQ プラグイン 仕様

この文書は NestDAQ プラグインの **仕様策定方針（理念）** と **仕様** をまとめたものです。
使い方は [README.md](README.md) を見てください。この文書は、なぜそう決めたかと、何を約束するかを書きます。
仕様を変えるときは、まず第 1 部の方針に照らして判断し、この文書も一緒に直してください。

---

## 第 1 部 仕様策定方針（理念）

### 1. NestDAQ の Redis を唯一の正とする

- NestDAQ の状態・ラン番号・トポロジー・パラメータは、NestDAQ 自身が使う Redis のキーとチャネルを直接読み書きします。METIS は写しを持ちません（例外は、書き戻しに使う起動時の情報の控え。2.7）。
- daq-webctl と同じキーとチャネルを使うので、両方を同時に使えます。どちらから操作しても、もう一方の表示は Redis を通じて追従します。
- METIS が自分で持つのは、METIS 側の設定（接続先、待ち時間、auto run、スケーラー記録の対象など）と操作ログだけです。

### 2. 以前の仕組みと互換にする

- ラン開始・停止の手順、pre/post スクリプトのキー（`run_info:*_script`）、`run_info:daq_error_status` の値、スケーラー記録の形式は、以前の metis_vue / metis_fastapi に合わせます。
- 既存のスクリプトや解析手順を書き換えずに移れることを優先します。
- 互換を崩すときは、理由をこの文書に書きます。例: auto run の「制御権」（ブラウザタブごとの排他）は METIS の設定に置き換えました。

### 3. 自動で再試行しない。失敗は理由と一緒に知らせる

- 目的の状態にならない、届かない、スクリプトが失敗した、といった場合は、その場で止めて報告します。自動の再試行や自動修復はしません。
- 例外は、通信の途切れで Redis から消えた IP アドレスの書き戻しだけです（2.7）。NestDAQ が起動時にしか書かない値で、同じプロセスが動いていることを確かめられ、書き戻さないと次のランを始められないためです。書き戻したことは操作ログに残します。
- 報告には、どのプロセスがどの状態で止まったかと、次に人がとるべき操作の手がかりを含めます。例: INITIALIZING TASK のまま止まったら、再起動してから「IDLE に戻す」。
- auto run は失敗したら自分で無効になります。失敗したまま切り替えを繰り返すことはしません。
- 失敗はメール通知（mail_notify プラグイン）が拾えるよう、監視値の `job` に出します。

### 4. 時間のかかる操作は非同期のジョブにする

- 数秒以上かかりうる操作（ラン開始・停止、スクリプト実行、IDLE に戻す）は、受け付けたらすぐ `job_id` を返し、進捗と結果を監視値の `job` に出します。
- 同時に走るジョブは 1 つだけです。実行中は他のジョブを受け付けません。
- 中止（`cancel_job`）は待機を打ち切るだけで、送ったコマンドは取り消しません。

### 5. 見えるものは観測した事実だけにする

- 表示する状態は Redis から読んだ値です。METIS が「こうなっているはず」と推測した値は出しません。
- 指示した結果と観測した状態が違うときは、違いを表示して知らせます。直すのは人の操作です。

### 6. 推測で設定を補わない。明示した設定に従う

- 接続先などは、設定したとおりに使います。慣習からの推測で読み先を切り替えることはしません。
- 慣習（例: パラメータは DB 2）は、設定欄の説明と文書で案内します。
- 例: デバイスパラメータの読み先は「パラメータの Redis」の設定どおりにします。空欄なら daq_service の Redis を読みます。

### 7. 機器には触らず、機器のプラグインに頼む（モジュール性）

- NestDAQ プラグインは AMANEQ などの機器に直接アクセスしません。heartbeat frame の ON/OFF やスケーラーの読み出しは、そのデバイスのプラグインの操作（`set_hbf_state`、`read_scalers`）として、METIS の木を通じて頼みます。
- こうすることで、ボードへのアクセスは機器のプラグインが一手に引き受け、ボードごとの排他（同時アクセスの防止）が保たれます。
- 対象は NestDAQ プラグインのノードから見て下流（子孫）にあるデバイスです。

### 8. 誰が何をしたかを残す。秘密は残さない

- 送ったコマンド、書き換えたキー、スクリプトの出力と終了コード、ジョブの開始と結果は、すべてノードの操作ログに残します。
- パスワードなどの秘密は、操作ログにも監視値にも出しません。URL 中のパスワードやパラメータ中の秘密らしい項目は伏せます。

### 9. 実行してよいものを限る

- pre/post スクリプトは、ノード設定の「プログラムを実行できるディレクトリ」の中にある実行ファイルに限ります。パスは検索せず絶対パスで指定し、シェルは通しません。確認は設定時と実行時の両方で行います。

### 10. 単純さを優先する

- 新しい機能は、既存の仕組み（監視値、操作、ジョブ、操作ログ）の組み合わせで作ります。プラグイン専用の別経路は作りません。
- 迷ったら、運用者が画面を見て理解できる方を選びます。

---

## 第 2 部 仕様

### 2.1 範囲

| 対象 | 扱い |
|---|---|
| FairMQ プロセスの状態監視 | 対象 |
| ラン開始・停止、状態遷移コマンド | 対象 |
| ラン番号、ランコメント | 対象 |
| トポロジー（endpoint / link）の表示・編集 | 対象 |
| デバイスパラメータの表示・編集 | 対象 |
| メトリクス（CPU、メモリ、メッセージレート） | 対象（読むだけ） |
| pre/post スクリプト、auto run | 対象 |
| heartbeat frame の ON/OFF、スケーラー記録 | 機器のプラグインに頼む |
| プロセスの起動・停止 | 対象外（process プラグインが担当） |
| データが流れているか（MB/s が 0 でないか） | 対象 |
| データの中身の監視 | 対象外 |

### 2.2 読み書きする Redis のキー

| 種類 | キー・チャネル | 読み書き |
|---|---|---|
| プロセスの状態 | `daq_service:<service>:<instance>:fair-mq-state`, `:updatedTime`, `:presence`, `:health` | 読む。`health` の起動時の項目は、消えたときだけ書く |
| プロセスの接続情報 | `daq_service:<service>:<instance>:channel:*`, `:socket:chans.*` | 読む |
| 状態遷移コマンド | pub/sub チャネル `daqctl`（`change_state`、`services`、`instances` は `svc:inst` 形式） | 送る |
| ラン情報 | `run_info:run_number`, `latest_run_number`, `run_comment`, `run_start_unix_time`, `daq_error_status` | 読む・書く |
| スクリプト | `run_info:pre_start_script`, `post_start_script`, `pre_stop_script`, `post_stop_script` | 読む・書く |
| トポロジー | `daq_service:topology:endpoint:<service>:<channel>`、`daq_service:topology:link:<s1>:<c1>,<s2>:<c2>` | 読む・書く |
| メトリクス | metrics DB の `metrics:cpu-stat`, `ram-stat`, `num-msg`, `mb` | 読む |
| パラメータ | パラメータ DB の `parameters:<service>`, `parameters:<instance>`（ハッシュ）、`parameters:<id>:<sub>` | ハッシュは読む・書く、他は読むだけ |

区切り文字は `separator` の設定（`--separator` と同じ、既定 `:`）に従います。

### 2.3 設定（`configure`）

| 項目 | 既定値 | 内容 |
|---|---|---|
| registry_url | `redis://127.0.0.1:6379/0` | `--registry-uri` と同じ。`tcp://` 表記も可 |
| metrics_url | `redis://127.0.0.1:6379/1` | `--metrics-uri` と同じ。空欄ならメトリクスを読まない |
| parameters_url | 空欄 | `--parameter-config-uri` と同じ（nestdaq の既定は DB 2）。空欄なら registry_url を読む |
| separator | `:` | 1〜3 文字 |
| step_timeout | 60 | 各段階で状態遷移を待つ秒数（1〜3600） |
| auto_increment | true | 停止後にラン番号を 1 増やす |
| stop_to_idle | true | 停止時に RESET TASK・RESET DEVICE まで進めて IDLE にする |
| restore_ip_seconds | 5 | 消えた IP アドレスを確かめて書き戻す間隔（1〜300 秒）。0 なら書き戻さない |
| no_data_seconds | 10 | RUNNING のプロセスにデータが流れないとき、知らせるまでの秒数（3〜3600）。0 なら知らせない |
| hook_timeout | 60 | スクリプトの制限時間（1〜3600 秒） |
| auto_run_enabled / auto_run_seconds | false / 3600 | auto run（間隔は 60 秒〜7 日） |
| hbf_devices | なし | heartbeat frame を切り替える AMANEQ デバイスの ID |
| snapshot_devices / snapshot_stages / snapshot_dir | なし / 4 段階すべて / なし | スケーラー記録の対象・段階・ファイル出力先 |

URL は画面と監視値ではパスワードを伏せて表示します。伏せた値がそのまま送り返されたときは、保存済みの値を使います。

### 2.4 監視値 `nestdaq`

1 秒ごとに読み直します（トポロジーは 5 秒ごと、読み出し 1 回の制限時間は 3 秒）。主な項目は次のとおりです。

| 項目 | 内容 |
|---|---|
| online, error, metrics_error | Redis に届いているか、読めないときの理由 |
| summary | 全体の状態のまとめ |
| services | サービスごとの状態数と、インスタンスごとの状態・ホスト・CPU・メモリ・レート |
| run_number, latest_run_number, run_comment, run_start_unix_time, daq_error_status | ラン情報 |
| without_ip | `health` に `hostIp` のないプロセス |
| restoring_ip | `without_ip` のうち、次の確認で自動で書き戻す見込みのもの。画面の警告で「自動で書き戻します」と知らせる |
| no_data | RUNNING なのにデータが流れていないプロセス（`instance`, `kind`, `since`, `text`） |
| topology | endpoint と link |
| parameters, parameter_notifications, parameters_error | パラメータと、keyspace 通知が有効か |
| hooks, hook_timeout | スクリプトの設定 |
| job | 実行中または直前のジョブ（`id`, `operation`, `status`, `step`, `message`, `started_at`, `finished_at`） |
| events | 直近 20 件の操作記録 |
| 設定値 | auto run、hbf_devices、スケーラー記録など（URL は伏せる） |

監視履歴には、監視値がすべて入ります。

### 2.5 状態判定

| 状態 | 条件 |
|---|---|
| unknown | Redis に届かない |
| critical | ERROR のプロセスがある、またはデータの源が RUNNING なのにデータを出していない（`no_data` の `silent`） |
| warning | 直前のジョブが失敗した、`hostIp` の欠けたプロセスがある、または途中のプロセスでデータが止まっている |
| healthy | 上のどれでもない |

### 2.6 ジョブ

- `status` は `running`、`succeeded`、`failed`、`cancelled` のいずれかです。
- 失敗したときは `message` に、遅れているプロセスとその状態、次の手がかりを入れます。
- 失敗の種類は `run_info:daq_error_status` にも書きます（`script_error:<キー>`、`wait_for_state_change`、`publish_error`、`hbf_error`）。ジョブを始めるときに空にします。
- 開始と結果は操作ログに残します。

### 2.7 ラン開始・停止の手順

開始（`start_run {run_number?, services?}`）:

1. 開始前の確認（下の「足並みの確認」）。そろわなければ、何も書かず、コマンドも送らずに中止する
2. ラン番号を設定する
3. スケーラー記録（pre_start）→ pre-start スクリプト。スクリプトが失敗したらコマンドを送らずに中止する
4. INIT DEVICE → INITIALIZED を待つ → 接続相手の数え方を確認する
5. BIND → BOUND を待つ → 全員の接続先アドレスが決まるのを待つ
6. CONNECT → DEVICE READY を待つ
7. INIT TASK → READY を待つ
8. `latest_run_number` と `run_start_unix_time` を記録する
9. RUN → RUNNING を待つ
10. heartbeat frame を ON にする（失敗したら RUNNING のままジョブを失敗にし、以降は行わない）
11. スケーラー記録（post_start）→ post-start スクリプト

停止（`stop_run {services?, increment?}`）:

1. スケーラー記録（pre_stop）→ pre-stop スクリプト
2. heartbeat frame を OFF にする（失敗しても続ける）
3. STOP → RUNNING がなくなるのを待つ
4. stop_to_idle なら RESET TASK → RESET DEVICE → IDLE を待つ
5. スケーラー記録（post_stop）→ post-stop スクリプト
6. auto_increment ならラン番号を 1 増やす

すでに済んでいる状態遷移は飛ばします。開始時の失敗以外（post-start、pre-stop、post-stop のスクリプト、スケーラー記録の失敗）は、報告して続けます。停止を途中で止めないためです。

各段階では、ジョブを受け付けた時点のインスタンスがすべて目的の状態になるまで待ちます。途中でインスタンスが消えた（プロセスが落ちた）ときは、残りを進めずにジョブを失敗にします。

#### 足並みの確認

IDLE のプロセスに CONNECT を 1 回だけ送ると、NestDAQ の各プロセスは INIT DEVICE・BIND・CONNECT を自分のペースで続けて進めます。
METIS は段階を分け、全員が終えるまで次のコマンドを送りません。あわせて次を確かめます（Redis のキーは nestdaq の TopologyConfig が書くもの）。

| いつ | 確かめること | そろわないとき |
|---|---|---|
| 開始前 | 遷移の途中のプロセスがなく、全員が同じ状態にいる | 途中なら step_timeout まで待つ。状態が違えば中止し、「IDLE に戻す」を案内する |
| 開始前と INITIALIZED | 対象のプロセスと、その接続相手の `health` に `hostIp` がある | 書き戻しを試み（下の「消えた IP アドレスの書き戻し」）、それでも欠けていれば中止して、再起動が必要なプロセスを知らせる。欠けたまま接続すると相手が落ちることがある |
| 開始前（IDLE のとき） | 前回の接続相手の一覧（`channel:<名前>:peer`）が消えている。リンクのない bind チャネルの `channel:<名前>` は nestdaq が消さずに残すので、対象にしない | step_timeout まで待つ。強制終了したプロセスの分は `--max-ttl` で消えるので、step_timeout は `--max-ttl` より長くする |
| INITIALIZED | 各プロセスの `channel:<名前>:peer` が、いま居る相手のプロセスと過不足なく一致する | CONNECT に進まず中止する |
| BOUND | bind 側の `bound` が 1、connect 側の `socket:*` にアドレスがある | step_timeout まで待つ |

auto run の切り替えでは、停止の前にも `hostIp` を確かめます。欠けていればランを止めずに切り替えを中止します（次を開始できないとわかっているため）。
`hostIp` の欠けたプロセスは監視値 `without_ip` にも出し、状態を warning にします。

#### 消えた IP アドレスの書き戻し

nestdaq は `health` の `hostIp` などを起動時に 1 回だけ書き、あとは期限（`--max-ttl`）を延ばすだけです。回線断などで更新が期限より長く途切れるとキーが消え、更新が再開しても `hostIp` のないキーになります。
METIS は `restore_ip_seconds` ごと（既定 5 秒）と、開始前・INITIALIZED での `hostIp` の確認の直前に、各プロセスの起動時の項目（`uuid`, `hostIp`, `hostName`, `instanceID`, `serviceName`, `createdTime`）を控え、`hostIp` が消えていたら控えから書き戻します。

次のすべてを満たすときだけ書きます。確認と書き込みは Redis のスクリプト（EVAL）で一度に行います。

- `presence` の `uuid`（nestdaq がプロセスごとに作る値）が、控えたときと同じ。再起動したプロセスや、別の計算機で起動したプロセスには、前の IP を書きません。`presence` は動いているプロセスだけが更新するので、止まったプロセスのキーも戻しません。
- `health` のキーがあり、期限が付いている。キーを新しく作ることも、期限を変えることもしません。
- `hostIp` がない。今ある値は上書きしません。

`restore_ip_seconds` が 0 なら、控えることも書き戻すこともせず、警告だけ出します。

控えは METIS のメモリにだけあります。METIS の起動前に消えていた IP と、`--id` を指定して起動したプロセス（`presence` がない）は書き戻せず、これまでどおり警告します。手で `hostIp` を入れたプロセスは、それ以降の途切れでは書き戻します。
ほかに途切れで消えるのは `channel:*` と `socket:*` ですが、次の INIT DEVICE 以降でプロセスが書き直すので、書き戻しません。

#### データが流れているかの確認

RUNNING は「動けと言われた」ことしか表しません。たとえば AmQStrTdcSampler は、ラン開始時にボードへ接続できなくても RUNNING になり、そのランの間はつなぎ直しません（nestdaq-user-impl の PreRun と ConditionalRun）。
そこで、RUNNING の各プロセスの入出力（`metrics:mb`）を 1 秒ごとに見て、0 のまま `no_data_seconds` が過ぎたら、画面・サマリー・操作ログ（`no_data`）で知らせます。データが戻ったら、それも操作ログに残します。

| kind | 条件 | 意味 |
|---|---|---|
| silent | 入力のチャネルがなく、出力が 0 | データの源が止まっている |
| blocked | 入力はあるが、出力が 0（前に出力したことのあるプロセスだけ） | そのプロセスで止まっている。TimeFrameBuilder は、1 台分でも欠けた time frame を既定では捨てるので、これになる |
| starved | 入力が 0 で、出力もない | 上流で止まっている |

AmQStrTdcSampler は、ボードから 1 秒間データが来ないと空のメッセージを送ります。そのため silent のうち、メッセージ数だけが 0 でなければ「ボードにつながっているが、ボードがデータを出していない」、メッセージもなければ「つながっていないか、送信が詰まっている」と区別します。

- ジョブの実行中は数えません。heartbeat frame は RUNNING の後に ON、STOP の前に OFF にするためです。
- メトリクスのないプロセス（metrics_url が空、`rateLogging` が 0 など）は判定しません。
- Redis への更新が途切れたプロセスは、最後の値が残るので判定できません。この場合は下流の starved として現れます。
- 知らせるだけで、ランの停止や再開は自動で行いません。

### 2.8 その他の操作

| 操作 | 内容 |
|---|---|
| change_state | 状態遷移コマンドを 1 回送る（待たない） |
| reset_to_idle | RUNNING には STOP、READY には RESET TASK、DEVICE READY・BOUND・INITIALIZED には RESET DEVICE を、インスタンスごとに送る。遷移の途中で止まったプロセスは対象外で、名前を報告する |
| cancel_job | 待機を打ち切る |
| set_run_number, increment_run_number, set_run_comment | ラン情報を書く |
| set_hook, run_hook | スクリプトを設定する、1 つだけ実行する |
| set_endpoint, delete_endpoint, add_link, delete_link | トポロジーを書き換える。プロセスが次に CONNECT するときに使われる |
| set_parameter, delete_parameter | パラメータのハッシュを書き換える。キーがハッシュ以外ならエラー |
| enable_keyspace_notifications | パラメータ用 Redis の `notify-keyspace-events` を `AKE` にする（daq-webctl と同じ） |
| take_snapshot, list_snapshots | スケーラーを今すぐ記録する、記録を取り出す |

### 2.9 auto run

- すべてのプロセスが RUNNING で、`run_start_unix_time` から設定した間隔以上たつと、ジョブ `auto_run_change` が「停止（番号 +1）→ 開始」を行います。手順は手動のときと同じです。
- 失敗したら auto run を無効にして保存します。
- RUNNING でなければ切り替えません。
- 直近 300 秒以内に見えていたプロセスが Redis から消えている間は、切り替えを待ちます。回線断の間に、つながっているプロセスだけで切り替えてしまうのを防ぐためです。300 秒たっても戻らなければ、終了したものとして切り替えます。

### 2.10 デバイスパラメータ

- ParameterConfigPlugin が InitTask で読むハッシュを表示・編集します。
- 変更がプロセスに届くには keyspace 通知（`K` と `A` または `h`）が必要です。無効なら画面で知らせ、有効にする操作を用意します。
- 多くのデバイスは、変更を次の INIT TASK から使います。画面では、各行がいつ反映されるかをインスタンスの状態から示します。

### 2.11 スクリプト

- 実行ファイルは「プログラムを実行できるディレクトリ」の中に限ります。引数は書けますが、シェルは通しません。
- 環境変数 `METIS_HOOK`、`METIS_RUN_NUMBER`、`METIS_SERVICES`、`NESTDAQ_REGISTRY_URL`、`NESTDAQ_METRICS_URL` を渡します。
- 出力（先頭 2000 文字）と終了コードを操作ログに残します。

### 2.12 スケーラー記録と heartbeat frame

- スケーラー記録は、`snapshot_devices` の各デバイスに `read_scalers` を送り、旧 metis_fastapi の `/scaler/read/data` と同じ形式で、ノードの SQLite（`run_snapshots` 表）と、指定があればファイルに残します。読めないデバイスがあっても開始・停止は止めません。
- heartbeat frame は、`hbf_devices` の各デバイスに `set_hbf_state` を送ります。ON は RUNNING になった後、OFF は STOP の前です（AMANEQ ガイドの順序）。

### 2.13 既知の制約

- 遷移の途中で止まったプロセスは、METIS からは戻せません。プロセスの再起動が必要です（AmQStrTdcSampler と STFBuilder の FEMInfo のやりとりは時間切れがありません）。
- DEVICE READY は接続処理を終えたという意味で、TCP がつながったことまでは Redis からわかりません。接続後に切れた場合は INIT TASK の待ち時間切れとして現れます。
- Redis との TCP 接続そのものが切れると、NestDAQ のプロセスはコマンドの受信をやめたまま、状態の更新だけを再開することがあります（DaqServicePlugin::SubscribeToDaqCommand）。この場合は次の停止が時間切れになり、プロセスの再起動が必要です。
- 時刻の比較は METIS のノードの時計で行います。Redis 側の `updatedTime` の時刻ずれは、待ち時間に影響しません。

### 2.14 試験

- `tests/test_nestdaq.py` が、実際の redis-server と擬似 NestDAQ（`tests/fake_nestdaq.py`）で、上の手順・失敗時の報告・パラメータ・auto run・heartbeat frame・スケーラー記録を確かめます。
- 仕様を変えたら、この文書と試験を一緒に直してください。
