# JavaScript／TypeScript のアウトライン概要表

cc-rsg の **outline モード**で生成する Layer 1（必ず全列挙される表）の定義集。
採用フレームワークに応じて「どの抽象を表として並べるか」「どの ripgrep パターンで全列挙するか」を定義する。

## 共通方針

### 生成する 5 種類の表

| 表名 | 何を載せるか | 対象 |
|---|---|---|
| **Modules** | トップレベルの責務区分 | ディレクトリ / パッケージ |
| **Entities** | 「もの」を表す型 | model / type / class / interface / component |
| **Actions** | 「振る舞い」を起こす境界 | controller / route handler / endpoint / job |
| **Data** | 永続化スキーマ | DB schema / migrations / collections |
| **Dependencies** | 外部依存 | package.json / ロックファイル / 外部サービス |

この 5 種類の表を outline 仕様書の骨格とし、該当項目がなければ表にその旨を記録する。

### 信頼度ラベル（必須）（各表セル単位）

| マーカー | 意味 | 根拠 |
|---|---|---|
| 🟢 **VERIFIED** | `workspace.read` で実際のコードを読んで確認した | 読み取り履歴に該当ファイルがある |
| 🟡 **INFERRED** | ripgrep / import / 命名規則からの**機械抽出**で確認 | `rg` ヒット行を `[REF: path](/path#Lstart-Lend)` で示せる |
| 🔴 **ASSUMED** | フレームワーク典型挙動からの推測（コード未確認） | 要 SME 確認、`[ASK SME]` マーカー併記 |

**🟢 と 🟡 はソース由来（信頼できる）。🔴 は agent の知識ベースのみ（要確認）**。

### MECE 検査基準（outline モード）

`scripts/coverage-check.py` が以下を機械チェック:

1. **全ファイル列挙**: ファイルツリー上の全ソースファイルが、いずれかの表の行 / 表セル / セクションに**必ず 1 回**出現
2. **VERIFIED 比率**: 全 entity 行のうち 🟢 ラベルが付いた割合（KPI として表示）
3. **🔴 ASSUMED 比率**: 60% を超えたら警告

---

## JavaScript / TypeScript / Node.js

### モジュール一覧表

| ディレクトリ | 役割 |
|---|---|
| `src/pages/` または `src/app/` (Next.js) | ルート / ページ |
| `src/components/` | UI コンポーネント |
| `src/hooks/` | カスタムフック |
| `src/store/` または `src/state/` | 状態管理 |
| `src/lib/` または `src/utils/` | ユーティリティ |
| `src/api/` または `src/services/` | API 呼び出し |
| `public/` | 静的アセット |

### エンティティ一覧表（コンポーネント、型、クラス）

```
rg '^(export )?(default )?(async )?(function|const) [A-Z]\w*' -g '*.{jsx,tsx}'
rg '^(export )?(default )?(abstract )?(class|interface|type|enum) \w+' -g '*.{js,jsx,ts,tsx,mjs,cjs,mts,cts}'
```

カラム: 名前 / 種別 / ファイル / 公開される型や props / 概要 / Confidence

### アクション一覧表（ルートと API エンドポイント）

Next.js（App Router／Pages Router）
```
rg --files -g '**/app/**/route.{js,ts}' -g '**/pages/api/**/*.{js,jsx,ts,tsx}'
```

Express / Fastify / Hono:
```
rg "\.(get|post|put|delete|patch)\(\s*['\"]/" -g '*.{js,ts,mjs,cjs,mts,cts}'
```

### データ一覧表

ORM 使用時（Prisma 等）:
```
view prisma/schema.prisma
```

State store（Zustand / Redux）も entities として別表化:
```
rg "create<.*>\(\(" src/store/
```

### 依存関係一覧表

`package.json` の `dependencies`、`devDependencies`、`peerDependencies` と、プロジェクトで採用しているロックファイルを確認する。モノレポでは対象ワークスペースごとに集計し、外部 API やストレージなどの実行時依存は設定や呼び出し元と紐付ける。

---

## TypeScript npm Workspaces モノレポの補助表

`templates/typescript-monorepo.md` を選択した場合、共通5表に加えて以下の補助表をLayer 1で全列挙する。各行はコードまたは設定ファイルへの `[REF:]` を持ち、該当なしの場合は空欄ではなく「検出なし」を明記する。

### Workspaces

| Package | package name | Path | 種別 | 依存先 | Entry points | Stage |
|---------|--------------|------|------|--------|--------------|-------|
| ... | ... | `apps/web` / `apps/container` / `packages/shared` | app / shared | ... | ... | ... |

### Next.js paths

| URL path | App Routerファイル | Page/Layout/Route | Server/Client境界 | Rendering | Auth | 入口関数 |
|----------|-------------------|-------------------|-------------------|-----------|------|----------|
| ... | ... | ... | ... | SSG / SSR / ISR / CSR | ... | ... |

### Entry points / call graph

| Flow | 入口 | Call chain | Network/process境界 | State/DB更新 | Response | 再レンダリング起点 |
|------|------|------------|---------------------|-------------|----------|---------------------|
| ... | UI event / CLI / HTTP / signal | `entry -> ...` | ... | ... | ... | ... |

