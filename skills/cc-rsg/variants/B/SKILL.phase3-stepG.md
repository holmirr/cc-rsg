#### STEP G マニフェストへの引き継ぎを伴う章単位の委任（モード B）

**コンテキスト最適化モード B** が有効な場合、章ごとに独立した `chapter-investigator` を `agent.delegate` で起動し、戻り値のパスと要約のみを処理します。サブエージェントは `workspace.write` で `drafts/NN-slug.md` に本文を直接保存します。メインエージェントは必要なときだけ `workspace.read` で開きます。

**G-1. 委任要求のテンプレート**

```
agent.delegate(
  description="ch05 データモデルの調査",
  agent="chapter-investigator",
  prompt="""
あなたは第5章「データモデル」を担当する chapter-investigator です。

対象の inventory_ids
- INV-012 (Project)
- INV-013 (Issue)
- INV-014 (User)
- INV-015 (Role)

workspace.read で読む実ソース
- src/models/project.ts
- src/models/issue.ts
- src/models/user.ts
- src/models/role.ts
- prisma/schema.prisma（関連部分）

下書きの出力先は .cc-rsg/drafts/05-data-model.md です。

品質基準
- 本文は 200 行以上
- `[REF: path](/path#Lstart-Lend)` は 10 件以上
- フェンス付きコードブロックは 3 個以上
- Mermaid 図は 1 枚以上（ER 図）
- ## Sources Read に 5 ファイル以上

【モード B の重要事項】戻り値にはパス、要約、詳細な質問、BLOCKED 節を含め、
章本文は貼り付けないでください。詳細な質問は drafts/05-data-model.md
末尾の <!-- DETAIL_QUESTIONS --> コメントにも保存してください。
戻り値には上位 5 件のみ列挙します。

goal.output_language == "ja" なら、章本文、見出し、説明文、
詳細な質問を日本語で書いてください。コードブロック、ファイルパス、
JSON キー、[REF: ...] マーカーと固定見出し「## Sources Read」は
英語のまま維持してください。
"""
)
```

**G-2. サブエージェントの戻り値の処理**

サブエージェントの戻り値は 4 ブロックです。以下の順で処理します。

1. **主な調査結果**を会話で提示し、章の要点を共有します。
2. **調査中に生じた詳細な質問**の上位 5 件を `questions.json` に追加します。
3. **マニフェストの行**を `.cc-rsg/state/manifest.md` に 1 行**追記**します（G-3 を参照）。
4. **本文を読まずに次の章へ進みます**。Phase 4 の検証や章間の整合性確認で必要な場合だけ、`workspace.read` で `drafts/NN-slug.md` を開きます。

**G-3. マニフェストの更新**

章単位の委任が一つ完了するたびに、`.cc-rsg/state/manifest.md` に 1 行を追記します。ファイルが存在しない場合は、`workspace.write` で次の見出しを含むファイルを作成します。

```markdown
# cc-rsg 下書きマニフェスト

| NN | slug | path | inventory_ids | 行数 | 主なトピック |
|----|------|------|----------------|------|----------------|
| 05 | data-model | .cc-rsg/drafts/05-data-model.md | INV-012,INV-013,INV-014,INV-015 | 234 | Project、Issue、User、Role の関係 |
```

メインエージェントが Phase 4／5／6 で章単位の概要を必要とするときは、このマニフェストを入口にし、必要な章だけを `workspace.read` で開きます。

**G-4. 重要な制約**

- **並列委任**。独立した全章を同じバッチで `agent.delegate_many` または複数回の `agent.delegate` に投入し、完了を逐次待たないでください。ホストの同時実行上限が 1 の場合だけ逐次委任します。
- **独立コンテキスト**。委任先がメインエージェントとコンテキストを共有する単なるキューである場合、`agent.delegate` を利用可能とは見なしません。
- **各章につき 1 回起動**。複数章を 1 つのサブエージェントへまとめません。
- **戻り値に章本文が含まれた場合**は、本文を会話へ投入せず、結果契約を再確認して再委任します。
- すべてのホスト固有の起動名は `references/runtime-adapters.md` へ対応付けます。

`agent.delegate` を利用できない場合や委任を希望しない場合は、メインエージェントが各章の STEP A～F を逐次実行します。
