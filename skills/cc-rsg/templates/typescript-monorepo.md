---
template_name: typescript-monorepo
template_version: 0.1.0
last_updated: 2026-12-13
description: principlesに準拠するNext.js、Node.js Container、共有パッケージで構成されたTypeScript npm workspacesモノレポの仕様書テンプレート。
---

# TypeScript npm Workspaces モノレポ仕様書テンプレート

このテンプレートは、`apps/web`、`apps/container`、`packages/shared` を中心とする TypeScript npm workspaces モノレポの仕様書を生成するための章立てです。

Next.js App Router、Node.js 24 LTS、PostgreSQL、Drizzle ORM、postgres.js、Vercel、OCI ARM上のDocker Containerを標準構成とします。代替技術を採用している場合、互換と推測してはならず、原則との差分、採用理由、影響を明示します。

処理フローは「実際にコード上で到達可能な入口関数」を1つ以上決め、その関数から呼ばれる重要な関数を呼び出し順に再帰的に追跡します。単なるファイル一覧や典型実装だけで処理の実態を補いません。根拠を特定できない箇所は `[BLOCKED: see Q-XXX]`、確認が必要な設計判断は `[ASK SME]` とします。

---

## 章立て

### 第1章: 概要とモノレポ全体構成

<!-- meta: システム目的、workspace、実行環境、外部サービス、依存方向、3環境を俯瞰する。ルートpackage.json、各workspace package.json、README、主要設定を全件照合し、存在しないworkspaceや通常と異なる配置を推測で正規化しない。 -->

#### 1.1 システム目的
- 解決する業務問題
- 主要ユーザー / ステークホルダー
- 主要ユースケースと仕様書で扱う範囲

#### 1.2 Workspace と責務
| Workspace | package name | 主な責務 | 実行場所 | 依存先 | 公開/内部 |
|-----------|--------------|---------|---------|--------|----------|
| `apps/web` | ... | Next.js App Router Web | 開発PC / Vercel | ... | ... |
| `apps/container` | ... | Node.js サーバー | 開発PC / OCI ARM Docker | ... | ... |
| `packages/shared` | ... | 型、DB、共通ロジック | Web / Containerから参照 | ... | 内部 |

- ルート `package.json` の `workspaces`
- `@repo/*` 依存方向
- Workspace外から提供されるロジックの所在
- 原則と異なる境界、例外、未移行箇所

#### 1.3 全体構成図
- Browser、Vercel、Container、PostgreSQL、GitHub、GitLab Container Registry、OCI の関係
- Development / Preview / Production の境界
- Web から Container への経路と Container から Web への直接依存がないことの確認
- Mermaidコンポーネント図

#### 1.4 技術選定と原則準拠
- Node.js 24 LTS、TypeScript strict、npm workspaces
- Next.js App Router、Turbopack、Tailwind CSS
- Auth.js Credentials / JWT
- Drizzle ORM、postgres.js、PostgreSQL
- Vercel、OCI ARM、Docker Compose
- 原則から外れる選択と明示的な適用除外

---

### 第2章: 処理フローの入口と呼び出し順

<!-- meta: 各処理を入口関数から呼び出し順に再帰的に追跡する。この章のフォーマットを以降のWeb、Container、認証、DB、デプロイフローにも適用する。重要関数は詳細、単純なutilは役割と入出力だけを記述する。関数名が似ているだけで同一処理とみなさず、importとcall siteで接続を証明する。 -->

#### 2.1 フロー一覧
| Flow ID | 業務/操作 | 入口関数 | 実行起点 | 重要な境界 | 最終結果 |
|---------|----------|----------|----------|------------|----------|
| FLOW-001 | ... | `Component` / `action` / `handler` | User action / HTTP / CLI | Browser→Server→DB | ... |

#### 2.2 フロー記述の必須形式
各フローを次の形式で記述する。

```text
入口:
1. 入口関数の名前、ファイル、イベント/HTTP/CLI起点、入力
2. 入口関数内の呼び出しをソース順に列挙
   2.1. 被呼出関数の目的、入力、主要分岐、返値/副作用
   2.2. その関数が呼ぶ重要関数を再帰的に記述
3. プロセス/ネットワーク境界を明示
4. エラー時の伝播、変換、通知を記述
5. サーバーレスポンスとクライアント受信後の処理を記述
6. setState/useActionState/store/cacheの更新対象を記述
7. 再レンダリングを開始するコンポーネントと起点を記述
```

