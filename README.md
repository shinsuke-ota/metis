# ３ノードの時刻デモ

同じ `node:app` を A（ルート）、B（中間）、D（時計つきエッジ）として起動します。各ノードは下位ノード用 WebSocket サーバーを持ち、上位が指定されているときだけ上位へ接続します。中央とエッジは固定的なプログラム種別ではなく、接続に対する役割です。ノード ID・接続先・担当デバイスは各ノードの SQLite に保存します。

## 起動

Python 3.10 以降を使用し、`pip install -r requirements.txt` を実行します。画面をビルドするときは Node.js と pnpm を使用します。ビルド済みの `devices/clock/dist/clock.js` は配布物に含まれています。

```bash
pnpm install --frozen-lockfile
pnpm build
```

画面を編集しないときは pnpm のコマンドを実行せずに起動できます。以下の３つの端末を使い、いずれもこのディレクトリで起動してください。`--data-dir` は同じホストでノードごとに異なる SQLite を使うための保存先です。

`serve.py` は Ctrl+C 時に監視配信と上位ノードへの接続を終了し、残った接続を最大５秒待ちます。必要なら `--shutdown-timeout 10` のように調整できます。

```bash
python serve.py --port 8000 --data-dir ./run/A
```

```bash
python serve.py --port 8001 --data-dir ./run/B
```

```bash
python serve.py --port 8002 --data-dir ./run/D
```

各ノードの `/setup` を開き、次のように保存します。保存した接続先は直ちに反映され、次回起動時に復元されます。

| ポート | ノード ID | 上位ノード WebSocket URL | 担当デバイス |
| --- | --- | --- | --- |
| 8000 | A | 空欄 | なし |
| 8001 | B | `ws://127.0.0.1:8000/ws/children` | なし |
| 8002 | D | `ws://127.0.0.1:8001/ws/children` | clock |

同じ設定は `GET /api/config` と `PUT /api/config` からも取得・更新できます。例：

```bash
curl -X PUT http://127.0.0.1:8002/api/config \
  -H 'Content-Type: application/json' \
  -d '{"node_id":"D","parent_ws":"ws://127.0.0.1:8001/ws/children","device_plugin":"clock"}'
```

http://127.0.0.1:8000 、 http://127.0.0.1:8001 、 http://127.0.0.1:8002 のどれからでも D の時計画面を開けます。例えば A から時刻を要求するには以下を実行します。

```bash
curl -X POST http://127.0.0.1:8000/api/devices/D/operations \
  -H 'Content-Type: application/json' \
  -d '{"operation":"get_time","parameters":{}}'
```

B を止めても D のローカル画面と操作 API は動作します。B が再起動すると D が再接続し、A にも再登録されます。画面プラグインはカタログ内で上位に複製し、ブラウザはアクセス先ノードから読み込みます。

監視値は担当ノードで変化した時点で `monitor` メッセージとして上位へ転送され、画面の監視イベントにも即時通知されます。操作後にも `monitors()` を取得して通知します。担当デバイスが外部要因で変化した場合に備え、ローカルの監視値取得は１秒周期でも行います。カタログ全体はデバイスの追加・削除、画面または状態の変更時に転送します。

## ノードの状態

各ノードは自身、担当デバイス、直結する子ノードの状態から `healthy`、`warning`、`critical`、`unknown` のいずれかを判定します。判定ルールは各ノードの `state_policy.py` の `evaluate(self_state, device_state, children)` を編集して定義します。変更後はそのノードを再起動してください。戻り値は `(状態名, 理由)` です。複数条件の優先順位は関数の条件分岐の順番で決まります。担当デバイスがないノードでは `device_state` は `None`、状態取得に対応しないプラグインでは `unknown` です。時計プラグインの `status()` は `healthy` を返します。

子が切断した場合、親は子の最後の状態と切断フラグを保持し、判定には `unknown` を渡します。上位との接続が切れても各ノードのローカル判定は継続します。状態変化は WebSocket で親へ通知され、`GET /api/states` と `GET /api/states/events` で自身と直結する子の状態・理由・遷移時刻を取得できます。画面のデバイスタブにも各デバイスを担当するノードの状態を表示します。接続前に存在した子の一覧は永続化しないため、ノード自体を再起動した直後には再接続するまで子を把握できません。

## Counter を複数台つなぐ

