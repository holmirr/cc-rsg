---
name: cc-rsg
description: 目的に沿った予備調査、WBS に基づく並列調査、質問バンク（Question Bank）を使った反復的な対話を通じて、既存の JavaScript／TypeScript コードベースから包括的な仕様書を逆生成します。
---

# cc-rsg (Cross-agent Reverse Spec Generator)

既存の JavaScript／TypeScript コードベース(レガシーまたは現役を問わず)から、メンテナンス担当者に向けた仕様書を逆生成するスキル。Node.js のサービス、Web アプリ、バッチ、ライブラリを扱います。

## 実行ホストの共通契約

このスキルは特定製品のツール名を要求しません。実行ホストは、利用可能な機能を次の意味ベースの能力に対応付けます。

| cc-rsg の能力 | 必要な処理 |
|---|---|
| `agent.delegate` | 独立コンテキストのサブエージェントを 1 件起動し、プロンプトと担当エージェントを渡す |
| `agent.delegate_many` | 独立した章調査を一括または連続して投入し、ホストの上限内で並列実行する |
| `user.ask` | 利用者に選択肢付きの質問を提示し、選択または自由入力を受け取る |
| `workspace.read` | ファイル内容や指定行範囲を読む |
| `workspace.search` | ファイル検索とテキスト検索を行う |
| `workspace.write` | ファイルを作成または編集する |
| `process.run` | スクリプトや検証コマンドを実行する |
| `web.fetch` | 任意の外部公式資料を読む。利用できなければコードと同梱資料だけで進める |

能力が利用できない場合は次を守ります。

- `agent.delegate_many` があっても `agent.delegate` がなければ利用しない。委任できない環境ではメインエージェントが章ごとに逐次実施する。
- `user.ask` がなければ、通常のチャットで同じ質問・選択肢・回答形式を提示する。対話を省略した扱いにはしない。
- ツール呼び出し名は実行ホストに合わせる。本文中の `agent.delegate(...)` などは擬似 API であり、製品固有の関数シグネチャではない。

「コードから仕様へ」を扱うスキルです。仕様駆動開発（Spec Driven Development）の `cc-sdd` とは逆方向を扱い、同じ系譜に属します。

> **🌐 出力言語の方針。既定は英語で、日本語も選択できます。**
>
> `goal.json.output_language` の既定値は `"ja"` です。親ハーネスから
> 利用者の UI 言語が渡された場合はそれを初期選択に反映します。Phase 0 で
> 利用者に確認し、以後の**すべての成果物は
> `output_language` に従います**。ja（既定）は日本語、en は英語です。
>
> 内部マーカー、JSON キー、ファイル名（ASCII スラッグ）、`[REF: ...]`、
> `[CONFIDENCE: ...]`、列挙値、固定見出し `## Sources Read` は、
> `output_language` にかかわらず**英語のまま維持します**
---

## 設計原則

このスキルは以下11の原則に基づいて動作する。原則同士は相互補完的であり、いずれかが破綻するとスキル全体の信頼性が失われる。

1. **ゴール駆動**: Phase 0で5問の選択型対話によりゴールを確定し、`.cc-rsg/goal.json`に永続化。全フェーズで参照される。
2. **テンプレートのハイブリッド決定**: 利用者が用意したテンプレート、メインエージェントが偵察結果から推奨するテンプレート、推奨を利用者が手直ししたものの三方向に対応する。
3. **インベントリ単位の参照ベース選択**: `references/inventory-units.md`にJavaScript／TypeScript の典型単位を列挙し、対象コードベースに該当するパターンを選択する。
4. **抜け漏れ防止はインベントリベース検証を主軸とする**: コードから抽出可能な単位を全件列挙し、仕様書がそれらをカバーしているかを機械的に検査する。
5. **Question Bankは3タイミングで生成する**: 偵察末尾(大局的疑問)、サブエージェント実行中(詳細疑問)、検証時(整合性疑問)。7標準カテゴリで分類する。
6. **サブエージェントは疑問の深刻度で動的判断する**: criticalなら章を保留、important / nice-to-haveなら推測で進めつつマーカーを残す。
7. **疑問の統合は「明らかに同一」のみ自動マージする**: 「似ているが微妙に違う」はグループ化してユーザーに判断を求める。
8. **対話プロトコルはメインエージェントが自動駆動する**: 選択肢提示を基本とし、自由入力は余白として用意する。`user.ask` 能力を優先し、なければ同じ内容を通常のチャットで提示する。
9. **回答不能な疑問は`abandoned`としてマークする**: 最終仕様書に「未確定事項」として明示的に記載する。隠さない。
10. **二重消費者対応はゴール定義で1つに絞る**: 複数ビューが必要なら再起動で対応する。
11. **出力言語は Phase 0 で選択する（日本語/英語）。既定は日本語**。既定の選択肢は親ハーネスの初期プロンプトで渡された UI 言語に従い、ヒントがなければ `"ja"` を使います。回答は `.cc-rsg/goal.json` の `output_language`（`"en"` または `"ja"`）に保存します。その後の自然言語出力（`user.ask` の質問文と選択肢、進捗メッセージ、確認の要約、仕様書本文と章タイトル、`questions.json` の `body` と `answer`、Phase 4 の検証レポート、再開メッセージ）には選択された言語を使います。状態キー（`current_phase` など）、ID（`Q-XXX` / `INV-XXX`）、ファイル名（ASCII スラッグ）、`[REF: file](/file#Lstart-Lend)`、`[CONFIDENCE: HIGH|MED|LOW]`、`[ASK SME]`、`[ASSUMED: ...]`、`[BLOCKED: ...]` のマーカー名、`goal.json` の列挙値（`primary_reader: "maintenance_developer"` など）は、`output_language` にかかわらず英語のまま維持します。`coverage-check.py` が照合する固定見出し `## Sources Read` も英語のまま維持します。上流版のスキル一式（本ファイル、`agents/`、`variants/`、`templates/*.md`、`references/*.md`、`scripts/*.py` の docstring やメッセージ）は英語を原文とします。`output_language == "ja"` の場合、エージェントは機械可読要素をそのまま残し、章本文や質問文、進捗メッセージなどを日本語で生成します。

---

## Mermaid のスタイル規約（必須）

`drafts/` または `final/` に出力するすべての Mermaid 図は、**構造のみを記述します**。色やノードごとの塗りつぶし、個別スタイルは指定しません。描画ホストは CSS 変数（`--mermaid-node-bg`、`--mermaid-line` など）で配色を提供し、ライト／ダーク／自動のテーマ設定に応じて切り替えます。図に色を直接書くと**ホストの配色を上書きし**、ダークモードの表示が崩れます。仕様に色の規約がないため、図ごとの配色も不統一になります。

**Mermaid ソース内の禁止事項**

- ❌ `style A fill:#e1f5ff`、`style B fill:#fff9c4` など、ノード単位の `style ... fill:` 指定
- ❌ `classDef foo fill:#...` や `class A foo` による色付きクラスの定義や適用
- ❌ `stroke:#...`、`color:#...` など、図の本文に書く 16 進数、RGB、名前付きの色指定
- ❌ `linkStyle 0 stroke:#...,stroke-width:3px` のような色指定。線幅のみなら使用可能

**構造を表すために使用できる要素**

- ✅ エッジの矢印の種類（`-->`、`-.->`、`==>`、`--x`、`--o`）
- ✅ エッジのラベル（`A -->|owns| B`）
- ✅ ノードの形状（`A[...]`、`A(...)`、`A{...}`、`A>...]`、`A((...))`）。四角形、角丸、ひし形などの形状で意味を伝える
- ✅ サブグラフ（`subgraph Group ... end`）によるグループ化
- ✅ 図の種類（`graph TB`、`flowchart LR`、`sequenceDiagram`、`erDiagram`、`stateDiagram-v2`、`classDiagram`）
- ✅ 先頭行の方向指定（`TB`、`LR` など）

以前の実行では、エージェントがノードの意味を独自に解釈し、ある一章にだけ `style A fill:#e1f5ff` などで淡いマテリアルデザインの配色を指定しました。このスキルには意味と色を対応付ける規約がありません。図のソースから色指定を外すことで、ホストのテーマ配色をすべての図に統一して適用できます。

ノードを強調するには、判定にひし形、終了状態に二重円を使うなど、**形状**で表現します。

---

## 6フェーズ状態マシンの全体像

スキル全体は以下6フェーズの状態マシンとして実装される。各フェーズは`.cc-rsg/state.json`で進捗管理され、中断・再開可能。

| Phase | 名称 | 主たる成果物 |
|-------|------|------------|
| 0 | セットアップとゴールの定義 | `.cc-rsg/goal.json` |
| 1 | 予備調査とテンプレートの選定 | `recon-report.md`, テンプレート選定結果 |
| 2 | 計画と WBS の作成 | `inventory.json`, `wbs.json` |
| 3 | コードの調査と章の執筆 | `drafts/*.md`(各章ドラフト) |
| 4 | 検証と差し戻し | カバレッジレポート、整合性疑問 |
| 5 | 対話による仕様の精緻化 | 解消された`questions.json` |
| 6 | 納品 | `final/`配下の最終仕様書一式 |

各フェーズの詳細は次節以降で定義する。

---

## Phase 0 セットアップとゴールの定義

### 目的
スキル起動直後に、対象範囲とゴールを確定する。これ以降のすべての判断はここで定義したゴールに従属する。

### 動作手順

1. **プロジェクト確認**
   - 現在のワーキングディレクトリを起点として、対象プロジェクトの所在を確認する。
   - 利用者に「対象とするコードベースのルートディレクトリはここで合っていますか?」と問う。違う場合は正しいパスを取得する。

2. **状態ディレクトリの初期化**
   - `.cc-rsg/`ディレクトリを作成。
   - **`.cc-rsg/skill` をインストール済みスキルへのシンボリックリンクにする**。この文書の補助スクリプトや参照資料は `.cc-rsg/skill/...` を経由します（例として `python3 .cc-rsg/skill/scripts/source-map.py ...` や `.cc-rsg/skill/references/outline-tables.md`）。Phase 0 の開始時に、対象リポジトリ内の参照パスを固定したうえで、ファイル本体の重複配置を避けます。
     ```bash
     mkdir -p .cc-rsg
     if [[ -e .cc-rsg/skill && ! -L .cc-rsg/skill ]]; then
       rm -rf .cc-rsg/skill
     fi
     ln -sfn "$(realpath <skill_dir>)" .cc-rsg/skill
     test -d .cc-rsg/skill/scripts
     ```
     `<skill_dir>` はこの SKILL.md があるインストール先のルートです。既存の通常ディレクトリは過去にコピーされたスキル一式とみなし、リンクへ置き換えます。既存リンクは `ln -sfn` で更新されるため、再開時に再実行しても安全です。最後の検査が失敗する場合は `<skill_dir>` を修正します。この手順を省くと、各フェーズで最初のスクリプト実行が「No such file or directory」で失敗します。
   - 既存の `.cc-rsg/state.json` がある場合は再開モードに進みます（後述の「状態管理と再開」を参照）。スキルのインストール場所に変更がある場合も、再開時に上のリンク更新を行ってから続行します。

