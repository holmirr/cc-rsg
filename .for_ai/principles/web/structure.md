# Web ディレクトリ構成・コンポーネント責務分離

## 基本構成とインポート規約

アプリケーションコードは必ず `src/` 配下に配置する（ルート直下への分散は禁止）。利用予定のない空ディレクトリやファイルを機械的に作成する必要はない。

```text
apps/web/（またはプロジェクトルート）
├── public/
├── src/
│   ├── app/
│   │   ├── api/auth/[...nextauth]/route.ts
│   │   ├── login/
│   │   │   ├── page.tsx
│   │   │   ├── actions.ts
│   │   │   └── components/LoginForm.tsx
│   │   ├── pathA/
│   │   │   ├── page.tsx
│   │   │   ├── actions.ts
│   │   │   ├── components/
│   │   │   ├── libs/{queries.ts, mutations.ts}
│   │   │   └── pathB/...
│   │   ├── layout.tsx
│   │   ├── page.tsx
│   │   └── globals.css
│   ├── components/       # 共通UIコンポーネント
│   ├── libs/             # 共通処理・データアクセス・外部API・認証補助
│   ├── actions/          # 複数パスで共有する Server Actions
│   ├── hooks/            # 共通 React Hooks
│   ├── types/            # 共通型定義（action-state.ts, next-auth.d.ts 等）
│   ├── auth.ts           # Auth.js 設定集約
│   └── proxy.ts          # ページ認可 Proxy
├── next.config.ts
└── tsconfig.json
```

- **インポートエイリアス**: `@/*` を `./src/*` に割り当てる。同一ディレクトリ内は相対パス可とし、複数階層をまたぐ参照や共通モジュール参照には `@/` エイリアスを推奨する（モノレポ共有コードは `@repo/shared` から参照する）。

## コロケーション（パス固有）と共通配置の基準

- **パス固有配置（`src/app/<path>/`）**: 特定パスおよびその子パスでのみ使う `actions.ts`、`components/`、`libs/`、`loading.tsx`、`error.tsx` は対象パス配下に置く（例: `/pathA` と `/pathA/pathB` 双方で使うものは `src/app/pathA/`、`/pathA/pathB` 専用のものは `src/app/pathA/pathB/` に配置）。
- **共通配置（`src/*` 直下）**: 互いに独立した複数パスや全体で利用する処理のみ `src/components/`、`src/libs/`、`src/actions/`、`src/hooks/`、`src/types/` に置く。「将来使うかもしれない」という理由だけで早期に共通ディレクトリへ置かない。

## `libs` の責務と依存方向

データベース・外部APIアクセス、データ取得/加工/更新、入力検証、業務ロジック、認証検証・認可判定はページや Action から分離して `libs` に配置する。

```text
パス固有の処理（page.tsx / actions.ts / パス固有 libs）
    ↓
親パスの共通処理
    ↓
プロジェクト全体の共通処理（src/libs 等 / @repo/shared）
```

- 共通ディレクトリから特定パス固有ファイルへの逆参照、循環参照、無関係なパス間の直接依存を作らない。
- Server Components から同一アプリ内の Route Handlers を HTTP 経由で呼び出さず、共通のサーバー側ライブラリ（`libs`）を直接呼び出す。

## Server Components と Client Components の分離

- **Server Components 原則**: コンポーネントは原則 Server Components とし、`page.tsx` と `layout.tsx` は原則 Server Components のまま維持する。DB・外部APIからのデータ取得、初期描画、必要に応じたユーザー情報取得、コンポーネントの組み立てを担当する。ページ全体を安易に Client Components へ変更してはならない。
- **Client Components の対象**: フォーム管理、クリック等のイベント処理、`useState` / `useEffect`、WebSocket接続、`setInterval` 定期処理、ブラウザ固有APIのみに限定し、ファイル先頭に `"use client"` を記述する。

```tsx
// src/app/pathA/page.tsx（Server Component がデータ取得し、フォームのみ Client 化する例）
import { getItems } from "./libs/queries";
import FormA from "./components/FormA";

export default async function Page() {
  const items = await getItems();
  return (
    <main>
      <FormA />
      <ul>
        {items.map((item) => (
          <li key={item.id}>{item.name}</li>
        ))}
      </ul>
    </main>
  );
}
```

- **サーバー専用境界の保護**: DB接続、秘密情報、外部API秘密鍵を扱う処理は Client Components から直接参照してはならない。必要に応じて `server-only` パッケージで誤インポートを防止し、Client Components への props は表示・操作に必要な最小限のデータに絞る。