`devices/counter` と `devices/counter_summary` は `_template` をもとにした独立プラグインです。A（8000）の `/setup` で担当デバイスを `counter_summary` に設定します。C1（8003）と C2（8004）の担当デバイスをそれぞれ `counter` にし、異なるノード ID で親の `/ws/children` に接続します。１ノードの担当デバイスは１つのままです。

```bash
python serve.py --port 8003 --data-dir ./run/C1
python serve.py --port 8004 --data-dir ./run/C2
```

両ノードの親接続先に `ws://127.0.0.1:8000/ws/children` を設定します。中間ノード B を経由することもできます。A のトップページで A のタブを選び、Counter Summary 画面に集約対象を登録します。まだ接続していない C3 も先に登録できます。登録には Device ID と表示名、監視名、値のキーを指定します。省略時は監視名 `count`、カウントのキー `count`、レートのキー `rate` です。API からの設定例：

```bash
curl -X POST http://127.0.0.1:8000/api/devices/A/operations \
  -H 'Content-Type: application/json' \
  -d '{"operation":"configure","parameters":{"sources":[{"device_id":"C1","label":"左"},{"device_id":"C2","label":"右"},{"device_id":"C3","label":"将来追加"}]}}'
```

一覧は `counter_summary` の `summary` 監視値として流れ、通常の `/api/devices/A/monitors/summary/events` からも取得できます。対象の設定は A の SQLite に保存し、再起動後にも復元します。未接続・切断中は `unknown` と表示し、受信済みの値があれば最後の値を残します。カウントとレート自体は counter ノードのプロセス再起動後に初期値へ戻ります。ホスト画面や共通 API は counter の監視名・フィールドを知りません。

C1/C2 を A に直結した後で B の下へ付け替えた場合も、A は切断した旧経路の記録より B 経由の接続中の経路を優先します。確認には A と B の `/api/devices` を比較し、A の `/api/states` で直結していた C1/C2 が切断、B が接続中になっていることを確認できます。
旧経路の子が別の接続中の子を経由して到達できる場合、その切断履歴は A の状態判定から除外されます。`/api/states` の各子には `reconnected_via` と `included_in_state` が表示されます。別経路でも到達できなくなると、旧経路の切断は再び `unknown` の判定対象になります。

counter は初期レート 1 回/秒で動きます。例えば親から C1 のレートを変更します。

```bash
curl -X POST http://127.0.0.1:8000/api/devices/C1/operations \
  -H 'Content-Type: application/json' \
  -d '{"operation":"set_rate","parameters":{"rate":12}}'
```

指定できるレートは 0〜1000 回/秒で、小数にも対応します。経過時間とレートの積を累積し、整数部分だけカウントを増やします。0 または 20 超は `critical`、0 超 1 未満または 10 超 20 以下は `warning`、1〜10 は `healthy` です。境界は `devices/counter/plugin.py` の `status()` で変更できます。Counter Summary の `status()` は登録された対象の状態を集約します。ノード全体の集約ルールは `state_policy.py` で変更します。現在、カウント・設定レート・ノード側の切断履歴はプロセスを再起動すると復元されません。

`Contents.vue` を編集して `pnpm build` を実行したら D を再起動します。画面ファイルの SHA-256 をプラグインの revision として登録し、A の画面は約３秒ごとに revision を確認します。変更があれば新しい URL からモジュールを読み込み、表示中のコンポーネントを入れ替えます。A と B の再起動やブラウザの再読み込みは不要です。Vue のモジュールは読み込んだタブから削除できないので、開発中に多数回更新したタブは適宜再読み込みしてください。

`node.py` は時計の種類、操作、監視名、画面のファイル名を知りません。起動時に `devices/<name>/plugin.py` があるパッケージを自動検出し、設定画面に表示します。`devices/_template/` はコピー用のテンプレートで、そのままでは読み込みません。新しいプラグインはこのテンプレートを複製するか、Git submodule で `devices/<name>` に配置し、`pnpm build` で全プラグインの画面をビルドしてノードを再起動します。個別のビルドは `pnpm build:device <name>` です。ファイル構成と実装契約は `devices/_template/README.md` を参照してください。

各プラグインの画面は `Contents.vue` に記述します。共有の `devices/entry.js` がビルド対象の画面を読み込みます。既存のプラグインは `Contents.vue` がない場合に従来の `entry.js` でビルドできます。時計の場合、`pnpm build` で生成した `devices/clock/dist/clock.js` を時計デバイスが登録します。ビルドでは Vue 本体を外部依存にし、各ノードの画面と時計画面が同じ Vue インスタンスを使います。デバイス側は `operate(name, parameters)`、`monitors()`、画面の `manifest` と `assets` を提供します。中間ノードとルートノードは追加設定なしで上位へ伝えます。