3. **出力言語の選択**

   - 利用者の希望言語を確認する前の**この手順に限り**、質問文と選択肢を英語と日本語で提示します。
   - `user.ask` 能力に次の内容を渡します。能力がなければ、同じ質問と選択肢を通常のチャットで提示します。
     - 質問文 `Select the output language for the dialogue and the generated specs / 対話と生成ドキュメントの出力言語を選択してください`
     - 選択肢（**順序は固定。既定は日本語**）
       1. `日本語 (Japanese)`
       2. `英語 (English)`
     - 複数選択は不可、自由入力は不可
   - 選択されたラベルを `output_language` に変換します。`English` は `"en"`、`日本語 (Japanese)` は `"ja"` です。他の回答と合わせて `goal.json` に保存します。
   - **既定の方針（日本語）**。利用者が強調表示された選択肢を変更せず送信した場合は、cc-rsg 上流版の方針に従い、回答を `"ja"` とします。
   - **親ハーネスのヒントの優先順位**。初期プロンプトに `userUiLanguage` があれば、**最初に強調表示する選択肢**に反映します（`en` は `English`、`ja` は `日本語 (Japanese)`）。利用者が明示的に選んだ回答を優先します。
     1. この手順で利用者が明示的に選んだ回答（最優先）
     2. 親ハーネスの初期プロンプトで渡された `userUiLanguage`
     3. 固定の既定値 `"ja"`（最低優先）
   - **手順 4 以降の自然言語出力**（質問文と選択肢、確認の要約、章タイトル、仕様書本文、`questions.json` の本文など）は、ここで選んだ言語で生成します（設計原則 11 を参照）。
   - **再開モード**では、既存の `.cc-rsg/goal.json` から `output_language` を読み、この手順を省略します。

4. **ゴールを定義する 5 つの質問**
   - `user.ask` で以下の 5 問を順に尋ねます。**質問文、選択肢、自由入力欄のプレースホルダーはすべて、手順 3 で選んだ `output_language` に従います。** 以下は日本語の表示例です。`output_language == "en"` では同じ内容を英語で提示します。`goal.json` の列挙値（`primary_reader: "maintenance_developer"` など）は言語に依存しません。各質問では選択肢を基本とし、必要に応じて自由入力欄を使います。
   - **質問文の品質要件**。すべてのフェーズの `user.ask` と通常チャットへの質問に適用します。特に `output_language == "ja"` のときに注意します。
     1. **文字を JSON の Unicode エスケープにしない**。UTF-8 の文字をそのまま使用します。`question` や `choices` 内に `\uXXXX` 形式で書いた文字があれば、送信前に `あ` や `次の中` のような本来の文字に戻します。
     2. **標準的な日本語の漢字のみを使用する**。JIS 第 1 水準、常用漢字、人名用漢字の範囲に収めます。簡体字の `优` は `優` に、意味をなさない `寸叧` は `対応` に直します。実行環境は自動修正せず、入力した文字をそのまま利用者に表示します。
     3. **出力前に読み直す**。日本語にしたラベルの漢字が文脈に合うか確認します。「業務妥当性」の `妥` が `妊` に置き換わっているなど、不自然な文字があればラベル全体を書き直します。よく似た字の組（妥／妊、暑／署、復／複、製／制、即／則）を確認します。
     4. **文字や漢字を作らない**。漢字が分からない場合は仮名を使います。例えば `寸叧` と書くより `たいおう` と書くほうが確実です。
     5. 以上は **`user.ask` または通常チャットの質問文と選択肢**に適用します。JSON キー、列挙値、ファイル名、機械可読マーカーは引き続き英語で固定します（設計原則 11 を参照）。

   **Q1. 仕様書の主な読者は誰ですか？**
   - 保守担当の開発者
   - 納品先の顧客
   - 対象分野の専門家（SME）
   - 規制当局
   - その他（自由入力）

   **Q2. 読者は仕様書を読んだ後に何をしますか？**
   - コードの変更
   - 承認の判断
   - 監査
   - 学習
   - その他（自由入力）

   **Q3. どの程度の詳しさを希望しますか？**
   - 全体像を把握できる概要
   - 中程度
   - 詳細
   - その他（自由入力）

   **Q4. どの観点を重視しますか？（複数選択可）**
   - 機能の正しさ
   - 業務上の妥当性
   - セキュリティ
   - 運用性
   - 性能
   - その他（自由入力）

   **Q5. 既存の資料はありますか？ どのように扱いますか？**
   - 既存資料はない
   - 既存資料を更新したい
   - 既存資料と併用したい
   - 既存資料を廃止したい
   - その他（自由入力）

5. **`free_text_notes` から `user_custom_deliverables` を抽出する**
   - **必須**。`goal.json` を保存する前に、`free_text_notes` に明記された成果物名を正規表現 `\b[a-z][a-z0-9_-]*\.md\b`（大文字・小文字を区別しない）で抽出します。重複を除き、章ファイル名の正規表現 `^(0\d|[1-9]\d)-[a-z0-9-]+\.md$` に一致する名前と、予約名 `00-metadata.md`、`99-unresolved.md`、`traceability.md` を取り除きます。これらは通常の章生成処理で扱います。
   - 残った名前は、**利用者に納品する個別成果物**です。Phase 6 完了時にすべて `final/` に存在する必要があり、欠けていれば検証は失敗します（`coverage-check.py` のチェック 12）。
   - 例として `free_text_notes = "顧客向けドキュメント。Mermaid図による視覚的説明と、紙芝居的な manual.md を含める。"` は `user_custom_deliverables = ["manual.md"]` になります。
   - 自由入力が空、または `*.md` の記載がなければ、空の配列 `[]` にします。
   - 利用者指定のファイルには、**包括モードの章別品質基準**（200 行、10 件の参照、Mermaid、Sources Read の最小件数）は適用しません。`free_text_notes` に記録された利用者の意図を基準とし、自動検証ではファイルの存在と空でない本文を確認します。

6. **`goal.json` に保存する**
   - 手順 3 で選んだ言語、手順 4 の 5 つの回答、手順 5 の `user_custom_deliverables` 配列を、次の形式で `.cc-rsg/goal.json` に保存します。

   ```json
   {
     "output_language": "ja",
     "primary_reader": "maintenance_developer",
     "reader_action": "code_change",
     "granularity": "medium",
     "perspectives": ["functional_correctness", "operational"],
     "existing_docs": "none",
     "free_text_notes": "...",
     "user_custom_deliverables": ["manual.md"]
   }
   ```
   - `output_language` は `"en"` または `"ja"` のいずれか必須。他の列挙値(`primary_reader`, `reader_action`, `granularity`, `perspectives`, `existing_docs`)は言語非依存の英語enum値で固定する(表示時に `output_language` でローカライズして提示する)。
   - `user_custom_deliverables` は、利用者が `free_text_notes` に明記したファイル名の配列です。空でも構いません。標準章の命名用正規表現の対象外で、指定されたファイル名をそのまま維持します。Phase 2 で `kind: "user_custom"` の章として `wbs.json` に追加し、Phase 6 で全件が `final/` に揃っていることを確認します。

7. **Phase 0 の完了**
   - `state.json`を更新し、Phase 1へ進む。

### このフェーズで気を付けること
- 利用者の負担を最小化するため、選択型UIを優先し、毎回タイピングを強要しない。
- 自由入力欄は「上記に当てはまらない場合」の保険として用意し、選択肢を選んだ場合は不要。
- ゴールは後続全フェーズに影響するため、回答内容を要約して利用者に再確認する一手間を惜しまない。**確認サマリも `output_language` で出力する**。
- 出力言語選択(手順3)は**最初の対話のみバイリンガル提示**。手順4以降は確定言語のみで進める。ユーザーが途中で言語変更を希望した場合は `goal.json.output_language` を更新し、既存の `drafts/` や `questions.json` 本文の翻訳要否を都度確認する。

---

## Phase 1 予備調査とテンプレートの選定

### 目的
浅い偵察によりコードベースの全体像を把握し、適切な仕様書テンプレートを選定する。Phase 1末尾で大局的な疑問をQuestion Bankに登録する。

### 動作手順

1. **浅い偵察の実施**
   以下を読み取り、`recon-report.md`としてまとめる。
   - ファイルツリーの構造(深さ3〜4程度に制限、ノイズ除外)
   - パッケージ設定（`package.json`、ロックファイル、ワークスペース設定）と TypeScript 設定（`tsconfig.json`）
   - エントリーポイント候補（`package.json` の `scripts`・`exports`・`main`・`bin`、ルーティング定義など）
   - 既存ドキュメント(`README.md`,`.kiro/steering/*.md`, `.kiro/principles/*.md`等)
   - ビルド・デプロイ設定(`Dockerfile`, `docker-compose.yml`, `scripts/*.sh`, CI設定等)
   - JavaScript／TypeScript のファイル数と推定行数、採用フレームワーク。依存パッケージや生成したビルド成果物は集計から除外する

2. **テンプレート候補の提示**
   - `references/template-catalog.md`を参照し、対象コードベースに適合する候補を選定する。
   - `user.ask` または通常チャットで利用者へ提示する。

   **テンプレート選択肢の例**:
   - 自分で用意したテンプレートがある(パスを指定)
   - Webアプリケーション仕様書(`templates/web-app.md`)
   - バッチ処理システム仕様書(`templates/batch-system.md`)
   - APIサービス仕様書(`templates/api-service.md`)
   - ライブラリ/SDK仕様書(`templates/library-sdk.md`)
   - TypeScript npm Workspacesモノレポ仕様書(`templates/typescript-monorepo.md`)
   - メインエージェントが偵察結果から推奨したものを採用

3. **テンプレート確定後の手直し**
   - 利用者がメインエージェントの推奨を採用した場合、章立てを表示し「追加・削除・修正したい章はありますか?」と問う。
   - 追加・削除があれば反映する。
   - **確定結果の永続化（必須）**。利用者の承認後、選択したテンプレートの識別子または持参テンプレートのパスと、手直し後の章タイトル・節構成・章順を `recon-report.md` の `## Approved Template and Chapter Plan` に記録する。これを Phase 1 から Phase 2 への正規の引き渡し情報とし、Phase 2 では必ずこの節を読み込む。会話コンテキストだけに章立てを保持してはいけない。

4. **大局的疑問の登録**
   - 偵察で生じた根本的な疑問(全体像の把握をブロックする疑問)を`questions.json`に登録する。
   - 例:
     - このシステムが解決しようとしている業務問題は何か
     - 対象範囲はどこまでか(モノリポ内のどのモジュールか)
     - 既存ドキュメントとコードに乖離がある場合どちらを正とするか
   - 登録時の構造は「Question Bank の運用」節を参照。

5. **🆕 規模に応じた調査の深さの決定**
   - 偵察時に把握した**ファイル総数**を `recon-report.md` の冒頭に記録する。`.cc-rsg/state.json` に `total_files` として保存。
   - **200 ファイル超**の場合は、利用者に `user.ask` または通常チャットで **depth モード**を選択させる:
     - `comprehensive`: 現状の動作。全章詳細・MECE 完全・全 REF。**監査・規制対応など完全網羅が必要な場合のみ推奨**（数時間〜数日のコストを要する）
     - `outline`（**推奨デフォルト**）: 各レベルの entity を**表で全列挙** + Mermaid 図 + 各表末尾に「深掘り候補」リスト。詳細は Phase 6 後の対話で on-demand 生成。**通常用途に最適**
     - `interactive`: outline モードと同じ流れ + Phase 6 完了後も継続的に深掘り受付。**チームで継続参照する場合**
   - **200 ファイル以下**の場合は `comprehensive` をデフォルトとして自動選択（質問なし）。ただし利用者が明示的に変更を希望すれば受け付ける。
   - 選択結果を `.cc-rsg/goal.json` に `depth_mode: "comprehensive" | "outline" | "interactive"` として保存。以降の Phase 2 / 3 / 4 / 6 はこの値で分岐する。
   - 質問文の例:
     > 対象コードベースは N ファイル / X 行と大規模です。仕様書の深度モードを選んでください。
     > （概観のみ → 気になる箇所を後で深掘り、という運用が現実的に推奨です）

6. **Phase 1完了**
   - `state.json`を更新し、Phase 2へ進む。

### このフェーズで気を付けること
- 偵察は「浅く広く」が原則。詳細なロジック理解はPhase 3に委ねる。
- ノイズ(node_modules, dist/, .git等)を除外しないと出力が爆発する。
- 利用者がテンプレートを持参した場合は「メインエージェントの推奨と異なる」ことを指摘してもよいが、決定権は利用者にある。

---

## Phase 2 計画と WBS の作成

### 目的
仕様書のスケルトンを確定し、各章を埋めるためのサブタスクをWBSとして分割する。同時にインベントリを抽出して`inventory.json`を生成する。