- 重要関数は目的、主要分岐、入出力を記録する
- 単純なformat、mapping、validation utilは1行に要約する
- 実際のimportとcall siteがない関係はgraphへ追加しない

### Environment variables

| 変数 | 定義ファイル/環境 | 使用箇所 | 目的 | build/runtime | public/secret | 不足/未使用 |
|------|------------------|----------|------|---------------|---------------|------------|
| ... | ... | ... | ... | ... | ... | ... |

### Scripts / CI / Deployment

| 入口 | Script/Workflow | 実行対象 | 呼び出すcommand/script | 対象環境 | DB migration | External service | 失敗処理 |
|------|-----------------|----------|------------------------|---------|--------------|------------------|----------|
| ... | ... | ... | ... | dev / preview / production | ... | ... | ... |

### Container / Compose / Image

| Stage/Compose | Service | Build/Image | Ports/Network | env/secret | Volume | Healthcheck | Start/Stop入口 |
|---------------|---------|-------------|---------------|------------|--------|-------------|----------------|
| ... | ... | ... | ... | ... | ... | ... | ... |

### Drizzle schema properties

| Table.property | 型 | NULL/default/index/FK | 必要性 | SET箇所/目的 | READ箇所/目的 |
|----------------|----|-----------------------|--------|--------------|---------------|
| ... | ... | ... | ... | ... | ... |

### Shared in-memory objects

| Object.property | 型 | 目的 | Shared範囲/lifetime | SET箇所/目的 | READ箇所/目的 | 更新/再レンダリング |
|-----------------|----|------|---------------------|--------------|---------------|--------------------|
| ... | ... | ... | browser / request / process | ... | ... | ... |

### 抽出の最小コマンド

```bash
# workspaces
jq -r '.workspaces[]' package.json

# Next.js paths and entries
rg --files apps/web/src/app -g '**/page.tsx' -g '**/layout.tsx' -g '**/route.ts'
rg 'use (server|client)|router\.refresh|revalidate(Path|Tag)' apps/web/src/app -g '*.{ts,tsx}'

# scripts / env / deploy
rg --files -g 'scripts/**' -g '.env*' -g 'Dockerfile*' -g 'docker-compose*.yml' -g '.github/workflows/**'
rg 'process\.env\.[A-Z0-9_]+' apps packages scripts -g '*.{ts,tsx,js,mjs,cjs}'

# DB / shared object properties
rg 'pgTable\(|use(State|Ref|Reducer)\(|createContext\(|createStore\(' apps packages -g '*.{ts,tsx}'
```

---

## Mermaid 図のテンプレート

outline モードでは Layer 2 として以下を最低 1 枚ずつ生成:

### ER 図（エンティティ一覧表とデータ一覧表から自動生成）

```mermaid
erDiagram
    User ||--o{ Issue : creates
    Project ||--o{ Issue : contains
    Issue }o--|| Status : has
```

### モジュール依存図

```mermaid
graph LR
  controllers --> services
  services --> repositories
  repositories --> database[(DB)]
```

### シーケンス図（代表ユースケース 1〜3 本）

```mermaid
sequenceDiagram
  participant U as User
  participant C as IssuesController
  participant S as IssueService
  participant DB as Database
  U->>C: POST /issues
  C->>S: create(params)
  S->>DB: INSERT
  DB-->>S: id
  S-->>C: Issue
  C-->>U: 201 Created
```

### 状態遷移図（典型 entity 1〜2 個）

```mermaid
stateDiagram-v2
  [*] --> open
  open --> in_progress: assign
  in_progress --> closed: resolve
  in_progress --> open: reopen
```

---

## 深掘り候補（Layer 3）の選定基準

outline モードでは各表の末尾に **「深掘り候補」セクション**を必ず置く。agent は以下を優先的に候補に挙げる:

1. **🔴 ASSUMED 比率が高い行**（agent が確認できなかった ≒ 重要かもしれない）
2. **複雑度の高い行**（メソッド数が多い、関連数が多い、ファイル行数が多い）
3. **特殊な実装パターンを持つ行**（meta-programming、callback 多用、複雑なクエリ）
4. **ビジネス的に critical な行**（決済 / 認証 / 権限 / 監査ログ等のキーワードを含む）

候補リスト形式（ID 付き）:

```markdown
### 深掘り候補（番号で指示してください）

- **D-001**: M-013 `Issue` クラスの権限ガードロジック [🔴 ASSUMED, 複雑]
- **D-002**: C-018 `listProjects` の visibility 判定 [🟡 INFERRED, business-critical]
- **D-003**: シーケンス「Issue 通知配信」の subscribers 解決 [未検証, 複雑]
- **D-004**: 状態遷移「`Issue.status`」の遷移チェック [🔴 ASSUMED]
- **D-005**: 検索クライアント `@elastic/elasticsearch` の接続先 [🟡 INFERRED]
```

ユーザーが `D-001 深掘りして` あるいは `Issue の権限を詳しく` と指示すると、main agent は該当 ID を recognize して chapter-investigator を起動する（Phase 6.5 参照）。