#### 2.3 呼び出し階層の省略基準
- 重要関数: 分岐、認証、権限、状態更新、永続化、外部通信、レンダリングを担う関数を詳細に記述
- 支援関数: validation、format、mappingなどは目的、入力、出力、失敗条件を簡潔に記述
- 呼び出し列から到達しない関数を「同じフロー」と断定しない
- 同一処理を同期/非同期、Server/Client、プロセス内/HTTPで混同しない

#### 2.4 実行境界と状態
| 境界 | 実行場所の変化 | 転送データ | 待ち合わせ | エラー表現 | 根拠 |
|------|---------------|-----------|-----------|-----------|------|
| ... | Client→Server / Web→Container / Container→DB | ... | ... | ... | ... |

---

### 第3章: Next.js Web画面（path別）

<!-- meta: `src/app/**` の全URL pathを独立した節として列挙する。各pathについてpage/layout/loading/error/not-found、Route Group、Parallel/Intercepting Route、動的segment、Server/Client Component境界、componentネスト、SSG/SSR/ISR/CSR分類、cache/revalidate、認証要否を実ソースで確認する。pages/やmiddleware.tsは原則違反または未移行として明記する。 -->

#### 3.1 path / レンダリング一覧
| URL path | App Routerファイル | 種別 | Rendering | Static生成 | Revalidate/cache | 認証 | 入口 |
|----------|-------------------|------|-----------|------------|-----------------|------|------|
| `/` | `app/page.tsx` | Page | SSG / SSR / ISR / CSR | ... | ... | ... | ... |
| `/...` | ... | Page / Route Handler | ... | ... | ... | ... | ... |

- Route GroupはURLに出ないが、layout適用範囲として記録する
- `[id]`、`[...slug]`、`[[...slug]]` のparams型と値の生成方法を記録する
- `route.ts` をWeb画面pathと分離せず、呼び出し関係がある場合は相互参照する

#### 3.2 path別詳細
各pathを `#### 3.2.x {path}` として分け、次を記述する。

- page/layout/loading/error/not-found のファイルと継承関係
- Componentのネスト構造
  - Root Layout → Route Layout → Page → 子コンポーネント
  - Server Component / Client Component / Suspense境界
- データ取得関数と呼び出し順
- `generateStaticParams`、`generateMetadata`、`dynamic`、`revalidate`、`fetch` cache、`no-store` の有無
- SSG / SSR / ISR / CSR分類の根拠
- Client Componentのevent handler、Server Action、Route Handler、Container callの起点
- 成功時のstate更新、cache再検証、再レンダリング開始地点
- 認証、権限、not-found、error、loading時の分岐
- Mermaidコンポーネントネスト図

#### 3.3 Path横断の例外
- `pages/`、Pages Router API、`middleware.ts`、重複ルート
- 同一コンポーネントが複数pathから異なるpropsで利用される経路
- Server ComponentからClient Componentへ渡る直列化可能データ
- Client bundleへ秘密が露出しないこと

---

### 第4章: Next.js 認証・認可フロー

<!-- meta: Auth.jsの入口からsession/JWT発行、cookie、proxy、Server Action、Route Handler、各pageの認可までを追跡する。proxyだけに依存せず、保護対象のAction/Route Handler自身でauth()と権限判定が行われることを確認する。認証方式やroleを推測しない。 -->

#### 4.1 認証構成
- `src/auth.ts` の `NextAuth`、Providers、Credentials `authorize`
- `AUTH_SECRET` を含む環境変数と設定箇所
- JWT strategy、JWT/session callback、型拡張
- `app/api/auth/[...nextauth]/route.ts` の `GET` / `POST` export
- `src/proxy.ts` と matcher、`authorized` / permission判定
- `middleware.ts` が存在する場合の原則差分

#### 4.2 ログインフロー
入口をLogin UIまたはAuth Route Handlerとし、次を順に記述する。

1. Client formのsubmit / action起点
2. Server ActionまたはHTTP requestが発生する地点
3. validationとCredentials `authorize`
4. user/credential検証とDBアクセス
5. JWT生成、callback、session cookie、redirect
6. Clientでのstate/URL更新
7. 保護ページの再レンダリング開始地点
8. 失敗時のerror responseまたはaction state

#### 4.3 ログアウトとセッション失効
- `signOut` の入口、cookie無効化、redirect
- cookie/JWT期限、失効条件、強制ログアウトの有無
- 複数端末、token rotation、同時セッション制御がない場合も「なし」と明示