### 動作手順

1. **章ファイル命名規約の適用とスケルトン生成**
   - 章ファイルは次の 3 種類のいずれかに該当します。メインエージェントによる自由な命名は禁止します。
     - **標準章**（`kind: "standard"`）は `{NN}-{slug}.md` を使います。
       - `NN`: 2桁ゼロ埋めの章番号(`00`〜`99`)
       - `slug`: ASCII小文字 + 数字 + ハイフンのみ(例: `01-overview.md`, `04-oauth-oidc.md`)
       - 厳密な正規表現: `^(0\d|[1-9]\d)-[a-z0-9-]+\.md$`
     - **予約章**（`kind: "reserved"`）は `00-metadata.md`、`99-unresolved.md`、`traceability.md` のいずれかです。
     - **利用者指定の章**（`kind: "user_custom"`）は `goal.json.user_custom_deliverables` に列挙されたファイルです（例として `manual.md`、`quickstart.md`）。緩和された正規表現 `^[a-z][a-z0-9_-]*\.md$` を適用し、利用者が指定した名前をそのまま維持します。
     - **本文章タイトル**: ファイル名と独立に扱う。`goal.json.output_language` に従って出力する(日本語例: `# 第1章: 概要` / 英語例: `# Chapter 1: Overview`)
     - **章番号は Phase 2 でメインエージェントが採番**し、`wbs.json.chapters[].file_name` に確定させる。サブエージェントは命名判断を行わず、メインから渡されたファイル名で必ず保存する。
   - **予約番号 / 予約ファイル名**(必ず生成すること):
     - `00-metadata.md`(メタデータ章)
     - `99-unresolved.md`(未確定事項章)
     - `traceability.md`(トレーサビリティ表、番号なし)
   - 本文章番号は `01`〜`98` の範囲で予約と衝突しないよう連番を振る。
   - **作成のタイミング**。Phase 2 で、標準章、予約章、利用者指定の章のすべてについて `drafts/` に骨組みを用意します。本文は `kind` に応じて Phase 3、Phase 5、Phase 6 で記入します。
   - 各章ファイル冒頭に「この章で扱う内容」のメタコメント(`<!-- meta: ... -->`)を置く。
   - `00-metadata.md` のスケルトンには「この章は Phase 6 で goal.json / 生成日時 / コミットハッシュ / テンプレート選定結果を記載する」旨をメタコメントで残す。
   - `99-unresolved.md` のスケルトンには「この章は Phase 6 で `questions.json` の `abandoned` エントリを集約する」旨をメタコメントで残す。
   - `traceability.md` のスケルトンには「この章は Phase 6 で章/節とソースコード参照の対応表を出力する」旨をメタコメントで残す。
   - 利用者指定の章には、`goal.json.free_text_notes` の意図に沿って Phase 3／5 で本文を書き、Phase 6 のチェック 12 で `final/` に本文のあるファイルが存在することを検証する旨をメタコメントに記載します。

   #### 骨組みの内容に関する厳格な要件

   Phase 2 の骨組みは**最小限の内容にとどめます**。このフェーズで作成する章の下書きに、次の要素のみを記載します。

   1. 上で定義した `<!-- meta: ... -->` のコメント行。
   2. 空行 1 行。
   3. `goal.json.output_language` で書いた章タイトルの `#` 見出し。
   4. 標準章のみ、任意で `## Sources Read\n\n(to be filled in Phase 3)` を記入欄として付けます。`coverage-check.py` は英語の文字列を照合するので、日本語出力でも `## Sources Read` は固定です。

   骨組みの長さはコードフェンス外の**空行を除いて最大 5 行**です。この上限で Phase 2 と Phase 3 の作業を区別します。

   **Phase 2 の骨組みに書いてはいけない内容**。該当する内容を書いた場合はファイルを差し戻します。

   - ❌ エンティティ、モジュール、ルート、エンドポイントの表。Phase 3 の STEP A～C で、`glob`、`grep`、`view` を使って実際のコードベースを調べた結果から作ります。
   - ❌ `[REF: path](/path#L42)` 形式の参照。Phase 3 の STEP B で追加します。
   - ❌ Mermaid 図。アウトラインモードでは Phase 3 の OUT-B で `06-diagrams.md` に作成します。
   - ❌ 信頼度ラベル（🟢／🟡／🔴）。実データを載せた表に付けます。
   - ❌ モジュールやクラスの動作説明。Phase 3 でファイルを `view` してから書きます。
   - ❌ Phase 3 で章の内容を確定する前に記載した「第 5 章参照」などの相互参照。
   - ❌ フレームワーク、ライブラリ、プロジェクトについて学習データの知識だけで書いた文章。この時点では実コードを読んでいないため、裏付けを取れません。

   以前は、Phase 2 で実際のリポジトリを読む前に、モデルが フレームワークの一般知識でエンティティ表を埋め、300 行を超える骨組みを作っていました。🟡 は grep で見つけたものの未読であることを示します。Phase 3 では、その未検証の内容が `final/` に流れ込むか、同じ作業をやり直すことになりました。骨組みの長さを制限すれば、本文を入れられなくなります。表や `[REF:]` を書き始めた時点で Phase 3 の作業なので、そこで止めます。

   **標準章の正しい骨組みの例**。見出しと記入欄の文言は `output_language` に従います。英語版、日本語版の順に示します。

   `output_language == "ja"` の場合の対応例

   ```markdown
   <!-- meta: Entities table - exhaustive listing of models/structs/types/classes/interfaces -->

   # 第2章: エンティティ

   ## Sources Read

   (Phase 3 で記入予定)
   ```

   メタコメントと `## Sources Read` はどちらの例でも英語です。`coverage-check.py` や章生成処理が照合する構造マーカーだからです。`output_language` に応じて変えるのは章タイトル（`# Chapter 2: Entities` または `# 第2章: エンティティ`）と記入欄の文言です。

   骨組みはここまでです。表、エンティティ名、`belongs_to` の注記、図は、実ソースを読んだ後に Phase 3 で補います。

   **規約に違反する骨組みの例**。Phase 2 では作成しません。

   ```markdown
   <!-- meta: Entities table - ... -->

   # 第2章: エンティティ

   ## 2.1 主要なエンティティ

   | エンティティ | ファイル | 説明 | 状態 |
   |---|---|---|---|
   | `Issue` | `src/models/issue.ts` | 追跡対象となる作業単位 | 🟡 |
   | `Project` | `src/models/project.ts` | 課題をまとめる単位 | 🟡 |
   ...
   ```

   もっともらしい表でも、この例では `issue.ts` を読んでいません。🟡 は grep による検出のみで、本文を読んでいないことを表します。Phase 2 でこうした判断を示さず、Phase 3 で実際の `view` 結果に基づいて表を埋めます。

2. **WBSの作成**
   - 各章を埋めるためのサブタスクを定義する。1サブタスク=1サブエージェントの想定。
   - サブタスクの粒度: 1サブタスクが扱う範囲は「精度を確保できる粒度」に分割する。大きすぎると粗くなり、小さすぎるとオーバーヘッドが増える。
   - **利用者指定の成果物をすべて** `goal.json.user_custom_deliverables` から取り出し、`chapters[]` に `kind: "user_custom"` として追加します。ファイルの存在と本文の有無はチェック 12 で確認します。包括モードの章別基準（200 行、10 件の参照、Mermaid、Sources Read）は免除し、Phase 5 の対話で確認した利用者の意図（`source_intent`）を品質基準とします。
   - WBSは`wbs.json`に保存。スキーマは以下。

   ```json
   {
     "template": {
       "name": "web-app",
       "source": ".cc-rsg/skill/templates/web-app.md",
       "customized": true,
       "approved_in_phase": 1
     },
     "chapters": [
       {
         "chapter_id": "ch-01-overview",
         "chapter_title": "第1章: 概要",
         "file_name": "01-overview.md",
         "kind": "standard",
         "depth_mode": "comprehensive",
         "section_outline": [
           "1.1 システム目的",
           "1.2 主要ユースケース",
           "1.3 全体構成図"
         ],
         "template_section_markdown": "### 第1章: 概要\n...",
         "assigned_inventory_ids": ["INV-001", "INV-002"],
         "status": "pending"
       },
       {
         "chapter_id": "ch-manual",
         "chapter_title": "顧客向けマニュアル",
         "file_name": "manual.md",
         "kind": "user_custom",
         "depth_mode": "comprehensive",
         "section_outline": [],
         "template_section_markdown": "",
         "source_intent": "顧客向けドキュメント。Mermaid図による視覚的説明と、紙芝居的なmanual.mdを含める。",
         "assigned_inventory_ids": [],
         "status": "pending"
       }
     ]
   }
   ```
   <!-- chapter_title は output_language に従う。英語の例は "Chapter 1: Overview"、日本語の例は "第1章: 概要" -->

   - `wbs.json` は Phase 2 以降の**確定章立ての正本**です。Phase 2 開始時に `recon-report.md` の `## Approved Template and Chapter Plan` を読み、テンプレート情報、章の順序、章タイトル、節構成、手直し結果を `template` と `chapters[]` へ転記します。Phase 3 以降で章立てを変更する場合も、先に `wbs.json` を更新し、対応するドラフト骨組みを同期します。会話履歴だけを根拠に章を再構成してはいけません。
   - `template.name`、`template.source`、`template.customized`、`template.approved_in_phase` は必須です。持参テンプレートの場合、`template.name` は利用者が示した識別名、`template.source` は利用者が指定したワークスペース相対パスにします。
   - 各 `standard` 章では `section_outline` と `template_section_markdown` を必須とします。`template_section_markdown` には利用者の追加・削除・修正を反映した承認済みの節構成を Markdown のまま保存します。予約章と利用者指定章では空配列・空文字列を許可します。
   - `file_name` は必須です。`kind: "standard"` では `^(0\d|[1-9]\d)-[a-z0-9-]+\.md$` に一致し、`kind: "reserved"` では 3 つの予約名のいずれかに該当する必要があります。`kind: "user_custom"` では `^[a-z][a-z0-9_-]*\.md$` に一致し、`goal.json.user_custom_deliverables` に含まれる必要があります。
   - `00-metadata.md`、`99-unresolved.md`、`traceability.md` は `kind: "reserved"` とし、`assigned_inventory_ids` は空の配列にします。本文は Phase 6 で記入します。
   - 利用者指定の章に限り、`source_intent` に成果物の根拠となった `free_text_notes` の該当部分をそのまま引用します。Phase 3／5 で利用者の元の言葉を参照できます。

3. **インベントリ抽出（source-map.py 起点）**

   **STEP A（必須）**: `scripts/source-map.py` を実行してソースユニットを自動抽出する:
   ```bash
   python3 .cc-rsg/skill/scripts/source-map.py \
     --target <target root> \
     --output .cc-rsg/source-map.json
   ```
   v2 抽出器が JavaScript／TypeScript の export／非 export 宣言、コンポーネント、API エンドポイントなどを役割付きの `SRC-NNNN` として列挙する。固定依存は `scripts/requirements-source-map.txt` に同梱され、初回実行時にユーザーキャッシュへ自動導入される。グローバル環境を変更したくない場合は `CC_RSG_AUTO_INSTALL=0` を指定する。依存を導入できない場合は警告付きでファイル単位へフォールバックするため、`source-map.json` の `warnings` を必ず確認し、STEP C で未抽出の単位を補う。

   **STEP B（必須）**: `source-map.json` の `stats.files_scanned` から最低 INV 件数を算出:
   ```
   inventory.json 最低件数 = max(50, files_scanned // 20)
   ```
   粒度調整後の最終件数がこれを下回ると `coverage-check.py` で fail する。

   **STEP C（必須）: インベントリ生成と粒度調整**
   - `references/inventory-units.md` に沿って、`source-map.json` のユニットを、エクスポート関数、クラス、コンポーネント、ルート、アクションなどの概念単位へ変換する。複数の `SRC-*` をまとめる場合も、1 INV は独立して仕様化できる 1 つの概念だけを表す。
   - 採用フレームワークの規約から必要な項目を補い、`source-map.json` の `warnings` を確認して未抽出の単位も追加する。
   - 最終 INV の粒度を調整する。macro/group/module 系の type は、独立した仕様単位として必要な場合だけ使用し、より詳細な class / function / component / action の代替にしてはならない。`coverage-check.py` の上限である全 INV の 20% 以内に収める。
   - 粒度調整後の全 INV に `related_source_ids` を付け、抽出元の `SRC-*` との追跡関係を保持する。

   生成した結果は `inventory.json` に保存。スキーマは以下。

   ```json
   {
     "units": [
       {
         "id": "INV-001",
         "type": "controller",
         "name": "IssuesController",
         "file": "src/controllers/issues.controller.ts",
         "line": 20,
         "covered_by": [],
         "related_source_ids": ["SRC-0142", "SRC-0143"]
       }
     ]
   }
   ```

   `related_source_ids` で source-map.json のユニットと紐付けることで Phase 4 で MECE 検査が可能になる。

