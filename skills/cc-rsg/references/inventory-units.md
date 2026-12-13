# インベントリ単位の定義

Phase 2でインベントリ抽出を行う際の、JavaScript／TypeScript と Node.js の典型単位定義集。

このドキュメントは、対象コードベースから「何を全件列挙すべきか」をメインエージェントが判断するための参照ドキュメントである。Phase 4のインベントリベース検証で「全件カバー」を確認する基準となる。

## 目次

- [共通の考え方](#共通の考え方)
- [JavaScript / TypeScript](#javascript--typescript)
  - [Next.js 固有(App Router / Pages Router)](#nextjs-固有app-router--pages-router)
  - [Expo / React Native 固有](#expo--react-native-固有)
- [TypeScript npm Workspaces モノレポ固有](#typescript-npm-workspaces-モノレポ固有)
- [関連資料とモノレポ](#関連資料とモノレポ)
- [カスタマイズと拡張](#カスタマイズと拡張)
- [抽出時のメインエージェント向け指示要約](#抽出時のメインエージェント向け指示要約)

---

## 共通の考え方

インベントリ単位は以下3階層で考える。

1. **マクロ単位**: モジュール、パッケージ、サービス
2. **ミドル単位**: クラス、関数、エンドポイント、ジョブ
3. **マイクロ単位**: メソッド、フィールド、設定値

仕様書の粒度希望(Phase 0で確定)に応じて、対象とする階層を変える。

- **高レベル概要**: マクロ単位のみ
- **中粒度**: マクロ + ミドル単位
- **詳細**: 全階層

---

## JavaScript / TypeScript

### マクロ単位
- npmパッケージ(`package.json`の`name`)
- ワークスペース（`package.json` の `workspaces`、`pnpm-workspace.yaml`）
- フロントエンド: ページ、ルート(Next.js `app/`, `pages/`)
- バックエンド: モジュール(NestJS)

### ミドル単位
- エクスポートされた関数 / クラス
- Reactコンポーネント、Vueコンポーネント
- Express / Fastify / Hono のルートハンドラ
- NestJS Controller / Service / Module
- バックグラウンドジョブ(BullMQ, Agenda)

### マイクロ単位
- パブリックメソッド
- Zod / Yup / TypeScript型定義
- 環境変数

### 抽出例
```bash
# ESM の公開宣言と CommonJS の公開 API
rg '(^\s*export\b|\b(module\.exports(\.[\w$]+)?|exports\.[\w$]+)\s*=)' -g '*.{js,jsx,ts,tsx,mjs,cjs,mts,cts}'

# Express ルート
grep -rEn "(app|router)\\.(get|post|put|patch|delete)\\(" --include="*.ts" --include="*.js" src/

# Reactコンポーネント(関数コンポーネント)
grep -rEn "^export (default )?function [A-Z]" --include="*.tsx" --include="*.jsx" src/
```

### Next.js 固有(App Router / Pages Router)

Next.js は規約ベース(convention-over-configuration)のフレームワークで、ファイル名そのものがインベントリ単位になる。App Router(13+)と Pages Router で構造が異なるため、両者を区別すること。

#### マクロ単位
- `app/` ディレクトリ(App Router 採用プロジェクト)
- `pages/` ディレクトリ(Pages Router 採用プロジェクト、`pages/api/` は API エンドポイント)
- Route Group(`(group_name)` 形式のディレクトリ、URL に現れない論理グループ)
- Parallel Route(`@slot_name`)、Intercepting Route(`(.)`, `(..)`, `(...)`)

#### ミドル単位(App Router)
- ページ(`app/**/page.tsx` / `page.ts`)
- レイアウト(`app/**/layout.tsx`)
- ローディング UI(`app/**/loading.tsx`)
- エラー境界(`app/**/error.tsx` / `global-error.tsx`)
- Not Found(`app/**/not-found.tsx`)
- API ルート(`app/**/route.ts` — Route Handler)
- Server Action(`'use server'` を含むファイル / 関数)
- Server Component / Client Component の境界(`'use client'` ディレクティブ)
- Middleware(`middleware.ts`(プロジェクトルート))
- インストルメンテーション(`instrumentation.ts`)

#### ミドル単位(Pages Router)
- ページ(`pages/**/*.tsx`)
- API エンドポイント(`pages/api/**/*.ts`)
- `_app.tsx`, `_document.tsx`, `_error.tsx`(特殊ファイル)
- `getStaticProps` / `getStaticPaths` / `getServerSideProps` を含むページ

#### マイクロ単位
- 動的ルートセグメント(`[id]`, `[...slug]`, `[[...slug]]`)
- ルートメタデータ(`generateMetadata`, `metadata` エクスポート)
- 設定ファイル(`next.config.js` / `next.config.mjs`)
- 環境変数(`NEXT_PUBLIC_*` で始まるものはクライアント露出)

#### 抽出例
```bash
# App Router ページ
find app -name "page.tsx" -o -name "page.ts" -o -name "page.jsx" -o -name "page.js" 2>/dev/null

# App Router API ルート
find app -name "route.ts" -o -name "route.js" 2>/dev/null

# Pages Router ページ(_を除く)
find pages -name "*.tsx" -o -name "*.ts" 2>/dev/null | grep -vE "/(_app|_document|_error)\\."

# Pages Router API
find pages/api -type f 2>/dev/null

# Server Action 含有ファイル
grep -rEn "^[\"']use server[\"']" --include="*.ts" --include="*.tsx" .

# Client Component 宣言
grep -rEn "^[\"']use client[\"']" --include="*.ts" --include="*.tsx" app/

# Middleware
ls middleware.ts middleware.js 2>/dev/null
```

#### Next.js 固有の注意
- **App Router と Pages Router の混在**は実プロジェクトで頻発する。両方検出された場合は仕様書で章を分けること
- principles準拠のプロジェクトではPages Routerを標準対象にせず、`pages/`や`pages/api/`が存在する場合は原則差分または未移行箇所として列挙する
- App Routerの認可proxyは`src/proxy.ts`を抽出し、`middleware.ts`が残る場合は移行前後の入口を両方記録する
- Server Action はソースコード上では普通の関数だが、ネットワーク境界を越える。**API エンドポイントとして列挙する**こと
- `'use client'` ディレクティブの有無で実行環境が変わる。セキュリティ・パフォーマンス章で言及対象
- `next.config.js` の `experimental` セクションは将来不安定性の根拠になるため必ず仕様書に明記

---

### Expo / React Native 固有

Expo / React Native は **モバイルアプリ** が出力対象。Web アプリと異なる単位(画面、ナビゲーション、ネイティブモジュール、ビルド構成)が中心になる。テンプレートは `web-app.md` ではなく将来追加予定の `mobile-app.md`(または `web-app.md` をモバイル向けカスタマイズ)を選定すること。

#### マクロ単位
- アプリエントリ(`App.tsx` / `app/_layout.tsx`(Expo Router))
- ナビゲータ階層(Stack / Tab / Drawer の入れ子構造)
- プラットフォーム別ディレクトリ(`android/`, `ios/`、Bare Workflow の場合)

#### ミドル単位
- 画面(Screen)
  - `screens/*.tsx` / `screens/**/*Screen.tsx`(伝統構造)
  - `app/**/*.tsx`(Expo Router 採用、Next.js App Router に類似)
- ナビゲータ定義(`createNativeStackNavigator`, `createBottomTabNavigator`, `createDrawerNavigator`)
- カスタムフック(`hooks/use*.ts`)
- ネイティブモジュール参照(`NativeModules.XXX`, Expo Modules `expo-camera` 等)
- バックグラウンドタスク(`expo-background-fetch`, `expo-task-manager`)
- ストア / 永続化(`AsyncStorage`, `SecureStore`, MMKV, Realm)

#### マイクロ単位
- 画面遷移パラメータの型(`RootStackParamList`)
- パーミッション宣言(`app.json` の `permissions` / `infoPlist` / `androidManifest`)
- 環境変数(`EXPO_PUBLIC_*`、`Constants.expoConfig`)

#### ビルド・配信構成
- `app.json` / `app.config.ts` / `app.config.js`(アプリメタデータ、ビルド設定)
- `eas.json`(EAS Build / Submit 設定、開発 / プレビュー / 本番プロファイル)
- `package.json` の `scripts`(`expo start`, `expo run:ios`, `expo prebuild` 等)
- `metro.config.js`(バンドラ設定)
- `babel.config.js`(プラグイン構成、特に `react-native-reanimated/plugin` 等)

#### 抽出例
```bash
# 画面ファイル(伝統構造)
find . -path ./node_modules -prune -o -name "*Screen.tsx" -print 2>/dev/null

# Expo Router 画面(app/ 配下)
find app -name "*.tsx" -not -name "_*" 2>/dev/null

# ナビゲータ作成
grep -rEn "create(NativeStack|BottomTab|Drawer|Material(Top|Bottom)Tab)Navigator" --include="*.tsx" --include="*.ts" .

# Expo Module 利用
grep -rEn "from ['\"]expo-[a-z-]+['\"]" --include="*.ts" --include="*.tsx" .

# パーミッション宣言(app.json / app.config.*)
grep -nE "(permissions|infoPlist|androidManifest)" app.json app.config.* 2>/dev/null

# EAS ビルドプロファイル
cat eas.json 2>/dev/null | grep -E '"(development|preview|production)"'
```

#### Expo / React Native 固有の注意
- **Managed / Bare Workflow の判別**を最初に行うこと(`android/` `ios/` ディレクトリの有無、または `expo prebuild` の痕跡)。仕様書の構造が大きく変わる
- ネイティブモジュール(`expo-camera`, `expo-location` 等)は **OS 固有のパーミッション** が必要。仕様書のセキュリティ / 運用要件章で必ず言及
- `app.json` の `runtimeVersion` と `eas.json` の `channel` 設定は **OTA(Over-The-Air)アップデート** の挙動を決める。バージョニング章で言及
- **iOS / Android 両プラットフォームで挙動が異なる箇所**(プッシュ通知、バックグラウンド実行、ファイルアクセス)は明示的に章を分けるか節を分けること
- Web 版(`react-native-web`)を出力する設定の有無を確認(出力する場合は Web アプリ章も追加)

---

## TypeScript npm Workspaces モノレポ固有

`templates/typescript-monorepo.md` を選択した場合、workspace単位の列挙だけではなく、Web / Container / DB / deployの境界をまたぐcall chainを独立したinventory項目として追跡する。

### マクロ単位
- ルート`package.json`と各workspaceの`package.json`
- `apps/web`、`apps/container`、`packages/shared`など、`workspaces`で定義された各package
- Development / Preview / Productionごとの実行単位
- Docker service、Vercel project、OCI release、PostgreSQL databaseなどの外部実行環境
- GitHub、Vercel、GitLab Container Registry、OCIなどの外部サービス

### ミドル単位
- Next.jsのURL pathごとの`page.tsx`、layout、loading/error/not-found、Route Handler、Server Action
- Containerのprocess entry、listener、router、route handler、service、`/health`
- package.jsonの各scriptとその呼出元
- `scripts/`配下の各スクリプトとremote host側script
- Dockerfile stage、各Compose service、CI workflow job/step
- Drizzle `schema.ts`、`client.ts`、`drizzle.config.ts`、`migrate.ts`、migration SQL
- Drizzle generate/migrateの入口とdeploy flow内の呼出位置
- module singleton、store、context、cache、WebSocket registryなど、広く共有されるobject
- 入口関数ごとのcall graph。HTTP、Server Action、CLI、signal、timerなど実行起点も含める

### マイクロ単位
- Drizzle tableの各column、index、FK、default、nullable setting
- 共有objectの各property、初期化、reset、mutation
- React state/ref/contextの各値、setter、subscriber、render対象
- `.env`、`.env.development`、`.env.preview`、`.env.production`、`.env.deploy`の各key
- `process.env.*`、`NEXT_PUBLIC_*`、Composeの`environment` / `env_file`、Vercel / OCIへの注入先
- `fetch`、Server Action、WebSocketが発生する行、request/response shape
- `setState`、`useActionState`、`router.refresh`、`revalidatePath`、`revalidateTag`の起点

### 抽出とグループ化の追加規則
1. 入口関数からcaller/calleeをたどり、重要な分岐、状態更新、永続化、外部通信を呼出順に記録する。
2. 関数名やファイル名の類似だけでcall関係を作らず、importとcall siteを根拠にする。
3. Server/Client、Web/Container、Container/DB、開発PC/remote hostなど、実行場所が変わる境界をinventory IDへ記録する。
4. DB columnと共有object propertyは「目的」「SET箇所と目的」「READ箇所と目的」を少なくとも1組以上結び付ける。
5. package scriptと`scripts/`は、呼び出される場所、実行するcommand、対象環境、副作用を記録する。
6. 定義されたenv keyと使用されるenv keyを突合し、未使用・不足・秘密の露出候補を分ける。
7. `page.tsx`はURL pathごとにinventoryを分け、同一componentを複数pathで使う場合もpath固有のprops、layout、認証条件を保持する。

### 抽出例
```bash
# npm workspaces と各package
jq -r '.workspaces[]' package.json
find apps packages -name package.json -print

# Next.js path、Server Action、Client境界
find apps/web/src/app -name page.tsx -o -name layout.tsx -o -name route.ts | sort
rg 'use (server|client)|export async function' apps/web/src/app -g '*.{ts,tsx}'

# Containerの入口候補
rg 'listen\(|\.get\(|\.post\(|/health|SIGTERM|SIGINT' apps/container -g '*.{ts,js,mjs}'

# env定義と参照
rg --files -g '.env*' -g '!**/node_modules/**'
rg 'process\.env\.[A-Z0-9_]+|import\.meta\.env\.[A-Z0-9_]+' apps packages scripts -g '*.{ts,tsx,js,jsx,mjs,cjs}'

# DB propertyと共有状態の候補
rg 'pgTable\(|use(State|Ref|Reducer)\(|createContext\(|createStore\(|singleton|WebSocket' apps packages -g '*.{ts,tsx}'

# scripts、Docker、Compose
rg '"scripts"|"[^\"]+"\s*:' package.json apps/*/package.json packages/*/package.json
rg --files -g 'scripts/**' -g 'Dockerfile*' -g 'docker-compose*.yml'
```

---

## 関連資料とモノレポ

- データモデルの裏付けには、利用中の ORM のスキーマやマイグレーション、永続化コードを参照する。
- ビルド・実行時の動作は、パッケージマニフェストや関連するデプロイ設定を根拠に記述する。
- モノレポでは `package.json` のワークスペース設定や `pnpm-workspace.yaml` から対象パッケージを確認し、対象のサービスやパッケージごとにインベントリを展開する。
- `typescript-monorepo.md`を選んだ場合は、上記のサービス別インベントリに加えて、共有DB、環境変数、scripts、deploy、状態更新を横断するinventoryを保持する。

---

## カスタマイズと拡張

利用者が独自のフレームワーク向けにインベントリ単位を追加したい場合は、このファイルに追記する形で運用する。初版ではUI経由の追加機構は提供しない。

将来的には `references/inventory-units-{custom}.md` のような分割を検討する。

---

## 抽出時のメインエージェント向け指示要約

1. **まず `python3 .cc-rsg/skill/scripts/source-map.py --target <root>` を実行する**。これでエクスポートや設定ファイルなどのソースユニット (SRC-NNNN) が自動抽出され、`.cc-rsg/source-map.json` に保存される。
2. 対象パッケージと採用フレームワークを特定する（`recon-report.md` から）。
3. 該当するフレームワークの規約と、公開 API・実行時の起点を確認する。
4. **source-map.json の units を概念単位にグループ化する**。多対1（複数の SRC → 1 INV）はOK、ただし下記の粒度規定に従う。
5. 結果を `inventory.json` に保存する。スキーマは SKILL.md の Phase 2 を参照。各 inventory_item には対応する複数の SRC-NNNN を `related_source_ids` フィールドで記録すると Phase 4 検証で利用できる。
6. 抽出時に検出されたコメントアウト・廃止予定コード・テストコードはタグ付けして区別する（`"deprecated": true` 等）。

---

## 粒度規定（必須遵守）

### 最低件数

```
inventory.json 最低件数 = max(50, files_scanned // 20)
```

- 例: 1,000 ファイルの Node.js プロジェクト → 最低 50 件
- 例: 5,000 ファイルの大規模 JS プロジェクト → 最低 250 件

`scripts/coverage-check.py` がこの基準で fail を返す。**`source-map.json` の `stats.files_scanned` から自動算出**される。

### macro 単位の禁止

❌ **以下のようなグルーピング型 INV は禁止**:
- `controller_group`「Account 系コントローラ群」 ← Account, Sessions, Twofa など複数を1つにまとめる
- `model_group`「ユーザー系モデル群」 ← User, Group, Member などをまとめる
- `module_group`「Wiki/Document 系」 ← 複数の独立した責務をまとめる

これらは粒度として粗すぎ、保守担当者がどのファイルに修正を入れればよいか判別不能になる。

✅ **正しい粒度**:
- 1 controller class = 1 INV
- 1 model class = 1 INV
- 1 service class = 1 INV
- 1 job class = 1 INV
- 1 エクスポート関数 = 1 INV
- 1 React コンポーネント = 1 INV
- 大規模 controller (300行+) の場合は **action ごとの追加 INV を許可**

`scripts/coverage-check.py` は `type` フィールドに `group` / `module` / `domain` / `category` / `bundle` / `section` を含む INV を「macro 型」と見なし、**全 INV の 20% を超えると fail**。