#### 4.4 ページ・Action・Route Handler・Resource認可
| 保護対象 | 認可入口 | `auth()` | role/permission判定 | Resource判定 | 失敗時挙動 |
|----------|----------|----------|--------------------|--------------|------------|
| path / action / route | ... | ... | ... | ... | redirect / 401 / 403 / 404 |

- `src/proxy.ts` による事前制御
- Server Action / Route Handlerでの独立した認証認可
- データレベル認可（対象recordの所有者/tenant/role）
- session/JWTに秘匿すべき値を格納していないこと
- SSOを採用している場合の追加provider、callback、account linkage

---

### 第5章: WebとContainerの連携

<!-- meta: WebからContainerへ発生する全連携を、Web側の入口関数からHTTP request、Container handler、レスポンス、Client state、再レンダリングまで1本のcall chainとして追跡する。直接DBアクセスとの使い分け、URL/env由来、認証伝播、timeout/retryを確認し、HTTP self-callは推測で補わない。 -->

#### 5.1 連携一覧
| 連携ID | Web入口 | URL/env変数 | Method | 認証 | Container入口 | 戻り値 | Client更新/再描画 |
|--------|---------|-------------|--------|------|---------------|--------|-------------------|
| INT-001 | ... | ... | ... | ... | ... | ... | ... |

#### 5.2 連携フロー詳細
各連携について以下を呼び出し順で記述する。

1. User event、Server Component、Server Action、またはRoute Handlerから開始する入口
2. Container URLを取得する環境変数と実行環境
3. request body、header、credential/token、validation
4. `fetch` / WebSocket requestが発生する正確な行
5. Container側でlistener/router/handlerが受信する経路
6. 認証、認可、business logic、DB/外部サービス呼び出し
7. Containerのstatus code、response body、error normalization
8. Web側でのresponse判定、schema validation、逆シリアライズ
9. `useActionState` / `setState` / store / cache更新
10. `revalidatePath`、`revalidateTag`、`router.refresh`、またはRSC navigation
11. 再レンダリングを開始するClient/Server Component
12. timeout、retry、cancel、fallback時の分岐

#### 5.3 ネットワークとセキュリティ境界
- Developmentでのservice name / localhostと、Preview/Productionの公開URL
- CORS、CSRF、cookie、Authorization header
- `NEXT_PUBLIC_*` とサーバー専用変数の分離
- WebによるHTTP self-callの有無と原則違反
- Container側がWebからの結果を信頼せず独立認証する構造

---

### 第6章: Containerの処理フロー

<!-- meta: Containerのprocess entryからlisten、route、handler、service、shared package、DB/外部サービス、response/exitまでを追跡する。HTTP request以外のsignal、startup、healthcheck、shutdown、scheduled triggerも入口候補とする。 -->

#### 6.1 起動フロー
1. `package.json` script / `tsx watch` / compiled entryの起点
2. 環境変数の読込
3. shared DB client、外部client、listenerの初期化
4. port bind、ready状態、起動失敗時のexit
5. Docker healthcheck と `/health` の接続

#### 6.2 HTTP処理フロー
| Method | Path | Listener/Router | Handler入口 | Service/logic | DB/外部アクセス | Response |
|--------|------|-----------------|-------------|---------------|----------------|----------|
| ... | ... | ... | ... | ... | ... | ... |

- request parsing / validation
- authn/authz
- transaction境界
- Drizzle query/mutationと結果mapping
- 4xx/5xx区分、error normalization、logging
- response serialization

#### 6.3 長時間処理・WebSocket・Scheduled処理
- WebSocket接続、event、broadcast、fallback pollingの入口
- timer / scheduler / queueを採用している場合の起動元と排他制御
- 採用していない機構を「存在しない」と断定できる根拠

#### 6.4 Health、停止、再起動
- `/health` が確認する内容
- Docker healthcheckのinterval/timeout/retries/start_period
- SIGTERM/SIGINT、接続drain、強制終了
- Preview停止がProductionへ影響しないCompose project/port/network分離

---

### 第7章: DBスキーマとアクセス

<!-- meta: packages/shared/db/schema.tsを起点に全table/column/index/FK/default/nullabilityを列挙する。各propertyについて必要性と業務目的、値をSETする全主要コードと目的、READする全主要コードと目的を示す。Migration SQLだけを根拠にモデル意味を推測しない。 -->