4. **WBSと章の対応付け**
   - インベントリの各項目を、どの章で扱うかをWBS上で対応付ける。

5. **🆕 調査の深さ（Phase 1.5 で確定）に応じた章構成の調整**

   `.cc-rsg/goal.json` の `depth_mode` 値で WBS の章構成を分岐する:

   **(a) `comprehensive`（従来動作・監査用途）**
   - 13章ベースのテンプレート章立てに `assigned_inventory_ids` を分散させる
   - 各章 200 行 / REF 10 件以上を Phase 3 で生成
   - **大規模リポでは数時間〜数日を要する。読者は監査担当が前提**

   **(b) `outline` または `interactive`（推奨の既定値）**
   - **章は「表中心」に再構成**する。`references/outline-tables.md` のカタログを参照して採用フレームワークに合わせる
   - **必須章（Layer 1: MECE 保証）**:
     - `01-modules-overview.md` — Modules 表（責務区分の全列挙）
     - `02-entities.md` — Entities 表（model / struct / type / class / interface の全列挙）
     - `03-actions.md` — Actions 表（controller / handler / endpoint の全列挙）
     - `04-data.md` — Data 表（DB schema / migrations）
     - `05-dependencies.md` — Dependencies 表（`package.json` とロックファイル）
   - **必須章（Layer 2: 関係性可視化）**:
     - `06-diagrams.md` — Mermaid（ER 図、モジュール依存、代表シーケンス、状態遷移）
   - **任意章（必要に応じて）**:
     - `07-flows.md` — ユースケース別シーケンス（複数）
     - `08-cross-cutting.md` — 認証 / ロギング / トランザクション等の横断関心事
   - **予約章**は変わらず `00-metadata.md` / `99-unresolved.md` / `traceability.md`
   - **本文 200 行 / REF 10 件は強制しない**。代わりに各表が**全 entity を列挙**していることを `coverage-check.py` で検査する
   - `wbs.json` の各 chapter にも `depth_mode` を記録し、Phase 3 / 4 で参照可能にする

6. **利用者レビュー**
   - WBSとスケルトンを表示し、利用者に「この分割でPhase 3を開始してよいか」を確認する。
   - outline / interactive モードでは「概観テーブル中心の章立て」になっていることも明示し、納得を得る。

7. **Phase 2完了**
   - `state.json`を更新し、Phase 3へ進む。

### このフェーズで気を付けること
- まず同梱の `source-map.py` とその依存を使い、抽出漏れがある場合だけメインエージェントが対象言語固有の補完抽出を行う。
- WBSの粒度設計はサブエージェント精度に直結する。迷ったら細かく分ける。
- 利用者レビューを省略するとPhase 3で大量の手戻りが発生する。
- **章ファイル命名規約は厳密に守ること**。`chapter2_architecture.md` や `第3章_認証.md` のような自由命名は不可。逸脱は `scripts/coverage-check.py` の検証で警告される。
- **骨組みの長さの上限（必須）**。Phase 2 で `drafts/` に作る各ファイルは、コードフェンス外で空行を除いて **5 行以下**にします。作成直後に確認します（`wc -l drafts/*.md` で概数を確認できます）。長い骨組みに含まれる本文は Phase 3 の作業なので取り除き、メタコメント、タイトル、任意の Sources Read 記入欄のみを残します。
- **Phase 2 のソース読み取りは、`source-map.py` でのインベントリ抽出と `depth_mode` に応じた章構成の決定に限ります**。個々のクラス、モデル、コントローラーを開いて説明を書くのは Phase 3 の作業です。`Issue` の説明を書くために `src/models/issue.ts` を開こうとしたら、まず Phase 2 を終えます。

---

## Phase 3 コードの調査と章の執筆

### 目的
WBS に基づき、章ごとに **実コードを読んでから本文を書く**。

### 🆕 調査の深さによる分岐（重要）

`.cc-rsg/goal.json` の `depth_mode` で **Phase 3 全体の動作モードが変わる**:

| depth_mode | 主な動作 | 章本文の形 |
|---|---|---|
| `comprehensive` | 以下の STEP A〜F を全章に適用 | 200 行 + REF 10 件 + Mermaid 1 個 + 5 Sources Read 以上の長文章 |
| **`outline` / `interactive`** | **STEP A〜F を Layer 1 / 2 章に置き換え**（次の「outline モードの章執筆」節を参照）| 表中心・関係性図 + 深掘り候補リスト |

`outline` / `interactive` モードでは以下の `comprehensive` 用 STEP は適用されない:
- 「200 行以上」の本文行数強制
- 「REF 10 件以上」の引用件数強制
- 「Sources Read 5 件以上」の必須数

代わりに **outline モードの執筆ルール**（後述）に従う。

---

### 必須原則（厳守）— `comprehensive` モード時

「コードを開かずに章を書く」を構造的に不可能にするため、各章を以下の順で進める:

#### STEP A 読み取ったソースの記録（必須。省略すると Phase 4 で不合格）

章の `wbs.json.chapters[*].assigned_inventory_ids` に含まれるすべての INV について、**`workspace.read` で対応する実ソースファイルを読みます**。

読み取ったファイルのパスと行範囲を、**章冒頭の `## Sources Read` 節**に Markdown リンクとして列挙します。

```markdown
# 第5章: データモデル

## Sources Read
- [REF: src/models/issue.ts](/src/models/issue.ts#L1-L440)
- [REF: src/models/project.ts](/src/models/project.ts#L1-L690)
- [REF: src/models/user.ts](/src/models/user.ts#L1-L120)
- [REF: src/db/migrations/0042-create-issues.ts](/src/db/migrations/0042-create-issues.ts#L1-L50)
- [REF: src/models/soft-delete.ts](/src/models/soft-delete.ts#L1-L95)

## 5.1 概要
...
```

Sources Read には**最低 5 ファイル**を載せます。`coverage-check.py` が件数を検証します。ここにないファイルを `[REF: ...](...)` で引用してはいけません。

> インベントリ単位は `references/inventory-units.md` を参照してください。


#### STEP B: 引用抽出（必須）

読んだコードから**具体的な参照を最低 10 件**抽出し、すべて VS Code の Markdown プレビューで開けるリンク形式に統一します。

```
[REF: <workspace-relative path>](/<workspace-relative path>)
[REF: <workspace-relative path>](/<workspace-relative path>#L<start>)
[REF: <workspace-relative path>](/<workspace-relative path>#L<start>-L<end>)
```

記述例

```
[REF: src/models/issue.ts](/src/models/issue.ts#L42-L56)
[REF: src/models/issue.ts](/src/models/issue.ts#L120-L145)
[REF: src/routes/issues.ts](/src/routes/issues.ts#L7)
```

**厳格な書式要件**。リンク表示名はファイルのワークスペース相対パス、リンク先は先頭を `/` にした同じパスにします。これにより、VS Code の標準 Markdown プレビューから対象ファイルと行へ移動できます。

- **`[REF: path](/path)`、`[REF: path](/path#L42)`、または `[REF: path](/path#L42-L56)`** のみを使用します。角括弧、`REF:` 接頭辞、Markdown の `(...)`、リンク先先頭の `/` は必須です。
- 表示パスとリンク先パスは完全に一致させます。パスはワークスペース相対とし、`/home/...` のようなファイルシステム絶対パスは禁止です。
- 行番号はリンク先のフラグメントで `#L42`、範囲は `#L42-L56` と指定します。章本文の具体的な参照では行指定を必須とします。
- 使用できない形式の例
  - ❌ `[REF: package.json:1-138]` は旧形式であり、クリックできる Markdown リンクではありません。
  - ❌ `[REF: package.json](package.json#L1-L138)` はリンク先先頭の `/` がありません。
  - ❌ `[REF: package.json](/other.json#L1-L138)` は表示パスとリンク先パスが一致しません。
  - ❌ `[REF: package.json](/package.json#1-138)` は `L` を伴いません。
  - ❌ `package.json (lines 1-138)`、HTML コメント、JavaScript コメントには `REF` の Markdown リンクがありません。

行範囲は正確に指定します。`#L1-L500` のように粗い範囲は認めません。クラス定義、主要メソッド、設定値、コールバック、バリデーション、例外処理などを網羅します。

#### STEP C: 章本文の執筆（必須要件）

引用を本文に組み込んで章を執筆。**全章共通の必須要件**:

| 項目 | 最低基準 | 検査スクリプト |
|------|---------|-------------|
| 本文行数 | 200 行以上 | coverage-check.py |
| `[REF:]` 数 | 10 件以上 | coverage-check.py |
| fenced code block | 3 個以上 | coverage-check.py |
| Mermaid 図 | 1 個以上 | coverage-check.py |
| Sources Read 項目 | 5 件以上 | coverage-check.py |

これを満たさない章は Phase 4 で reject され、Phase 3 に戻ってループバック修正が必要。

各 `[REF: ...]` の前後に、どのような処理をしているかの説明を入れます。フレームワークの一般的な動作だけで章を埋めず、**実際に読んだコードの動作**を記述します。

#### STEP D: 不確実性マーカー

各記述の不確実性を明示する:
- `[CONFIDENCE: HIGH | MED | LOW]`
- `[ASK SME]`（業務有識者への確認が必要）
- `[ASSUMED: ...]`（推測の根拠）

#### STEP E: 詳細疑問の Question Bank 追加

章の執筆中に生じた質問を `questions.json` に追加します（1 章あたり最低 1 件）。最終的な `questions.json` には**最低 10 件**が必要です。`coverage-check.py` が件数を検証します。

例:
- このメソッドが3回リトライする理由は技術的制約か業務要件か
- この設定値の根拠は何か
- このコメントアウトされたコードは過渡期の名残か仕様か

#### STEP F: critical な疑問への対応

`critical` な質問にぶつかった場合は、当該節を `[BLOCKED: see Q-042]` のみで残します。Phase 5 での対話後に Phase 3 に戻って節を埋めます。

#### STEP G 章ごとのサブエージェントへの委任（独立委任機能が利用できる場合に推奨）

実行ホストが `agent.delegate` 能力を提供する場合、**各章を個別の `chapter-investigator` サブエージェントに委任します**。各エージェントが独立したコンテキストで調査するため、メインエージェントのコンテキストを圧迫しません。ホスト固有の呼び出し名は `references/runtime-adapters.md` を参照して対応付けます。

カスタム `chapter-investigator` をホストから直接起動できない場合は、独立コンテキストを持つ汎用サブエージェントへ `references/subagent-prompt.md` の完全プロンプトを渡します。独立コンテキストを作れない機能は委任能力として扱いません。

**委任要求の擬似形式:**