## ノード間プロトコル

ノード間のメッセージは `protocol.py` のスキーマで検証します。各メッセージは `type` とプロトコル版 `v`（現在 2）を持ちます。`v` のないメッセージは版 1 として扱い、版 1 のノードとも接続できます。子は `hello` で自分の版と配下のノード ID（`subtree`）を送り、親は `welcome` で合意した版とルートからの経路（`path`）を返します。版 1 の親は `welcome` を返さないので、子は３秒待って版 1 で通信します。形式が不正なメッセージはログに記録して無視し、接続は維持します。

**ノード ID の重複と循環**　各ノードは子から届く `topology`（配下のノード ID）と親から届く `ancestry`（ルートからの経路）で木全体の ID を把握します。接続時に子の配下に自分・祖先・別の枝と同じ ID があれば、親はその子を拒否します（重複は close code 4002、自分または祖先を含む場合は 4003）。後から別の枝で重複が分かった場合は、重複した ID だけを `conflict` で下へ伝え、そのノードの直上のノードが切断します。途中のノードや枝全体は切断しません。拒否されたノードは 10 秒ごとに再接続を試み、理由を `/api/states` の `topology.upstream_error` に表示します。各ノードの `topology` には祖先、配下の ID、子ごとの版、最近の競合も表示します。

**操作のタイムアウト**　子ノードへ転送する操作の応答待ちは `/setup` の「操作のタイムアウト」（既定 5 秒、環境変数 `NODE_REQUEST_TIMEOUT`）で設定します。API では `{"operation": ..., "parameters": ..., "timeout": 30}` のように操作ごとに指定できます。中間ノードは残り時間から少し短くして下へ転送するので、障害に最も近いノードが応答を返します。タイムアウトは HTTP 504、経路の切断は 503 です。応答待ちの間に子が切断すると、タイムアウトを待たずに 503 を返します。

**カタログの差分転送**　接続直後は全体のカタログを送り、その後は通し番号つきの `catalog_delta`（追加・変更したフィールド・削除）だけを送ります。状態だけが変わっても画面プラグインの JavaScript は再送しません。親が番号の欠落を検出すると `catalog_resync` を送り、子は全体を送り直します。版 1 の親には従来どおり全体を送ります。

**読み取り時刻**　`monitor` とカタログは、値のほかに `read_at`（項目のまとまりごとの読み取り時刻、UNIX 時刻のミリ秒）を運びます。値が同じで読み直しただけのときは、時刻だけの `read_times` を送ります。どちらも、`welcome` の `features` に `read_times` がある親にだけ送ります。

## NestDAQ とプロセス管理

`devices/nestdaq` は NestDAQ の Redis に直接つなぎ、FairMQ プロセスの状態・メトリクス・ラン番号・トポロジーを監視し、ラン開始・停止、ラン番号の設定、トポロジー（エンドポイントとリンク）の編集を行います。`devices/process` は各ホストで `start_device.sh` などのプログラムを起動・停止します。詳しくは各ディレクトリの README を参照してください。依存パッケージ `redis` を `requirements.txt` に追加しています。

## 一括設定

`metis_config.py` は、多数の機器を1つの YAML ファイルでまとめて設定します。書き方はどの機種でも同じです（`examples/devices.yaml`）。

```yaml
- target: TDC                    # ノード（: なし）。register だけが使う
  url: http://127.0.0.1:8001
  set: {parent_ws: "ws://127.0.0.1:8000/ws/children"}

- target: TDC:tdc[001-100]       # 機器。[001-100] で100台、{n} はその番号
  plugin: amaneq
  set:
    host: 192.0.2.{n}
    bypass: 2

- target: TDC:tdc002             # 違う機器だけ、後から上書き
  set:
    mask: [3, 17]

- target: HV:hv1
  plugin: iseg
  set: {url: "ws://192.0.2.210:8080", username: admin, password: "${ISEG_PASSWORD}"}
  channels:
    1234567/0-15: {voltage_min: 0, voltage_max: 1500}   # シリアル番号/チャンネル
```