#### 7.1 ER図
- 全table、PK、FK、1:N / N:N、nullable relation
- 業務上削除するrowと物理削除/soft deleteの関係
- Drizzle schemaとSQL migrationの対応

#### 7.2 テーブル一覧
| Table | Drizzle export | 目的 | 主なSET箇所 | 主なREAD箇所 | lifecycle |
|-------|----------------|------|------------|-------------|-----------|
| ... | ... | ... | ... | ... | ... |

#### 7.3 プロパティ別仕様
各columnを次の表形式で記述する。

| Table.property | DB/TS型 | NULL/default/index/FK | 必要性と業務目的 | SETする関数と目的 | READする関数と目的 |
|----------------|---------|-----------------------|------------------|-------------------|-------------------|
| ... | ... | ... | ... | ... | ... |

- `id`、timestamp、status、tenant/user id等も省略せず記述
- index/FK constraintが必要な理由とqueryアクセスパターン
- create/update/default触媒となるServer Action、Container handler、scriptを追跡
- 参照箇所が多い場合は主要用途を分類し、全参照が追えるinventory IDを記録

#### 7.4 Drizzle clientとtransaction
- `packages/shared/db/client.ts`
- server-only利用、connection pool、`DATABASE_URL`
- query/mutationを呼ぶcall graph
- transaction、rollback、retry、idempotency
- Web bundleへ `DATABASE_URL` やclientが露出しないこと

#### 7.5 Schema生成・Migration
- `drizzle.config.ts` のschema/out/driver設定
- `generate` の入口、変更対象、生成SQL、Git管理
- `migrate:dev` / `migrate:preview` / `migrate:production` の入口
- 開発PCからの実行、Docker/OCI内で自動実行しないこと
- migration前後の互換性、production確認フラグ、失敗時のdeploy停止
- rollbackのコード切替とDB schema rollbackが同義ではない点

---

### 第8章: 広く共有されるメモリ内オブジェクト

<!-- meta: 複数関数・component・requestから共有されうるmodule singleton、store、context、React state/ref、cache、config、WebSocket registryを全件候補化する。各propertyについて目的、SET箇所と目的、READ箇所と目的、共有範囲、lifetime、更新通知、再レンダリング影響を記録する。永続化とは区別し、process/serverless/browser tabの寿命を推測しない。 -->

#### 8.1 共有オブジェクト一覧
| Object | 定義箇所 | 種別 | 共有範囲/lifetime | 主なSET | 主なREAD | 更新通知/再レンダリング |
|--------|---------|------|------------------|---------|----------|-------------------------|
| ... | ... | module singleton / state / context / cache / config | ... | ... | ... | ... |

#### 8.2 プロパティ別仕様
| Object.property | 型 | 目的 | SETする関数と目的 | READする関数と目的 | 初期化 | reset/invalidation |
|-----------------|----|------|-------------------|-------------------|--------|--------------------|
| ... | ... | ... | ... | ... | ... | ... |

#### 8.3 実行環境別のメモリ
- Browser: React state/ref/context、tab reload/navigation時の寿命
- Next.js Server: request scope、module cache、Data Cache、`React.cache`
- Container: process lifetime、request-local object、module singleton
- Vercelの関数instanceやOCI processで共有範囲が不定なstate
- WebSocket connection registry等、複数instanceで整合しないstate
- User-specific dataを共有cacheへ置かないこと

#### 8.4 更新から再レンダリングまで
- setter/store mutation/cached promise/revalidationの起点
- subscribe selector/provider通知の経路
- `setState`後のrender対象となるClient Component subtree
- `useActionState` / `router.refresh` / `revalidatePath` / `revalidateTag` の違い
- race、stale closure、concurrent update、cancel、rollback

---

### 第9章: 環境変数と設定

<!-- meta: ルートと各workspaceの.env系、example、Vercel/OCI設定、process.env/読込codeを横断照合する。全変数について定義元、読込順、実行環境、使用箇所、目的、必須性、秘密性、client露出可否、未使用を記す。変数値そのものやsecretは仕様書へ転記しない。 -->

#### 9.1 環境ファイルと読込順
| File | 対象環境 | 読込入口 | 上書き順 | 配布先 | Git管理 |
|------|---------|----------|---------|--------|---------|
| `.env` | 共通 | ... | ... | Web / Container / script | ... |
| `.env.development` | Development | ... | ... | ... | ... |
| `.env.preview` | Preview | ... | ... | ... | ... |
| `.env.production` | Production | ... | ... | ... | ... |
| `.env.deploy` | SSH / Registry等 | ... | ... | デプロイPC | secret |