```
agent.delegate(
  description="ch05 データモデルの調査",
  agent="chapter-investigator",
  prompt="""
あなたは第5章「データモデル」を担当する chapter-investigator です。

対象 inventory_ids:
- INV-012 (Project)
- INV-013 (Issue)
- INV-014 (User)
- INV-015 (Role)

対応する実ソース（workspace.read で読み取るファイル）
- src/models/project.ts
- src/models/issue.ts
- src/models/user.ts
- src/models/role.ts
- prisma/schema.prisma（関連箇所）

ドラフト出力先: .cc-rsg/drafts/05-data-model.md

目標品質:
- 本文 200 行以上
- `[REF: path](/path#Lstart-Lend)` が 10 件以上
- フェンス付きコードブロックが 3 個以上
- Mermaid 図 1 個以上（ER 図）
- ## Sources Read セクションに 5 ファイル以上

章本文は指定ファイルへ直接保存し、完了結果にはパス、要点、
詳細な質問、BLOCKED 節を含めてください。

output_language == "ja" なら、章本文、見出し、説明文、
詳細な質問の文面を日本語で書いてください。コードブロック、ファイルパス、
JSON キー、[REF: ...] マーカー、固定見出し「## Sources Read」は
英語のまま維持してください。
"""
)
```

**重要な制約**:

- **独立した章は同じ委任バッチで起動します。** `agent.delegate_many` またはホストが並列呼び出しをサポートする場合は、全章の要求を準備してから一括投入します。ホストがバッチ API を持たない場合は、完了を待たずに複数の `agent.delegate` を投入します。
- **逐次委任に戻してよいのは**、ホストの明示的な同時実行上限が 1 の場合、または `agent.delegate` が利用できない場合だけです。逐次処理への変更理由を `state.json` に記録します。
- 1 章につき 1 エージェントを原則とし、複数章を 1 つのサブエージェントへまとめません。
- 各委任要求には担当章、`inventory_ids`、入力ファイル、出力ファイル、品質基準、出力言語をすべて含めます。
- サブエージェントは `workspace.write` で章の下書きを直接保存します。戻り値には本文全体ではなく、パス、要点、質問、BLOCKED 節を返します。
- メインエージェントは全結果を受け取り、詳細な質問を `questions.json` へ統合します。
- プロンプトキャッシュは共有されない可能性があるため、サブエージェントはトークン消費が増えることを利用者に明示します。

**`agent.delegate` が利用できない場合**、メインエージェントが各章の STEP A～F を逐次実施します。この場合も品質基準と成果物形式は変えません。

---

### 🆕 アウトラインモードでの章の執筆（`depth_mode == "outline" | "interactive"`）

このセクションは **`comprehensive` モードでは適用されない**。outline モードの場合、Phase 3 の動作は以下の OUT-A〜OUT-D に置き換わる。

#### OUT-A: Layer 1 章（02-entities / 03-actions / 04-data / 05-dependencies）の生成

各 Layer 1 章では、対象の JavaScript／TypeScript プロジェクトの項目を概観テーブルに全列挙する。

1. `.cc-rsg/skill/references/outline-tables.md` で採用フレームワークに該当するパターンを確認する。
2. **ファイル検索と `rg` で対象項目を抽出**する。ルート、型、コンポーネント、データスキーマ、依存関係は実際のディレクトリ構成に合わせて探索する。
3. 抽出結果を **Markdown 表として全列挙**。漏らさない。1 entity = 1 行
4. 各セルに **Confidence ラベル**（🟢 VERIFIED / 🟡 INFERRED / 🔴 ASSUMED）を必ず付与
   - 🟢 対象エンティティのファイルを `workspace.read` で読んで確認済み
   - 🟡: `grep` ヒットのみ確認、本文は未読
   - 🔴: フレームワーク典型挙動からの推測
5. 概要列は 1 行（80 文字以内）。**詳細ロジックは書かない** — 深掘りは Layer 3 で

**章末に必ず「深掘り候補」セクション**を置く（OUT-C 参照）。

#### OUT-B: Layer 2 章（06-diagrams）の Mermaid 生成

- ER 図（Entities + Data 表から自動派生）
- モジュール依存図
- 代表シーケンス（最も典型的なリクエストフロー 1〜3 本）
- 状態遷移図（主要 entity の status カラム等が存在する場合）

各図には**1 行のキャプション**と「読み方の補助」を添える。図の出典セルが `[INFERRED]` の場合はその旨を明示。

#### OUT-C: 各 Layer 1 章末の「深掘り候補」リスト

各章末に必ず以下のフォーマットで配置:

```markdown
### 深掘り候補（番号で指示してください）

- **D-001**: M-013 `Issue` クラスの権限ガードロジック [🔴 ASSUMED, 複雑]
- **D-002**: C-018 `ProjectsController#index` の visibility 判定 [🟡 INFERRED, business-critical]
- **D-003**: シーケンス「Issue 通知配信」の subscribers 解決 [🔴 ASSUMED]
```

選定基準（references/outline-tables.md の末尾を参照）:
1. 🔴 ASSUMED ラベルが多い行
2. 複雑度が高い行（メソッド数 / 関連数 / ファイル行数の上位 10%）
3. business-critical キーワード（auth / payment / permission / audit 等）を含む行

#### OUT-D: 章本文の長さ制約は撤廃

outline モードでは:
- **200 行以上 / REF 10 件以上 / Sources Read 5 件以上 は適用しない**
- 代わりに「**全 entity が表のいずれかの行に列挙されているか**」が MECE 基準（Phase 4 の coverage-check.py が自動判定）
- 章本文は表 + 1〜2 段落の解説 + Mermaid 図（該当章のみ）+ 深掘り候補リスト、で構成

---

### このフェーズで気を付けること
- **`comprehensive` モード時**: コードを読まずに章を書くのは禁止。Sources Read に列挙したファイルしか参照してはいけない。200 行 / REF 10 件 / 5 Sources Read を満たす必要あり。
- **`outline` / `interactive` モード時**: 「全 entity 列挙」を最優先。各セルの Confidence ラベルを正直に付ける。🟢 を過剰に付けない（実際に view したものだけ）。
- 章間の整合性は Phase 4 で検証する。
- 不確実性マーカーは隠蔽せず、ドラフトに明示的に残す。これが Phase 5 対話の出発点になる。
- **Phase 3 の完了条件（必須）**。`wbs.json.chapters[]` に含まれるすべての章（標準章、予約章、利用者指定の章）が `drafts/` にあり、本文が空でないこと（コードフェンス外で空行を除き最低 10 行）を確認します。確認してから `state.json` を更新して Phase 3 を完了にします。骨組みのままの章が残っていれば、規約違反として Phase 4 は即時失敗します。

---

## Phase 4 検証と差し戻し

### 目的
インベントリ照合、章品質メトリクス、MECE 検査、整合性検査を自動実行し、不合格章を Phase 3 にループバックさせる。

### 動作手順

1. **trace.json の生成**
   ```bash
   python3 .cc-rsg/skill/scripts/build-trace.py --cc-rsg-dir .cc-rsg --target-dir-for-required drafts
   ```
   これで drafts/*.md 内の `[REF: path](/path#Lline)` を全件 SRC ユニットに解決し、MECE 集計が出る。

2. **coverage-check.py の実行（必須。終了コードに従う）**
   ```bash
   python3 .cc-rsg/skill/scripts/coverage-check.py \
     --cc-rsg-dir .cc-rsg \
     --target-dir-for-required drafts \
     --output-format text
   ```
   この実行は**必須**です。スクリプトの終了コードに従って分岐します。
   - `0` → すべての検証に合格。Phase 4 を続行できます。
   - `1` → 少なくとも 1 件の検証に失敗。手順 3 の差し戻しへ進みます。`state.json` に `all_quality_gates_passed: true` を記録してはいけません。
   - `2` → `inventory.json` などの必須成果物が不足。利用者に報告します。

   検証項目（合計 12 件）
   - inventory 件数（min: max(50, files/20)）
   - macro 型 INV 比率（上限 20%）
   - covered_by 充填率（90%）
   - 章ごとの本文行数（200 行以上）、`[REF:]` 数（10 件以上）、コードブロック（3 個以上）、Mermaid（1 枚以上）、Sources Read（5 件以上）。**`kind: "standard"` の章にのみ適用し、`user_custom` の章は免除します**。
   - questions 件数（10+）、open 比率（上限 20%）
   - MECE カバレッジ（70%+）
   - **チェック 12。利用者指定の成果物**。`goal.json.user_custom_deliverables` に記載された全ファイルが対象ディレクトリ（Phase 4 では `drafts/`、Phase 6 では `final/`）にあり、空でない本文（コードフェンス外で空行を除き最低 10 行）が必要です。

3. **不合格 → Phase 3 ループバック**
   - 終了コードが 1 なら、出力の「gate decision」欄を読んで次の手順を実施します。
     1. 不合格章を特定（例: `章 05-data-model.md: [REF:] が 7 個 < 10 個必要`）
     2. その章の `assigned_inventory_ids` に対応するソースを **追加 view**
     3. Sources Read に追加し、`[REF:]` を増やし、本文を厚くする
     4. 再度 coverage-check.py を実行
   - `user_custom` の章が欠けている場合や本文が空の場合も、同じように Phase 3 に戻します。`wbs.json.chapters[].source_intent` と関連する Phase 5 の対話の回答に基づいて章を書きます。
   - 繰り返しは**最大 3 回**です。`kind: "standard"` の章が 3 回試しても失敗する場合は、`99-unresolved.md` に「品質基準未達」と記録して続行します。`kind: "user_custom"` の章が失敗した場合は、`user.ask` または通常チャットで利用者に、(a) 再試行の継続、(b) 範囲の縮小、(c) 成果物の明示的な取り下げのいずれかを確認します。無断で `99-unresolved.md` に移しません。

4. **クロスリファレンス検証**
   - 章間で同一概念に対する記述が矛盾していないかチェック。
   - 矛盾は `questions.json` に `priority: critical` で追加。

5. **疑問の正規化（deduplication）**
   - Question Bank 全体に対して重複検出を実施。
   - 「明らかに同一」のみ自動マージ、「似ているが微妙に違う」はグループ化フラグを立てて Phase 5 で確認。

6. **検証レポートの保存**
   - `coverage-check.py --output-format json` の結果を `.cc-rsg/coverage-report.json` に保存。
   - 人間可読版を `.cc-rsg/coverage-report.md` に保存。

7. **Phase 4完了**
   - 全章 PASS（または 3 回試行後の質的限界到達）で `state.json` を更新し、Phase 5 へ進む。

### このフェーズで気を付けること
- **coverage-check.py に合格してから Phase 5 へ進みます**（差し戻しは最大 3 回）。`phase_4.all_quality_gates_passed: true` にできるのは、直近の `coverage-check.py` の終了コードが 0 の場合だけです。
- ループバックは「単に文章を水増しする」ことではない。**実コードを追加で読み、引用を増やし、説明を厚くする** ことが目的。
- 章間矛盾を見逃すと Phase 5 の対話量が爆発する。Phase 4 で潰す。
- **`coverage_rate` が 100% 未満の状態で `all_quality_gates_passed: true` にすることは禁止です**。3 回の再試行で全件を網羅できなければ、`all_quality_gates_passed: false` のままとし、未完了の章を記録して利用者に報告します。次のフェーズには進みません。

---

## Phase 5 対話による仕様の精緻化

### 目的
利用者との対話で不確実性マーカーと Question Bank を解消し、仕様書を精緻化する。

### 3 段階すべて必須

`coverage-check.py` で `--max-open-ratio 0.2` を強制しているため、open のまま 20% を残すと Phase 6 に進めない。3 段すべて実施する。

#### 第1段: 全体像提示（必須・1回）

`user.ask` または通常チャットで **1問** だけ提示:

```
未解決疑問の総数: N 件
カテゴリ別内訳: 業務ルール X 件、アーキテクチャ Y 件、データモデル Z 件、…
優先度別内訳: critical X 件、important Y 件、nice-to-have Z 件

進行モードを選択してください:
- すべての疑問に1件ずつ回答する（最も丁寧）
- critical のみ回答する（時間短縮）
- 推測で全部 abandoned にして Phase 6 へ（最速・品質低下）
```

choices: `["すべて回答", "critical のみ", "推測で省略"]`、allow_free_text: true

#### 第2段: critical クラスタ提示（必須・最低 3 クラスタ）

第1段で「すべて」または「critical のみ」を選んだ場合、critical な疑問を関連クラスタにまとめて提示。
**最低 3 クラスタ** を作成（クラスタが足りない場合は中粒度で分割）。

各クラスタを `user.ask` または通常チャットで1問として提示:
```
業務ルールクラスタ A（#Q-005, #Q-008, #Q-012）
これらは購入フロー周辺の疑問です。
連続して回答しますか？

- 連続回答する（推奨）
- このクラスタは後回し
- このクラスタは全部 abandoned
```

#### 第3段: 個別対話（残り全疑問）

各疑問について `user.ask` または通常チャットで個別提示します。

- **question**: 該当コード抜粋 + 暫定仮定 + リスク
- **choices**: `["推測でOK（仕様書に反映）", "正解を入力", "SMEに確認が必要なのでスキップ", "永遠に確定できない（abandoned）"]`
- **allow_free_text**: true

回答を `questions.json` の各エントリに反映:
- `推測でOK` → `status: answered`, `answer: <暫定推測>`
- `正解を入力` → `status: answered`, `answer: <ユーザー自由入力>`
- `SMEに確認が必要` → `status: skipped`
- `abandoned` → `status: abandoned`

### Phase 5 で agent が「水増し」しないために

**questions.json が 10 件未満の場合**:
- Phase 3 のドラフトレビューで「アンビギュアスな箇所」を最低 5 件抽出し、questions.json に追加してから Phase 5 を開始する。
- 抽出観点:
  - 命名規則や設計意図が曖昧な箇所
  - ビジネスルールが推測でしか書けない箇所
  - エラーハンドリング方針が複数解釈可能な箇所
  - フレームワーク標準と異なる特殊実装の意図
  - 未使用コード / 廃止予定コードの扱い

### 回答の反映

- 各回答を該当する章ドラフトに反映（不確実性マーカーを除去 or 更新）
- `[BLOCKED: see Q-NNN]` 節を本文で埋める
- **新しい成果物の構成を定める回答は、実際の作成に反映します**。対話の回答によって、まだ空の `kind: "user_custom"` の章の内容や節構成が確定した場合、または Phase 5 で利用者が新しいファイルを指定した場合は、以下を実施します。
  1. `wbs.json.chapters[]` の該当項目を更新します。`chapter_title` と `assigned_inventory_ids` を設定または調整し、回答の文面を `source_intent` に追記します。
  2. `status: "pending"` に戻して章を Phase 3 に差し戻し、`chapter-investigator` またはメインエージェントによる同等の手順でファイルを執筆します。
  3. Phase 3 の終了後に `coverage-check.py` を再実行します。本文のあるファイルが存在することを確認してから、章を `status: "done"` にします。
- 利用者の回答を `99-unresolved.md` や `state.json.phase_5.user_feedback` に記録するだけで、依頼された章の作成を実行しなければ、規約違反です。

### 再偵察（必要時のみ）

回答を受けて追加調査が必要になった場合は、Phase 3 の追加手順として `workspace.read` で該当コードを読み直し、章を更新します。

### Phase 5 完了判定

`coverage-check.py` の `--max-open-ratio 0.2` 基準を満たす:
- 全疑問の少なくとも 80% が `answered` / `skipped` / `abandoned` のいずれか
- `open` のまま残るのは 20% 未満
- これを満たすまで Phase 5 を継続。

### Phase 5 の省略防止（必須）

Phase 5 では対話を実際に行います。次のいずれかに該当する場合、`phase_5.status: "complete"` を記録してはいけません。
- `questions.json` 内の質問のうち 20% 以上が `status: "open"`。
- Phase 5 で `user.ask` または通常チャットによる質問を 1 回もしていない。
- `questions.json` で `answer` に値が入った質問が 1 件もない。

いずれも自動的に Phase 5 の失敗となります。Phase 6 には進まず、3 段階の対話をやり直します。

Phase 5 を完了する前に、以下を必ず確認します。
1. 全質問数と `open` の件数を数えます。`open / total > 0.2` なら対話を続けます。
2. 少なくとも **Stage 1 の全体像**と **Stage 2 の重大な質問グループ**を、`user.ask` または通常チャットで利用者に提示したことを確認します。残りは Stage 3 で個別に尋ねます。内部メモや `state.json.phase_5.user_feedback` の文字列で対話を代替することはできません。
3. 質問ごとに `answered_by`（利用者の回答かエージェントの推測か）と `answered_at`（実際の UTC 時刻）を記録します。対話せずに 50 件まとめて `answered` にすることは規約違反です。

Phase 6 で依頼内容と成果物を照合する際、これらの条件をもう一度検証します。失敗した場合は Phase 5 に戻ります。

### このフェーズで気を付けること
- 第1段・第2段をスキップして第3段だけ実施するのは禁止（利用者が全体像を掴めない）
- 全疑問に SME レベルの正解を求めると対話が破綻する。`nice-to-have` は推測のままで進めることを許容する
- `abandoned` は本物の「答えが永遠に出ない」ものに限る（労力削減のための濫用禁止）
- **対話をせずに数十件の質問を一括で `answered` にすることは規約違反です**。利用者に実際に尋ねるか、理由を記録して `abandoned` にします。

---

## Phase 6 納品

### 目的
最終成果物として仕様書一式を`.cc-rsg/final/`配下にMarkdownで出力する。

### 動作手順

ファイル名は Phase 2 で確定済みの ASCII slug 規約(`^(0\d|[1-9]\d)-[a-z0-9-]+\.md$`、予約ファイル: `00-metadata.md` / `99-unresolved.md` / `traceability.md`)に従う。Phase 6 では新規命名は行わず、Phase 2 で生成済みのスケルトンに本文を充填する。

1. **章ドラフトの統合**
   - `wbs.json.chapters[]` のすべての章（標準章、予約章、利用者指定の章）を、テンプレートの順序で `drafts/` から `.cc-rsg/final/` へコピーします。利用者指定の章は、利用者の意図に沿った別の順序がなければ通常は末尾に置きます。
   - ファイル名は Phase 2 で確定したものを使います。
   - 下書きの本文が短い場合も章のコピーを無断で省略しません。Phase 3／4 の失敗として報告します。
   - 各章ファイル冒頭のメタコメントは除去する。

2. **トレーサビリティ表の生成(`traceability.md` への充填)**
   - Phase 2 で空ファイルとして生成済みの `traceability.md` に本文を書き込む。
   - 仕様書の各章・節と、参照したソースコードの対応表を生成する。
   - 形式例:

   ```markdown
   | 仕様書セクション | 参照元 |
   |----------------|--------|
   | 3.2 ユーザー無効化 | [REF: src/jobs/user-deactivation.ts](/src/jobs/user-deactivation.ts#L12-L58) |
   ```

3. **「未確定事項」章の生成(`99-unresolved.md` への充填)**
   - Phase 2 で空ファイルとして生成済みの `99-unresolved.md` に本文を書き込む。
   - `questions.json` の `abandoned` ステータスの疑問を集約する。
   - 各未確定事項について「なぜ確定できなかったか」「現時点でどこまで推測したか」「将来確定するために何が必要か」を記載する。
   - 章本文タイトルは `goal.json.output_language` に従う(日本語例: 「第99章: 未確定事項」/ 英語例: `Chapter 99: Unresolved Items`)。ファイル名 `99-unresolved.md` は言語に関わらず固定。

4. **メタデータの生成(`00-metadata.md` への充填)**
   - Phase 2 で空ファイルとして生成済みの `00-metadata.md` に本文を書き込む。
   - 含める内容: 生成日時、対象コードベースのコミットハッシュ(取得可能なら)、Phase 0 で確定したゴール定義、テンプレート選定結果、cc-rsg バージョン。
   - テンプレート選定結果は `wbs.json.template` を読み、採用テンプレート名、参照元、利用者による手直しの有無、承認フェーズを記録する。章一覧と順序も同じ `wbs.json.chapters[]` から記録し、会話履歴から再構成しない。

5. **最終成果物のレイアウト**
   ```
   .cc-rsg/final/
   ├── 00-metadata.md       # メタデータ(Phase 2 で生成、Phase 6 で充填)
   ├── 01-overview.md       # 第1章: 概要
   ├── 02-architecture.md   # 第2章: アーキテクチャ
   ├── 03-...各章...md
   ├── 99-unresolved.md     # 未確定事項(Phase 2 で生成、Phase 6 で充填)
   ├── traceability.md      # トレーサビリティ表(Phase 2 で生成、Phase 6 で充填)
   ├── manual.md            # goal.json で指定された利用者向け個別成果物の例
   └── README.md            # 成果物の読み方ガイド(Phase 6 で生成)
   ```
   標準章と予約章のファイル名は、言語にかかわらず固定の ASCII スラッグを使います。利用者指定のファイル名は `goal.json.user_custom_deliverables` の記載をそのまま使います。本文の章タイトルは `goal.json.output_language` に従います（英語は `# Chapter 1: Overview`、日本語は `# 第1章: 概要` など）。

6. **依頼内容と成果物の照合（完了前の必須検証）**
   - `--target-dir-for-required final` を付けて `coverage-check.py` を再実行します。終了コードは 0 でなければなりません。
   - `goal.json.user_custom_deliverables` の全ファイルが `.cc-rsg/final/{name}` にあり、本文が空でないこと（コードフェンス外で空行を除き 10 行以上）を確認します。`99-unresolved.md` に移したり、`state.json` に次回対応として記録したりすることは禁止です。
   - 予約ファイル 3 点（`00-metadata.md`、`99-unresolved.md`、`traceability.md`）が `final/` に揃っていることを確認します。
   - **state.json で次の条件が成立することを確認します**。
     - Phase 6 完了時の `current_phase` は必ず `6` です。`phase_6.status: "complete"` なのに `2` などの以前の値なら、順序を守らず進んだことを示すため、Phase 6 は不合格です。
     - 0～6 の各 `i` で `phase_i.status == "complete"` の場合、`j < i` を満たすすべての `phase_j.status` も `"complete"` でなければなりません。フェーズの省略は禁止です。
     - `session_history[]` は必須で、空にできません。存在しない場合や空の場合は、フェーズ遷移が一度も記録されておらず、規約違反です。
     - Phase 5 の省略防止条件を確認します。`questions.json` の `open` が 20% 以下で、Phase 5 の `user.ask` または通常チャットによる質問が 1 回以上、`answer` を持つ質問が 1 件以上です。
   - 一つでも検証に失敗した場合は Phase 6 を完了にしません。該当章を再開し（`wbs.json.chapters[].status = "pending"`）、状況に応じて Phase 3 または Phase 5 に戻ります。全件合格するまで繰り返します。
   - Phase 3／4 を追加で繰り返しても、ソースコードで裏付けられないなどの理由で `user_custom` の章を納品できない場合は、`user.ask` または通常チャットで利用者に取り下げを明示的に承認してもらいます。利用者が明示的に取り下げたときのみ、そのファイルの省略が可能です。判断と理由を `state.json.phase_6.user_opt_outs[]` に記録します。

7. **`state.json` のタイムスタンプ**
   - `state.json.session_history[]` の全項目と、すべての `last_updated`、`completed_at`、`timestamp` には、書き込み時に取得した実際の UTC タイムスタンプを使用します（例として `date -u +%FT%TZ`）。すべてのイベントに `2026-01-01T00:00:00Z` のような仮の値を使うと、事後検証ができなくなるため禁止します。
   - **仮のタイムスタンプを検出する方法**。`session_history` の全項目が `T00:00:00Z` や `T12:00:00Z` のような同一の時刻を持つ場合、または `T12:00:00Z`、`T12:10:00Z` のように 10 分刻みで並ぶ場合は、仮の値である可能性が非常に高いと判断します。実際に取得した時刻で `session_history` を再生成します。当時の時刻を記録していない場合は事後に再構成し、概算であることと理由を `00-metadata.md` に記載します。仮の値を黙って残すことは禁止です。

8. **完了の通知**
   - 利用者に、成果物の場所、総ページ数または節数、解決済み質問数、未解決事項数、納品した `user_custom_deliverables` の一覧を報告します。
   - 手順 6 の合格後にのみ、`state.json` を完了状態にします。

### このフェーズで気を付けること
- 「未確定事項」章(`99-unresolved.md`)を省略してはならない。仕様書の信頼性を担保する根幹である。
- メタデータ章(`00-metadata.md`)を省略すると、後で「いつ、どのバージョンのコードから生成したか」が不明になる。
- トレーサビリティ表(`traceability.md`)を省略すると、各記述の根拠が辿れなくなる。
- `scripts/coverage-check.py` は必須ファイル 3 点（`00-metadata.md`、`99-unresolved.md`、`traceability.md`）と `goal.json.user_custom_deliverables` の全ファイルを検証します。不足があればエラーになります。
- **納品を約束した成果物を `99-unresolved.md` の「今後の改善」に移すことは規約違反です**。成果物を作成できない場合は利用者に確認します。

---

## 🆕 Phase 6.5 詳細調査の受付（`depth_mode` が `outline` または `interactive` の場合）

### 目的

`outline` / `interactive` モードでは Phase 6 完了時点の仕様書は「概観テーブル + Mermaid + 深掘り候補」のみ。**ユーザーが気になる箇所を読みながら指摘して、その場で詳細化していく**のがこのモードの本旨。Phase 6.5 は env が明示的に終了されるまで、agent が**深掘り受付状態で待機**する。

### 動作

Phase 6 完了報告の後、agent は以下のメッセージを出して**入力待ち**に入る:

```
✅ 概観仕様書の生成が完了しました（X 章 / Y 表 / Z 深掘り候補）。

各章末尾の「深掘り候補」を確認してください。
気になる項目があれば、次のように指示してください。

- 候補 ID で指示:   「D-001 を深掘りして」「D-007」
- entity ID で指示: 「M-013 Issue を詳しく」「C-018 ProjectsController」
- 自然文で指示:     「権限まわりを詳しく説明して」「Issue の通知配信の仕組みを」

deep-dive を終了する場合は「終了」「完了」「これで OK」と返信してください。
```

### 指示の認識と処理

ユーザー入力を以下のパターンで認識:

1. **明示 ID（最優先）**: `D-NNN` / `M-NNN` / `C-NNN` / `T-NNN` 等のパターンに一致 → 該当行/候補を `wbs.json` / `inventory.json` / 各章の表から検索 → 対応する file と概要を取得
2. **entity 名直接指定**: `Issue クラス` / `ProjectsController` 等の生クラス名 → grep で実ファイル特定
3. **自然文の topic 指示**: `権限` / `通知` / `決済` 等のキーワード → 該当章/表の行を keyword 検索し、上位 3 件をユーザーに提示して「どれを深掘りますか」と確認

### 深掘り章の生成

該当の深掘り対象が確定したら:

1. `agent.delegate` で `chapter-investigator` を起動する。利用できない場合はメインエージェントが同じ手順を実施する。
2. サブエージェントへの prompt:
   - 対象 entity / 候補の ID と概要
   - 該当する実コードファイル一覧
   - 「**comprehensive モード相当の品質基準**で 1 章を執筆せよ」（200 行+, REF 10+, Mermaid 1+, Sources Read 5+）
   - 出力先: `.cc-rsg/drafts/deep/D-NNN-{slug}.md` または `M-NNN-{slug}.md`
3. サブエージェントから戻った key findings をメインが表示
4. **traceability.md を更新**（深掘り章を追記）
5. **元の Layer 1 章の該当行を更新**: confidence を 🟡/🔴 → 🟢 に昇格、「→ 深掘り `D-001` 参照」リンクを追加
6. 完了報告し、再び入力待ちに戻る

### 終了

ユーザーが「終了」「完了」「これで OK」などの完了ワードを送信した時点で:

1. `state.json` を `phase_6_5_completed_at` で更新
2. `final/` 配下を再生成（深掘り章も含めて統合）
3. final/traceability.md を最終版に更新
4. お礼メッセージで env を closing

### このフェーズで気を付けること

- **ユーザー入力を待つ間、agent は polling / 自走を行わない**。明示的指示が来てから動く
- 同じ深掘り対象を**重複指示された場合**は、既存深掘り章を提示して「再生成しますか？」と確認
- 深掘り章を書く間も `chapter-investigator` の戻り値は **mode B 契約**（path + 要約）に従う
- 累積コストを意識: 深掘り 1 件あたり comprehensive 章 1 つ分のコスト。ユーザーに「現在 N 件深掘り完了、累積コスト ~$X」を定期的に示す

---

## Question Bank の運用

### データ構造

`.cc-rsg/questions.json`に蓄積される各疑問エントリは以下のフィールドを持つ。

```json
{
  "id": "Q-042",
  "generated_at_phase": "investigation",
  "category": "business_rule",
  "body": "この決済処理が3回リトライする理由は技術的制約か業務要件か",
  "evidence": {
    "file": "src/payment/payment-retry-handler.ts",
    "lines": "45-58",
    "code_excerpt": "for ($i = 0; $i < 3; $i++) { ... }"
  },
  "related_inventory_ids": ["INV-027"],
  "severity": "important",
  "resolution_type": "ask_sme",
  "status": "open",
  "answer": null,
  "answerer": null,
  "answered_at": null,
  "related_question_ids": []
}
```

### 7標準カテゴリ

1. **business_rule**: 業務ルール
2. **architecture_decision**: アーキテクチャ判断
3. **data_model_intent**: データモデル意図
4. **external_integration**: 外部システム連携
5. **naming_history**: 命名・歴史的経緯
6. **operational_requirement**: 運用要件
7. **security_compliance**: セキュリティ・コンプライアンス

利用者は必要に応じてカスタムカテゴリを追加できる(初版では手動でJSONを編集する想定。UIは将来拡張)。

### 深刻度レベル

- **critical**: この疑問が解消されないと章が書けない。サブエージェントは当該節を空欄(`[BLOCKED]`)で残す。
- **important**: 推測で書けるが、確度が低い。`[CONFIDENCE: LOW]`マーカーを残す。
- **nice-to-have**: 細部の精緻化に関わる疑問。推測で書き、Phase 5で軽く確認する。

### ステータス遷移

```
open → asked → answered
            ↓
            abandoned
```

---

## サブエージェントの動作

### サブエージェントへのプロンプトテンプレート(スケルトン)

Phase 3 で `agent.delegate` を通じて渡すプロンプトの骨組みです。完全版は `references/subagent-prompt.md` を参照してください。

```
あなたは仕様書の特定章を担当する調査エージェントです。

[ゴール定義(goal.jsonから抜粋)]
- 出力言語 / Output language: {output_language}  ("en" または "ja")
- 主たる読者: {primary_reader}
- 粒度希望: {granularity}
- 重視観点: {perspectives}

[出力言語の取り扱い]
- 章本文、見出し、本文中の説明、不確実性マーカーの注釈テキスト、章末尾の詳細疑問リスト本文は すべて {output_language} で記述する。
- 機械可読要素 — ファイル名(ASCII slug)、`[REF: file](/file#Lstart-Lend)`、`[CONFIDENCE: HIGH|MED|LOW]`、`[ASK SME]`、`[ASSUMED: ...]`、`[BLOCKED: see Q-XXX]`、ID(`Q-XXX` / `INV-XXX`) — は言語非依存のまま英語固定。
- 参照資料(`templates/*.md`、`references/*.md`)が日本語で記述されている場合でも、{output_language} == "en" であれば章見出し例・本文サンプル等を意味的に等価な英語に翻訳した上で章本文を生成する。

[担当章]
- 章タイトル: {chapter_title}
- 章で扱うべきインベントリ項目: {inventory_ids}
- WBS の節構成: {section_outline}
- テンプレート定義(該当章の構造): {template_section_markdown}

`section_outline` と `template_section_markdown` は `.cc-rsg/wbs.json` の担当章から読み取り、その値を省略せず渡します。両方の値をテンプレート原本や会話履歴から再生成してはいけません。

[作業指示]
1. 担当インベントリ項目に対応するソースコードを精読する。
2. 章本文を生成する。
3. 各記述には `[REF: file](/file#Lstart-Lend)` 形式で行番号付き Markdown リンクを付ける。
4. 不確実性は隠蔽せず、以下マーカーを使用する。
   - [CONFIDENCE: HIGH | MED | LOW]
   - [ASK SME]
   - [ASSUMED: 推測内容; 根拠: ...]
   - [BLOCKED: criticalな疑問のため空欄]
5. 章末尾に「この章で発生した詳細疑問」リストを付与する。

[制約]
- 推測と事実を混同しない。
- ゴール定義の粒度を超えた詳細記述はしない。
- criticalな疑問にぶつかった場合は当該節を [BLOCKED] として残し完了報告する。

[出力フォーマット]
{詳細は references/subagent-prompt.md を参照}
```

### サブエージェントの判断ロジック

疑問にぶつかった際、サブエージェントは以下の擬似コードで動作する。

```
if 疑問のseverity == "critical":
    当該節を [BLOCKED: see Q-XXX] として残す
    Question Bankに登録
    章の他の節は可能な限り完成させる
    完了報告
else:
    [CONFIDENCE: LOW; ASSUMED: 推測内容] マーカーを残す
    推測でベストエフォートで章を完成
    Question Bankに登録
    完了報告
```

---

## 状態管理と再開

### 状態ファイル `state.json` の構造

```json
{
  "current_phase": 3,
  "phase_progress": {
    "phase_3": {
      "total_subtasks": 12,
      "completed_subtasks": 8,
      "blocked_subtasks": ["chapter_payment", "chapter_auth"]
    }
  },
  "started_at": "2026-05-01T10:00:00+09:00",
  "last_updated": "2026-05-01T14:32:15+09:00",
  "session_history": [
    {"timestamp": "2026-05-01T10:00:00+09:00", "phase": 0, "event": "started"},
    {"timestamp": "2026-05-01T10:15:00+09:00", "phase": 1, "event": "transitioned"}
  ]
}
```

### 再開時の動作

スキル起動時に既存の`.cc-rsg/state.json`を検出した場合、以下メッセージで利用者に状況を報告し意図確認する。なお、`.cc-rsg/goal.json` が読み込めればその `output_language` でメッセージを出力する。`goal.json` 自体が欠落しているなど言語不明の場合のみ、Phase 0 手順3と同じくバイリンガル(英語/日本語併記)で表示してから言語選択を促す。

**英語の再開メッセージのテンプレート（`output_language: "en"` の場合）**

```
A previous cc-rsg session is in progress. The current state is:

- Current phase: Phase 3 (Investigate)
- Progress: 8 of 12 sub-tasks completed; 2 BLOCKED on critical questions
- Question Bank: 23 unresolved questions (2 critical)
- Last updated: 2026-05-01 14:32

What would you like to do?
(A) Resume from where it stopped (finish remaining Phase 3 tasks)
(B) Roll a phase back (resume from a specified phase)
(C) Full reset (delete .cc-rsg/ and start from Phase 0)
(D) Show detailed state, then decide
```

**日本語の再開メッセージのテンプレート（`output_language: "ja"` の場合）**

```
前回のセッションで cc-rsg を実行しています。状況は以下の通りです。

- 現在のフェーズ: Phase 3（コードの調査と章の執筆）
- 進捗: 12サブタスク中8件完了、2件は critical な疑問により BLOCKED 状態
- Question Bank: 未解決疑問 23件(うち critical: 2件)
- 最終更新: 2026-05-01 14:32

以下のいずれを実施しますか?
(A) 続きから再開(Phase 3 残タスクを完了させる)
(B) Phase を巻き戻す(指定する Phase から再開)
(C) 全リセット(.cc-rsg/ を削除して Phase 0 から開始)
(D) 状況を詳細表示してから判断する
```

各Phaseごとの再開メッセージ詳細は段階2で別ドキュメント化する。

---

## 参照ドキュメントとテンプレート

このスキルは以下の参照ドキュメントとテンプレートに依存する。実体は段階2で作成される。

### `references/`配下

- `references/inventory-units.md` はJavaScript／TypeScript と Node.js のインベントリ単位を定義します。
- `references/template-catalog.md` はテンプレートの選定ガイドです。
- `references/question-categories.md` には質問バンクの標準 7 カテゴリの詳細と、カスタムカテゴリの追加方法があります。
- `references/verification-checklists.md` は Phase 4 で使う検証チェックリストです。
- `references/subagent-prompt.md` は Phase 3 で使うサブエージェント用プロンプトの完全版です。
- `references/outline-tables.md` はJavaScript／TypeScript のアウトライン概要表の定義です。
- `references/runtime-adapters.md` は共通能力を Claude Code、GitHub Copilot、Codex、Antigravity などの実行ホストへ対応付けるガイドです。

### `templates/`配下

- `templates/web-app.md`: Webアプリケーション仕様書テンプレート
- `templates/batch-system.md`: バッチ処理システム仕様書テンプレート
- `templates/api-service.md`: APIサービス仕様書テンプレート
- `templates/library-sdk.md`: ライブラリ/SDK仕様書テンプレート
- `templates/typescript-monorepo.md`: Web、Container、共有DB、デプロイを横断するTypeScript npm Workspacesモノレポ仕様書テンプレート

### `scripts/`配下

- `scripts/source-map.py` は対象コードベースからソース単位を抽出し、`source-map.json` を生成します。
- `scripts/build-trace.py` は下書きの `[REF:]` マーカーを `source-map.json` と突き合わせ、`trace.json` に記録します。
- `scripts/build-traceability.py` は `trace.json` を読みやすい `traceability.md` に変換します。
- `scripts/coverage-check.py` は網羅率、下書きの品質、MECE などを検証します（Phase 4）。

---

## ファイルレイアウト

### スキル本体(配布時)

実行ホストが検出するスキル配置（Claude Code では `.claude/skills/`、GitHub Copilot では対応する共有スキルパスなど）の直下を示します。具体的な配置先はホストに合わせます。

```
<installed-agent-skills>/cc-rsg/
├── SKILL.md                          （このファイル）
├── agents/
│   └── chapter-investigator.md
├── references/
│   ├── inventory-units.md
│   ├── template-catalog.md
│   ├── question-categories.md
│   ├── verification-checklists.md
│   ├── subagent-prompt.md
│   ├── outline-tables.md
│   └── runtime-adapters.md
├── templates/
│   ├── web-app.md
│   ├── batch-system.md
│   ├── api-service.md
│   ├── library-sdk.md
│   └── typescript-monorepo.md
└── scripts/
    ├── source-map.py
    ├── build-trace.py
    ├── build-traceability.py
    └── coverage-check.py
```

### 利用プロジェクト側の作業ディレクトリ

```
.cc-rsg/
├── state.json          (現在のフェーズと進捗)
├── goal.json           (Phase 0の回答)
├── recon-report.md     (Phase 1の偵察結果)
├── inventory.json      (全インベントリ項目)
├── wbs.json            (Phase 2の作業分解)
├── questions.json      (Question Bank)
├── drafts/             (各章のドラフトMarkdown、ファイル名は ASCII slug 規約)
│   ├── 00-metadata.md      # Phase 2 で空生成、Phase 6 で充填
│   ├── 01-overview.md
│   ├── 02-architecture.md
│   ├── ...
│   ├── 99-unresolved.md    # Phase 2 で空生成、Phase 6 で充填
│   └── traceability.md     # Phase 2 で空生成、Phase 6 で充填
└── final/              (最終成果物、drafts と同じファイル名)
    ├── 00-metadata.md
    ├── 01-overview.md
    ├── ...
    ├── 99-unresolved.md
    ├── traceability.md
    └── README.md
```

---

## 実装上の重要原則

### 正直さを最優先とする
綺麗で完成度の高い仕様書よりも、正直で穴が見えている仕様書のほうが実務的価値が高い。エージェントが推測した部分とコードから確実に言える部分を明確に区別し、`abandoned`疑問は「未確定事項」として明示する。

### トレーサビリティを担保する
各記述がソースコードのどの位置に由来するかを必ず行番号付きで追跡可能にする。これはKDM(Knowledge Discovery Metamodel)のSourceパッケージ思想を継承するものであり、メンテナンス担当者が後から検証できる仕様書の必須要件である。

### 段階的詳細化を尊重する
最初から完璧な仕様書を狙わない。Phase 1で全体像、Phase 2で骨格、Phase 3で章ドラフト、Phase 5で精緻化、と段階を踏む。各段階で利用者レビューを挟む。

### 再開可能性を保証する
長時間にわたる解析セッションで進捗・既知の事実・未解決の疑問をファイルシステムに記録し、いつでも中断・再開できるようにする。Reversaの`.reversa/state.json`思想を継承する。

---

## 想定されるトラブルとその対処

### コードベースが大きすぎてPhase 1偵察が完了しない
- 対象範囲を明示的に絞る(モノリポの特定モジュール等)。
- Phase 0のゴール定義5問で「対象範囲」も追加で確認する運用を検討。

### サブエージェント並列実行で context が肥大化する
- 1サブエージェント=1章を原則とし、章をさらに細分化することで個々のcontextを小さく保つ。
- 共通参照(`goal.json`, `inventory.json`の関連抜粋)のみ渡し、無関係なファイルは渡さない。

### Question Bankが膨大になり対話が破綻する
- Phase 4の正規化で重複疑問をマージする。
- 深刻度フィルタを使い、まず critical のみ対話する。

### 利用者がレビューに時間を割けない
- 各Phase完了時のレビューは「承認するだけで進む」設計とする。
- 詳細レビューを後回しにしてPhase 6まで進め、最終成果物に対して一括レビューする運用も許容する。

---

## バージョンと変更履歴

- v0.7.1（2026-12-10）。複数のエージェント実行環境で同じ処理を行えるよう、実行ホスト固有のツール名を共通能力へ一般化。
  - **実行ホストの共通契約**。`agent.delegate`、`user.ask`、`workspace.read` などの意味ベース能力を導入し、製品固有のツール名を `references/runtime-adapters.md` に隔離。
  - **委任処理の移植性**。`Task/task()` 固定の手順を廃止し、独立コンテキストを持つ任意のサブエージェントへ `references/subagent-prompt.md` を渡せるよう変更。利用できない場合の逐次フォールバックを明文化。
  - **対話処理の移植性**。選択型 UI と通常チャットを同等の `user.ask` として扱い、対話実施の証跡要件を維持。
- v0.6.1（2026-12-10）。Phase 0 のスキル配置をフルコピーからシンボリックリンクへ変更。
  - **Phase 0 でのスキル一式の配置**。`.cc-rsg/skill` をインストール済みスキル `<skill_dir>` への絶対シンボリックリンクにし、再開時もリンク先を冪等に更新するよう変更。過去のコピー済みディレクトリは生成物としてリンクへ置き換える。後続の `.cc-rsg/skill/...` 参照パスは変更しない。
- v0.6.0（2026-06-29）。外部からの報告に基づき、自動処理パイプラインを修正。
  - **Phase 0 でのスキル一式のコピー**。Phase 0 の手順 2 に `.cc-rsg/skill/` へのコピー（`cp -r <skill_dir>/{scripts,references,templates,agents} .cc-rsg/skill/`）を追加。文書全体で `.cc-rsg/skill/...` を通じて補助スクリプトや参照資料を使っていたが、ディレクトリの作成手順がなかったため各フェーズの初回スクリプト実行が「No such file or directory」で失敗していた。
  - **`[REF:]` のプレースホルダーの統一**。Phase 3 の STEP B とサブエージェント用プロンプトの `<Lstart>`／`Lstart-Lend` は、先頭の `L` を禁じる書式と矛盾していた。そのとおりに書かれた `[REF: file:L42-56]` を `REF_RE` が拒否し、MECE の網羅率が通知なく 0 になっていた。プレースホルダーを数字のみの `<start>`／`start-end` に揃え、パーサーの厳格さは維持した。
  - **`coverage-check.py` の Sources Read の件数集計**。`## Sources Read` と箇条書きの間に空行が 1 行あっても、節の終わりと見なさないよう修正。従来は標準的な Markdown の書式で空行を挟むと `sources_read_count` が 0 になっていた。節は次の見出しで終了する。
- v0.5.0（2026-06-15）。依頼と納品内容の照合を必須化し、試行後の品質基準を強化。
  - **Mermaid のスタイル規約**。`drafts/` と `final/` の図は構造のみを記述し、ノードの塗りつぶし、16 進数の色指定、`style ... fill:` を禁止。描画ホストがテーマに応じた配色を供給し、ダーク／ライト／自動の見た目を統一する。
  - **`user_custom_deliverables` の必須化**。Phase 0 で `free_text_notes` にある `*.md` のファイル名を抽出し、`goal.json.user_custom_deliverables` に保存。Phase 2 では緩和した命名規則で `wbs.json.chapters[]` に `kind: "user_custom"` として追加。Phase 6 では `final/` に本文がある状態（コードフェンス外に 10 行以上）で全件揃っていることを `coverage-check.py` のチェック 12 で検証する。
  - **`[REF: path:line]`／`[REF: path:start-end]` の厳格化**。後続のパーサーが形式を確実に扱えるよう、`(lines X-Y)`、`<!-- file lines a-b -->`、`[REF: ... L1-L138]`、`[REF: file, lines 1-138]`、行指定のない `[REF: file]` などを禁止形式として明記。
  - **Phase 5 の省略防止**。`status: open` が 20% 以上、`AskUserQuestion` の呼び出しが 0 件、または `answer` が入力された質問が 0 件なら、`complete` への移行を拒否する。
  - **Phase 3 の完了条件**。`wbs.json.chapters[]` の標準章、予約章、利用者指定の章すべてに、空行を除いて 10 行以上の本文が必要。
  - **質問文の品質要件**。AskUserQuestion の文面で `\uXXXX` による JSON エスケープを禁止し、誤りやすい漢字の組（`妥/妊`、`暑/署`、`復/複` など）を確認する。
  - **任意の `variants/B/`**。コンテキスト最適化モード B で章ごとの Task 委任とマニフェストへの引き継ぎを行う。`goal.json.context_optimization_mode = "B"` で有効化。
  - **`coverage-check.py`** の `NAMING_EXEMPT` を動的に設定し、利用者指定のファイル名を標準章の命名用正規表現の対象から除外。
- v0.4.1（2026-06-11）。SKILL.md と outline-tables.md で、特定の実行環境に依存する表現を調整。
- v0.4.0（2026-06-09）。上流のスキル一式（SKILL.md、`agents/`、`variants/`、`templates/`、`references/`、`scripts/`）の原文を英語に移行。`goal.json.output_language` は既定で `"en"`。Phase 0 の手順 3 で利用者に 2 言語で尋ねる。
- v0.3.0（2026-06-08）。調査の深さに応じたモード（`comprehensive`／`outline`／`interactive`）を追加。アウトラインモードは Layer 1 と Layer 2 の概要章に信頼度ラベル（🟢／🟡／🔴）を付ける。`references/outline-tables.md` を追加。
- v0.2.0（2026-06-06）。章単位のサブエージェント委任、Phase 4 の検証と差し戻し、粒度のルール、出力言語の選択を追加。
- v0.1.0（2026-05-01）。初版。Phase 0～6 の状態遷移、質問バンク、サブエージェントの動作、ファイル構成を定義。

---

## ライセンスと公開

MIT ライセンス。オープンソース公開を想定して設計されています。