```bash
python metis_config.py items amaneq            # 書ける項目と意味を表示する（機種を省くと全機種）
python metis_config.py register devices.yaml   # 担当ノードに機器を登録する
python metis_config.py check devices.yaml      # 機器の値を読み、違うところを表示する（書かない）
python metis_config.py apply devices.yaml      # 違いを表示し、確認のうえ、違うところだけを書く
```

- 照合と適用はルートノード（`--url`、既定は `http://127.0.0.1:8000`）の API だけを使うので、直接つなげない子ノードの機器にも届きます。登録はノードの設定を変えるので、`url` に書いた各ノードへ直接つなぎます。今ある登録は消しません。
- 同じ項目を2回書くと、後の記述が優先です。書いていない項目は照合も変更もしません。AMANEQ の `mask` は、マスクするチャンネルをすべて書きます。
- `${NAME}` は環境変数に置き換わります。パスワードはファイルに書かず、こちらを使ってください。
- 項目名や値の誤りは、機器に書く前にまとめて表示して止まります。ファームウェアで決まる範囲は、接続先が未設定の機器ではまだわからないので、その機器に書く直前に確かめます。1台で通信に失敗しても、ほかの機器は続けます。自動の再試行はしません。
- `apply --initialize` は、先に機器を初期化（AMANEQ はボードのリセット）します。指定しなければ初期化しません。測定中は使わないでください。
- HV と低圧電源の設定電圧・電流、出力の ON/OFF は照合だけで、一括では書きません。RPH-034 の値はレジスタの生の値です。
- 書き込み専用の項目（AMANEQ の `user_register`、iseg の `password`）は照合できないので、適用のたびに送ります。
- 1つのノードで受け持てる台数には限りがあります。模擬の Str-HRTDC（メザニン1枚、更新周期1秒）では、1台あたりノードの CPU を約 4% 使いました。20台前後を超えるときは、`scaler_interval` を長くするか、ノードを分けてください。
- `--only 'TDC:*'` で対象を絞り、`--yes` で確認を省きます。ファイル名を `-` にすると標準入力から読みます。同じ形の JSON を出力するスクリプトは `python make_devices.py | python metis_config.py apply - --yes` のように使えます。

使える項目は `metis_config.py items` で見られます。元になる宣言は、各プラグインの `manifest.json` の `write_config` です。新しい機種の対応方法は `devices/_template/README.md` を参照してください。

## サマリーページ

各ノードの `/summary` で、そのノードから見える機器の状態を１枚で表示します（閲覧専用）。上段に状態ごとの台数と「確認が必要なもの」、下にプラグインごとのカードを出します。１秒ごとに `GET /api/summary` を読みます。機器名から `/?device=<デバイス ID>` で機器の画面を開きます。

「編集」を押すと、表示中のページのままカードを並べ替え、載せる機器・項目・幅を選べます。ページは `/summary/<URL>` に分かれるので、画面ごとに別のページを映せます。何も変えなければ、つながっている機器の種類ごとのカードが自動で並びます。台数と「確認が必要なもの」は、どのページでも全機器が対象です。並びは表示しているノードの SQLite に保存して全員で共有し、保存は操作ログに残ります。編集中にほかの人が保存した場合は、上書きせずに知らせます（`GET/PUT /api/summary/layout`）。

カードの中身は `devices/<name>/summary.py` の `cards(devices, options)` と `problems(device)`、編集画面で選べる項目は `options(devices)` で決めます。監視値を読むだけの関数で、使える部品は `devices/summary.py` にあります。このファイルがないプラグインは機器名と状態の表だけになります。画面のビルドは不要です。

「◯分前から」は表示しているノードが問題を検出した時刻からの経過です。ノードの起動時や機器の再接続時にすでに起きていた問題は「◯分以上前から」と表示します。この記録は保存しないので、ノードを再起動すると数え直します。

### グラフ

編集画面の「カードを追加」で「グラフ」を選ぶと、機器の値や計算値の時間変化を表示できます。期間は 10 分から 7 日まで、値は１枚に 24 個までです。単位が違う値は、縦に並べて描きます。値が途切れた区間は線をつなぎません。

監視履歴（`monitor_db`）を保存しているノードでは、値を選ぶとすぐに、履歴に残っている過去の値から描きます。長い期間は新しい側から順に読み込みます。計算値の過去は、その計算値を登録したときからです。あとから追加した式を、過去の値にさかのぼって計算することはしません。