- `APP_ENV` と `NODE_ENV` を区別し、Previewが `NODE_ENV=production` でも `APP_ENV=preview` である構成を確認する
- Vercel設定、OCI release時のenv注入、ローカルdotenv読込を追跡する
- `.env*` をDocker imageへ含めないこと

#### 9.2 環境変数カタログ
| 変数名 | 定義ファイル | 必須 | 対象環境 | 使用箇所 | 目的 | client露出 | secret性 | 未使用/不足 |
|--------|-------------|------|---------|----------|------|------------|---------|------------|
| `APP_ENV` | ... | ... | ... | ... | ... | No | ... | ... |
| `DATABASE_URL` | ... | ... | ... | ... | ... | No | secret | ... |
| `AUTH_SECRET` | ... | ... | ... | ... | ... | No | secret | ... |
| `NEXT_PUBLIC_*` | ... | ... | ... | ... | ... | Yes | public | ... |
| ... | ... | ... | ... | ... | ... | ... | ... | ... |

#### 9.3 使用箇所別トレース
- Web Server Component / Client Componentでの参照
- Auth.js、Container、shared db client、deploy scriptでの参照
- build-timeとruntimeの区別
- 定義だけあって参照されない値、参照されるがsample/target envに定義がない値
- `DATABASE_URL` とsecretがbrowser bundle、image layer、logへ露出しない確認

---

### 第10章: CI/CD・デプロイ・スクリプト

<!-- meta: Development、Preview、Productionの各stageについて、最初の人間/CI入口から最終ヘルスチェックまでを漏らさず追跡する。package.jsonの全script、scripts/の全ファイル、Dockerfile全stage、全compose、GitHub/Vercel/GitLab Registry/OCI/PostgreSQL、Drizzle generate/migrateの入口と呼出関係を全件確認する。存在しないCI設定を推測で作らない。 -->

#### 10.1 Stage別デプロイ入口
| Stage | 人間/CI入口 | root script | 子script | Build | DB migrate | Artifact | Deploy先 | Verify/Rollback |
|-------|------------|-------------|---------|-------|------------|----------|---------|----------------|
| Development | ... | `npm run dev` | ... | ... | ... | ... | local | ... |
| Preview | ... | ... | ... | ... | ... | image | Vercel / OCI | ... |
| Production | ... | ... | ... | ... | ... | image | Vercel / OCI | ... |

#### 10.2 package.json scripts
| 位置 | Script名 | コマンド | 呼び出される場所 | 呼び出すscript/process | 対象環境 | 副作用 |
|------|---------|---------|----------------|----------------------|---------|--------|
| root / workspace | ... | ... | 人間 / CI / 他script | ... | ... | ... |

- rootと各workspaceの全scriptを列挙する
- scriptの再帰的な親子関係を記述する
- CI、Dockerfile、compose、README、他scriptからのcall siteを探す
- どこからも呼ばれないscriptも「未使用」と明示する

#### 10.3 `scripts/` ディレクトリ
| Script | 入口/呼出元 | 主な関数と処理順 | 読む設定/env | 外部コマンド | 副作用 | 失敗/rollback |
|--------|------------|----------------|--------------|-------------|--------|---------------|
| ... | ... | ... | ... | npm / docker / ssh / scp | ... | ... |

- `dev`、deploy、preview deploy、stop、rollback、image prune等の全ファイル
- SSH stdin実行、SCP、symlink切替、remote scriptの所在を分離して説明
- remote host側scriptがrepositoryから転送されない場合はOCI上の管理責任を記述

#### 10.4 Dockerfile
| Stage | Base | Build arg/env | COPY対象 | Command | 成果物 | imageに含めないもの |
|-------|------|---------------|----------|---------|--------|---------------------|
| dev | ... | ... | ... | ... | ... | `.env*` |
| build | ... | ... | ... | ... | ... | ... |
| prod | ... | ... | ... | ... | ... | ... |

- dev/build/prodの責務とtarget
- `ARM64`、multi-stage build、non-root実行、health endpointの根拠
- `.dockerignore`、`node_modules`、`.env*`、secretのimage混入防止
- bind mount、`tsx watch`、prebuilt immutable imageの使い分け

