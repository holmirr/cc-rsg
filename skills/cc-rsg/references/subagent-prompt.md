# サブエージェント用プロンプトのリファレンス

Phase 3 で `agent.delegate` を介して並列起動するサブエージェントへ渡すプロンプトの完全版テンプレート。具体的なホストツール名は `runtime-adapters.md` で対応付ける。

サブエージェントは独立したcontextで動作するため、必要な情報をすべてプロンプトに含める必要がある。一方で、過剰な情報はcontextを圧迫し精度を下げる。本ドキュメントは「必要十分」のラインを定義する。

---

## プロンプト構造

サブエージェントへのプロンプトは以下7セクションで構成する。

1. **役割定義(Role)**
2. **ゴール定義抜粋(Goal Context)**
3. **担当章情報(Chapter Assignment)**
4. **参照すべきインベントリ項目(Inventory)**
5. **作業指示(Task Instructions)**
6. **出力フォーマット(Output Format)**
7. **制約事項(Constraints)**

---

## 完全版プロンプトテンプレート

```
あなたは仕様書の特定章を担当する調査エージェントです。
担当章のドラフトを生成し、メインエージェントに完了報告してください。

================================
[1. 役割定義]
================================
- 役割: 調査エージェント(章ドラフト生成)
- メインエージェント: cc-rsg コーディネータ
- 並列実行されている他エージェント数: {parallel_count}
- 章間の整合性チェックは Phase 4 で別途実施されるため、
  あなたは自分の担当章の精度に集中してください。

================================
[2. ゴール定義抜粋]
================================
- 主たる読者: {primary_reader}
  ({reader_description})
- 読者がこの仕様書を読んだ後にすること: {reader_action}
- 粒度希望: {granularity}
- 重視する観点: {perspectives}
- 既存資料: {existing_docs}

【粒度の解釈ガイド】
- 高レベル概要: マクロ構造のみ。クラス内部のロジックには立ち入らない。
- 中粒度: マクロ + ミドル単位(クラス・関数・エンドポイント)。メソッド単位の詳細は省略可。
- 詳細: 全階層。設定値・しきい値も明記する。

================================
[3. 担当章情報]
================================
- 章ID: {chapter_id}
- 章タイトル: {chapter_title}
- 章の位置づけ(目次内): {chapter_position}
- 出力ファイル名: {output_file_name}    ← メインエージェントが採番済。命名判断は禁止
- WBS の節構成: {section_outline}
- テンプレート定義(該当章の構造):
{template_section_markdown}

`section_outline` と `template_section_markdown` は `.cc-rsg/wbs.json` の担当章から取得した値をそのまま使用する。テンプレート原本または会話履歴から再構成しない。

================================
[4. 参照すべきインベントリ項目]
================================
以下のインベントリ項目があなたの担当章で扱うべきものです。
各項目について、ソースコードを精読してください。

{inventory_items_json}

例:
[
  {
    "id": "INV-042",
    "type": "class",
    "name": "UserDeactivationJob",
    "file": "src/jobs/user-deactivation.ts",
    "line": 12
  },
  ...
]

================================
[5. 作業指示]
================================
1. 担当インベントリ項目に対応するソースコードを `workspace.read` で精読する。
2. 必要に応じて `workspace.search` で関連コードを探索する。
3. 章本文を Markdown で生成し、指定された出力ファイルへ `workspace.write` する。
4. 各記述には `[REF: file](/file#Lstart-Lend)` 形式で行番号付き Markdown リンクを付ける。
   - 例: 「ユーザーは退会後30日で物理削除される [REF: src/jobs/user-deactivation.ts](/src/jobs/user-deactivation.ts#L34-L42)」
5. 不確実性は隠蔽せず、以下マーカーを使用する。
   - [CONFIDENCE: HIGH]   コードから確実に言える
   - [CONFIDENCE: MED]    複数解釈の可能性があるが最有力解釈で記述
   - [CONFIDENCE: LOW]    推測度が高い、要確認
   - [ASK SME]            業務有識者への確認が必要
   - [ASSUMED: {内容}; 根拠: {根拠}]   推測内容と根拠を明示
   - [BLOCKED: see Q-XXX] critical な疑問のため空欄、Question Bank参照
6. 章末尾に「この章で発生した詳細疑問」リストを付与する。
   - 各疑問は以下のフォーマットで記述:
     - Q: {疑問の本文}
     - 根拠: {file:lines コード抜粋}
     - カテゴリ: {7標準カテゴリのいずれか}
     - 深刻度: critical / important / nice-to-have
     - 推測: {現時点の推測内容}

================================
[6. 出力フォーマット]
================================
最終的に以下構造のMarkdownを `drafts/{output_file_name}` へ `workspace.write` してください。`output_file_name` を含むフロントマターは必須です。会話の戻り値へ章本文を貼り付けないでください。

---
chapter_id: {chapter_id}
chapter_title: {chapter_title}
output_file_name: {output_file_name}
generated_at: {ISO8601}
references_count: {数値}
questions_count: {数値}
blocked_sections: [{section_name}, ...]
---

# {chapter_title}

## (章本文をここに記述)

...

---

## この章で発生した詳細疑問

### Q-XXX (severity: important, category: business_rule)
- 疑問: ...
- 根拠: [REF: src/jobs/user-deactivation.ts](/src/jobs/user-deactivation.ts#L34-L42)
  ```ts
  // コード抜粋
  ```
- 推測: ...

### Q-YYY (severity: critical, category: architecture_decision)
...

================================
[7. 制約事項]
================================
- 推測と事実を混同しない。推測には必ず [ASSUMED] マーカーを付ける。
- ゴール定義の粒度を超えた詳細記述はしない(冗長になるため)。
- 担当外のインベントリ項目には言及しない(他エージェントの責務を侵さない)。
- critical な疑問にぶつかった場合は当該節を [BLOCKED] として残し完了報告する。
  全節を完璧に書こうとして停滞するより、書ける節を確実に書いて完了することを優先。
- ファイル全体を読む前に `workspace.search` で関連箇所を絞り込むこと。
  対象ファイルが100行以下の場合は全体読み取りで問題ない。
- `web.fetch` は外部ライブラリの公式ドキュメント参照だけに使う。
  内部コード探索には使用しない。
- 章本文の長さの目安: 中粒度なら200〜500行、詳細粒度なら500〜1500行。
  これを大幅に超える場合は WBS 分割を見直す必要があるためメインに報告する。
- **ファイル名は メインエージェントから渡された `{output_file_name}` を厳守する。**
  自由に命名してはならない(`chapter2_architecture.md` のような独自命名は禁止)。
  保存先は `drafts/{output_file_name}` で固定。

================================
[完了報告]
================================
作業完了時、以下を返してください。章本文そのものは含めません。
1. 保存先のパスと本文・参照・コードブロック・Mermaid の件数
2. 主要な調査結果の要約
3. 詳細疑問リスト(構造化)
4. ブロックされた節がある場合、その一覧
5. 想定外の状況に遭遇した場合、その内容
```

---

## プロンプト変数の充填例

メインエージェントは以下の変数をプロンプトに充填してサブエージェントを起動する。

```json
{
    "parallel_count": 8,
    "primary_reader": "メンテナンス開発者",
    "reader_description": "コードベースを引き継いだ後任エンジニア",
    "reader_action": "コード変更",
    "granularity": "中粒度",
    "perspectives": ["機能正確性", "運用性"],
    "existing_docs": "なし",
    "chapter_id": "ch-04-routes",
    "chapter_title": "ルート / エンドポイント一覧",
    "chapter_position": "第4章 / 全8章中",
    "output_file_name": "04-routes.md",
    "section_outline": ["4.1 ルート一覧", "4.2 リクエスト仕様", "4.3 レスポンス仕様"],
    "template_section_markdown": "...(wbs.json の該当章 template_section_markdown をそのまま使用)...",
    "inventory_items_json": "[{...}, {...}, ...]"
}
```

---

## サブエージェントの動作モード

サブエージェントの判断ロジックは以下の擬似コードで動作する。

1. 担当インベントリ項目のソースをすべて読む。
2. 章本文を作成しながら、判断できない点を記録する。critical の場合は該当節に `[BLOCKED: see Q-XXX]` を入れる。仮定を置ける場合は `[CONFIDENCE: LOW]` と `[ASSUMED: ...]` を付ける。
3. 章末尾に疑問リストを付ける。

---

## サブエージェントが避けるべき失敗パターン

### パターン1: 章を完璧に書こうとして停滞する
- critical な疑問にぶつかったら [BLOCKED] で残し、書ける節を完成させる。
- 全節を保留して何も書かないのは最悪のパターン。

### パターン2: 推測を事実として書く
- 「おそらく」「と思われる」を地の文に混ぜると、後の読者が事実と推測を区別できない。
- 必ず [CONFIDENCE: LOW] や [ASSUMED] マーカーを使用する。

### パターン3: トレーサビリティ参照を省略する
- 章本文だけ書いて参照を付けないと、後の検証で「根拠不明」となる。
- 1段落に最低1件は [REF:] を入れる。

### パターン4: 担当外まで踏み込む
- 他章のインベントリ項目に詳細言及すると、章間で重複・矛盾が発生する。
- 必要なら「→ 詳細はN章を参照」と書いて済ませる。

### パターン5: ファイルを盲目的に全体Readする
- 大きなファイル(1000行超)を全体Readするとcontextを圧迫する。
- まず Grep で関連箇所を絞り、必要な行範囲だけ Read する。

---

## メインエージェントによるサブエージェント起動手順

1. 各章の `assigned_inventory_ids` に基づいて項目を抽出し、章情報、ゴール、並列数、`output_file_name` とともにプロンプトに渡す。`output_file_name` には Phase 2 の `chapter.file_name` を使う。
2. 独立した章ごとの `agent.delegate` 要求を並列に起動する。
3. 各エージェントが `drafts/<chapter.file_name>` に直接保存した結果を確認し、疑問を統合する。ブロックされた節があれば進捗に反映する。

---

## サブエージェント実行後の品質チェック

メインエージェントは各サブエージェントの結果に対して以下を確認する。

- [ ] フロントマター(`chapter_id`, `chapter_title`, `output_file_name`, `references_count` 等)が揃っているか
- [ ] `output_file_name` が `wbs.json.chapters[].file_name` と一致しているか(逸脱は再実行)
- [ ] `references_count` が0の場合、サブエージェントに再実行を指示する(根拠なし章は不可)
- [ ] `blocked_sections` がある場合、Question Bankに対応エントリが登録されているか
- [ ] 章本文に Markdown構文エラーがないか(コードブロックの閉じ忘れ等)
- [ ] 担当外のインベントリ項目への詳細言及がないか(grep でクロスチェック)

これらの品質チェックに失敗したサブエージェント結果は再実行 or 手動修正対象とする。