選択欄の「チャンネル対応の呼び名」からは、`experiment_map` に登録した呼び名で選べます。呼び名のグラフは、モジュールを替えたときも、それぞれの期間に対応していた機器の値をつなげて描きます。

監視履歴がないノードでは、保存済みのグラフのカードに載せた値と、すべての計算値だけを記録し、カードを保存したときから描きます。描画用の記録は、直近１時間は１秒ごと、それより前は 10 秒ごとの平均・最小・最大を、表示しているノードの `node.trends.sqlite3` に８日間残します。測定値の保存には監視履歴を使ってください。

グラフと式で使える値は、`devices/<name>/readings.py` の `readings(monitors)` で決めます。`{キー: (表示名, 単位, 値)}` を返す関数です。同じファイルの `STORED` に監視履歴での項目名を書くと、過去の値も描けます。`UNITS` には値の単位を書きます（「監視履歴」を参照）。`GET /api/readings` で一覧、`GET /api/trends?span=3600&series=<デバイス ID>/<キー>` で記録を取得できます。

## 計算値

管理プラグイン `calculated_values` は、ノードから見える機器の値を式で計算します。`/setup` で、通常はルートノードに追加します。結果は監視値 `values` の `items` に出るので、サマリーページ、グラフ、監視履歴、ほかのプラグインから使えます。

```
rate('TDC:tdc1', 3) + rate('TDC:tdc1', 5)
```

機器の値は `名前('ノード:機器', 番号)` と書きます。使える値は画面の選択欄に出ます。使える演算は、四則と `%`、かっこ、比較（結果は 1 か 0）、`and` `or` `not`、ビット演算、`min` `max` `abs`、`pick(番号, 0番の値, 1番の値, …)`、ほかの計算値の ID です。元の値が途切れたとき、0 で割ったとき、`pick` の番号に対応する値がないときは、`value` を `null` にして `error` に理由を入れます。

「時間で積算する」を選ぶと、式の値 × 秒を足していきます。積算する条件と、値が変わると 0 に戻す式（ラン番号など）を付けられます。積算値は約 10 秒ごとに保存し、再起動しても続きから数えます。元の値がなかった時間と、ノードが止まっていた時間は足さずに `missing_seconds` に数えます。

「ビーム電流（BIC1000C）を追加」は、AMANEQ のスケーラーで数えた信号から、レンジ、ビーム電流、積算電荷を登録します。電流は「CI Rate（kHz）× レンジ」で、レンジによらず nA で計算します。レンジ信号は負論理で、4 本ともレートが 0 のときは対応するレンジがないため計算しません。

## 監視履歴

`/setup` の「監視履歴」に保存先を指定したノードは、自分と配下のノードの**すべての機器のすべての監視値**を保存します。親ノードだけに指定すれば足ります。空欄（初期値）では保存しません。プラグインや項目の選択はなく、新しいプラグインの値もそのまま入ります。

保存先は、SQLite ファイルのパスか、PostgreSQL + TimescaleDB の接続先です。どちらでも表と列は同じです。

| 表 | 中身 | 残す期間 |
|---|---|---|
| `series` | 項目の番号、機器、項目名、読み取りのまとまり、種類、単位 | ずっと |
| `sample` | 数値。読むたびに 1 行 | 31 日 |
| `sample_1m` | 1 分ごとの平均、最小、最大、読んだ回数 | ずっと |
| `change` | 状態、文字列、設定値など。変わったときに 1 行。`number` も `text` も空なら、消えた | ずっと |
| `read_period` | 読めていた期間 | ずっと |
| `experiment`、`channel_map` | 実験とチャンネルの対応 | ずっと |