#### 10.5 Docker Compose
各 `docker-compose.dev.yml`、`docker-compose.preview.yml`、`docker-compose.prod.yml` について記述する。

| Compose | Project名 | Service | Build/Image | Ports/Network | env_file | Volume | Healthcheck | 入口/停止 |
|---------|-----------|---------|--------------|---------------|----------|--------|-------------|----------|
| ... | ... | ... | ... | ... | ... | ... | ... | ... |

- Developmentのbind mount/watchとPreview/Productionのprebuilt image
- PreviewとProductionの同居、port、project、network分離
- `down`とvolume保持、再起動、停止が他環境へ影響しないこと
- release tagのGit SHA由来とimmutability

#### 10.6 Drizzle generate / migrate
1. schema変更から `generate` を起動する人/CI/script入口
2. `drizzle.config.ts` と `schema.ts` の参照
3. SQL migration生成先とcommit
4. target env、dotenv読込、DB URL決定
5. `migrate:dev` / `migrate:preview` / `migrate:production` の入口
6. production確認フラグ
7. deploy pipeline上のmigration位置
8. migration失敗時にimage activation/deployを停止する経路
9. backward-compatible migrationと旧version rollback
10. DB rollbackを別作業として扱う必要性

#### 10.7 外部サービスと責務
| Service | 役割 | Trigger/Input | Output/接続先 | 認証/secret | 障害時挙動 |
|---------|------|---------------|---------------|-------------|-----------|
| GitHub | source / workflow trigger | ... | Vercel / developer | ... | ... |
| Vercel | Web build/deploy | Git push / manual | Web URL | ... | ... |
| GitLab Container Registry | image push/pull | deploy script / OCI | immutable image | ... | ... |
| OCI | Container host | SSH / image pull | Web/backend | ... | health/rollback |
| PostgreSQL | Development/Preview/Production DB | migrate / app query | ... | DATABASE_URL | ... |

#### 10.8 Preview / Production デプロイフロー
各stageを第2章の形式で入口から記述する。

- build → tag → registry push
- SSH / SCP / image pull
- DB migration
- symlink/release切替またはCompose activation
- `/health`検証
- failure時rollback
- previous image pruning
- Vercel Webとのデプロイ順・整合性

---

### 第11章: 既知の制約、原則差分、未確定事項

<!-- meta: 原則と実装の差分、推測では解消できない判断、未検出の入口を明示し、Question Bankと接続する。技術選定の違いを自動的に正規化せず、影響・適用除外・移行計画を記録する。 -->

#### 11.1 既知の技術的制約
- 性能上限、process/instance差、serverless制約
- Preview/Production共有インフラによる制約
- migration・rollback・Web/Container非同期deployの制約

#### 11.2 principlesとの差分
| Rule/対象 | Actual | Difference | 理由 | Impact | Migration/Exception |
|----------|--------|------------|------|--------|---------------------|
| App Router / `src/proxy.ts` / Server Action | ... | ... | ... | ... | ... |
| npm workspaces / strict / Node.js 24 | ... | ... | ... | ... | ... |
| Drizzle / PostgreSQL / postgres.js | ... | ... | ... | ... | ... |
| Vercel / OCI ARM / image immutability | ... | ... | ... | ... | ... |

#### 11.3 未確定事項
- Question Bank の `abandoned` と未回答項目
- なぜ確定できなかったか
- 現時点でコードから確実に言える範囲
- まだ言えない点
- 将来確定するために必要なコード、owner、decision、環境情報

---

## 章立てのカスタマイズ指針

- バックグラウンドジョブやschedulerが独立責務を持つ場合は、`templates/batch-system.md` を補助テンプレートとして参照し、第6章または新章へジョブ一覧、schedule、retry、idempotencyを追加する。
- 外部公開SDKが主目的でない限り、`packages/shared` のみを理由に `templates/library-sdk.md` を主テンプレートにしない。
- 単一Web appまたは単一Containerのみを文書化する場合は、`web-app.md` または `api-service.md` を優先する。
- モノレポの複数サービスへ同時にまたがる横断フロー、共有DB、共通env、共通deployを仕様化する場合に本テンプレートを選ぶ。
- 追加技術ごとに、inventory抽出単位、call graph、環境変数、deploy入口が定義されていることを確認してから章を追加する。

カスタマイズはPhase 1のテンプレート選定後、利用者との対話で確定する。