- どの項目を `sample` に入れるかはプラグインが `history_kinds()` で決めます。決めていなければ、数値は `sample`、ほかは `change` に入ります。
- 時刻は UNIX 時刻のミリ秒で、機器につながっているノードのプラグインが値を読み取った時刻です。途中のノードと親は書き換えません。ノードの時計がずれていると記録もずれるので、NTP などで合わせてください。5 秒以上のずれはログに出し、`/api/states` の `topology.clock_offsets` に秒数を出します。
- 値は、次の行までか、読めなくなるまで続きます。読めていた期間は `read_period` に、いっしょに読む項目のまとまり（`read_group`。AMANEQ なら `amaneq/channels` と `amaneq/xadc` など、空文字はほかのすべて）ごとに残ります。`change` に行がない間に「同じ値だった」のか「読めていなかった」のかは、これで区別します。読み取りがいつもの間隔の 3 倍（最短 10 秒）を超えて途切れると期間を分け、再開したときに値をすべて書き直します。
- 読み取り時刻を送らない古い版の子ノードの値は、数値も変わったときだけ `change` に書きます。時刻は親が受け取った時刻です。
- 設定値や状態も、監視値に出ているものは入ります。AMANEQ のマスクと TDC レジスタは、METIS から読むか書くかしたときの値です。
- 「保存のしかた」を「一定周期ごと」にすると、その周期ごとに見た値だけを保存します。保存量を減らしたいときに使います。
- 保存しない項目もあります。AMANEQ のスケーラーで「監視履歴に保存するチャンネル」を OFF にしたもの、NestDAQ の `polled_at`、計算値の `text` と `at`（値と時刻の繰り返し）です。
- 子ノードとの通信が切れている間の値は、親の履歴には入りません。
- パスワードなどの秘密の値は `***` に置き換えます。

数値は、接頭辞なしの国際単位系に直して保存し、単位を `unit` に入れます。iseg の電流が `nA` でも `µA` でも、`A` の値になります。1 分値や積分は、機器が使う単位を気にせず計算できます。

| 機器 | 単位 |
|---|---|
| iseg | 電圧 `V`、電流 `A`（機器が返した単位から直す） |
| AMANEQ | レート `Hz`、温度 `℃` |
| NestDAQ | 入出力 `B/s` |
| 計算値 | 登録した単位から接頭辞を取ったもの（`nA` なら `A`） |
| RPH-034 | 生の値のまま。`unit` は空（1 目盛りの大きさが分かれば `UNITS` に書けます） |

変換は、プラグインの `readings.py` に `UNITS` で書きます。`"Hz"` のように監視値の単位を書くか、生の値なら `(0.25, "V")` のように 1 目盛りの大きさと単位を書きます。書いていない項目はそのままの値で、`unit` は空です。画面、グラフ、計算値の式で使う単位は変わりません。機器が返した単位も、項目（iseg なら `.../unit`）として残ります。1 つの項目の `unit` が変わると、`series` の行が分かれます。

項目名は監視値の構造をそのままつないだもので、一覧の要素は番号や名前で表します。機器名と項目名で引くときは、次のビューを使います。

| ビュー | 中身 |
|---|---|
| `value_log` | すべての値。数値は `number`、文字列は `text`。`at` は読める形の時刻（SQLite では UTC） |
| `sample_log`、`minute_log`、`change_log` | 表 `sample`、`sample_1m`、`change` を 1 つずつ |

```sql
-- 保存されている項目
SELECT device_id, item, kind FROM series ORDER BY 1, 2;
-- AMANEQ の ch 35 のレート
SELECT at, number, unit FROM value_log
WHERE device_id = 'daq1:amaneq' AND item = 'amaneq/channels/35/rate' ORDER BY at_ms;
-- 同じものの 1 分値（31 日より前も残る）
SELECT at_ms, mean, low, high FROM minute_log
WHERE device_id = 'daq1:amaneq' AND item = 'amaneq/channels/35/rate' ORDER BY at_ms;
-- 読めていた期間（interval_ms は読み取りの間隔）
SELECT read_group, from_ms, until_ms, interval_ms FROM read_period WHERE device_id = 'daq1:amaneq' ORDER BY 1, 2;
```

データベースに書けない間も監視は続き、値はノードのデータベースと同じ場所の `….waiting-….sqlite3` に溜まります。書けるようになると、古い順に書きます。ファイルは保存先ごとに別なので、保存先を変えると、前の保存先の残りは、元の保存先に戻すまで書かれません。4 GB を超えると古いものから捨てます。状態は `/setup` と `/api/states` の `history`（`waiting` は書かれていないまとまりの数、`error` は書けない理由）で分かります。

### SQLite ファイルに保存する

- METIS を動かす計算機のディスクに置いてください。NFS などのネットワーク上のディスクには置けません。ほかの計算機から読むときは PostgreSQL を使ってください。
- 動作中は `-wal` と `-shm` の付いたファイルが並びます。書いたばかりの値が入っているので、消さないでください。METIS を終了すると消えます。
- 動作中にコピーするときは、`cp` ではなく `sqlite3 monitor.sqlite3 ".backup コピー先"` を使います。

### PostgreSQL に保存する

TimescaleDB の Community 版が必要です。表は METIS が作り、圧縮、1 分値、31 日を過ぎた値の削除は TimescaleDB が行います。

```bash
sudo -u postgres createuser metis            # METIS を動かす OS の利用者と同じ名前にする
sudo -u postgres createdb -O metis metis
sudo -u postgres psql metis -c 'CREATE EXTENSION timescaledb'
pip install -r requirements.txt
```

同じ計算機の PostgreSQL なら、保存先は `postgresql:///metis` です。パスワードが要る場合は、保存先には書かず `~/.pgpass` に書きます。

### 前の履歴を取り込む

保存先を変えるときに「取り込む履歴」へ前の SQLite ファイルを指定すると、中身を新しい保存先へ写します。監視を続けながら少しずつ進み、途中でノードを止めても続きから再開します。進み具合は `/setup` に出ます。元のファイルは変えません。実験とチャンネルの対応は、新しい保存先にまだ 1 つもないときだけ写します。PostgreSQL から SQLite へは取り込めません。

以前の版が書いた SQLite ファイル（`value_series` と `value_history` の表）を保存先にしたまま版を上げると、同じファイルの中で新しい表へ写します。設定は要りません。前の表はファイルに残ります。

以前の版は数値も変わったときだけ書いていて、いつ読んだかの記録がありません。そのため取り込んだ数値は `sample` ではなく `change` に入り、1 分値はありません。`value_log`、グラフ、チャンネルの呼び名からは、ほかの値と同じように引けます。単位のない数値は、取り込むときに `UNITS` で直します。

以前のビュー `value_log` と `channel_log` の列 `value` は、`number` と `text` に分かれました。

### 実験とチャンネルの対応

管理プラグイン `experiment_map` で、次の２つを別々に登録します。監視履歴を保存するノードに追加してください。

- **実験**：実験 ID と、その期間。登録すると、続いている実験はその開始で終わります。並行する実験があるときは「続いている実験を、この開始で終える」を外します。
- **チャンネル対応**：呼び名が、いつからどの項目を指すか。実験が変わっても、配線が同じなら登録し直す必要はありません。モジュールを替えたときは、同じ呼び名に新しい項目を登録すると、前の対応はその時刻で終わります。`amaneq/channels/35` のような途中までの名前を選ぶと、その下の値をすべて指します。

どちらの期間も、登録したあとに表で変えられます。チャンネル対応の開始は、選んだものをまとめて変えられます。開始を動かすと、その時刻に終わっていた１つ前の期間の終了も合わせて動きます。

```sql
-- 呼び名で値を引く。part はまとまりの中の項目名
SELECT at, part, number, text FROM channel_log WHERE logical_channel = 'beam' ORDER BY at_ms;
-- ある実験の期間だけ
SELECT at, part, number, text FROM experiment_log
WHERE experiment_id = 'E001' AND logical_channel = 'beam' ORDER BY at_ms;
-- その 1 分値
SELECT at, part, mean, low, high FROM experiment_minute_log
WHERE experiment_id = 'E001' AND logical_channel = 'beam' ORDER BY at_ms;
```

実験 ID ごとにチャンネルを登録していた版の対応は、初めて開いたときに２つの表へ分けて引き継ぎます。同じ呼び名が同じ時期に違う項目を指していたときは、`呼び名 (実験 ID)` に分けます。元の表 `channel_assignment` はファイルに残します。

## 操作ログ

各ノードは、自分の HTTP API が受けた操作（`kind: request`）と、自分の担当デバイスのプラグインが行った処理（`kind: action`）を、ノードの SQLite の `operation_log` 表に記録します。`GET /api/operation-log?limit=100&device_id=...&since=...` で新しい順に取得できます。操作者名はトップページの「操作者」欄に入力するとブラウザに保存され、各操作に付きます（API では本文の `operator` または `X-Metis-Operator` ヘッダー）。これは名乗りであって認証ではありません。記録は人が操作したノード（通常はルート）に、プラグインの処理はデバイスを担当するノードに残ります。

## 制限

この実装は動作原理の検証です。設定画面・API に認証はありません。ネットワークに公開する前に認証と TLS が必要です。画面コードの検証、複数 worker 間の状態共有、操作権限も未実装です。ノード ID の重複と循環は検出して接続を拒否しますが、版 1 の子ノードは配下の ID を通知しないため、その配下の重複は検出できません。
