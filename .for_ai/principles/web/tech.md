# Web（Next.js）技術スタック・開発標準

## ルールの解釈と基本姿勢

`web/` 配下の原則におけるルールは以下の区分に従う。

| 区分 | 意味 |
| --- | --- |
| 必須 | 原則としてすべてのプロジェクトで遵守する |
| 条件付き必須 | 対象の機能を実装する場合に遵守する |
| 推奨 | 特別な理由がない限り採用する |
| 個別決定 | プロジェクトごとにユーザーが決定する（対象機能を実装しない場合は決定不要） |
| 実装例 | 実装方法を示す例であり、固有の名称や業務処理を強制しない |

原則で未定義の事項や個別決定項目について、実装に影響する判断が必要な場合は、**開発者が推測で確定せず必ずユーザーに確認する**。

## 採用技術標準

| 項目 | 採用技術 |
| --- | --- |
| フレームワーク | Next.js（v16 基準、新規作成時は最新安定版を推奨） |
| ルーティング | App Router（**Pages Router の採用は禁止**） |
| 言語 / UI | TypeScript / React |
| スタイリング | Tailwind CSS（v4 基準） |
| バンドラー | Turbopack（開発・ビルド共通） |
| デプロイ先 | Vercel |
| 認証・認可 | Auth.js（`next-auth@beta`）/ Credentials Provider / JWT / `proxy.ts` + `authorized()` |
| フォーム・更新 | Server Actions + `useActionState` |
| データ更新・通信 | 定期更新: `setInterval` + `router.refresh()` / 双方向・即時通知: WebSocket |
| ソース配置 | `src/` ディレクトリ配下 |

## パッケージ・ビルド・型安全性規約

- **依存関係とランタイム**: パッケージマネージャーは同一プロジェクト内で混在させず、ロックファイルでバージョンを固定する（モノレポ構成ではルートの npm workspaces に従う）。Node.js は Next.js と Vercel 双方がサポートする期間内のバージョン（モノレポでは 24 LTS 基準、単体でも最低 20.9 以上）を使用する。Next.js のメジャー更新時は破壊的変更・非推奨機能を確認する。
- **Turbopack 標準**: 特別な理由なく Webpack へ切り替えてはならない。

```json
{
  "scripts": {
    "dev": "next dev",
    "build": "next build",
    "start": "next start",
    "lint": "eslint .",
    "typecheck": "tsc --noEmit"
  }
}
```

- **単体初期構築時の参考コマンド**: 単体で初期化する場合も `create-next-app@16`（`--typescript --tailwind --eslint --app --src-dir --turbopack --import-alias "@/*"`）相当の構成とする。
- **TypeScript 品質基準**:
  - 原則 `.ts` / `.tsx` で記述し、`strict` モードを有効にする。
  - 安易な `any` 型を避け、外部から受け取るデータは実行時にも検証する。
  - 型エラーを無視する設定によってビルドを成功させてはならない。

## スタイリング規約（Tailwind CSS）

- コンポーネントのスタイルは原則として Tailwind CSS のユーティリティクラスで定義し、複数箇所で重複するUIパターンは共通コンポーネントへ切り出す。
- グローバルCSSは `src/app/globals.css` に配置してルート `src/app/layout.tsx` から読み込み、デザイントークンやCSS変数などを定義する。

```css
/* src/app/globals.css（Tailwind CSS v4 最小構成） */
@import "tailwindcss";
```

- **個別決定事項**: 具体的なUIデザイン、配色、フォント、UIコンポーネントライブラリの採用有無、およびテストツール・対象範囲はプロジェクトごとに決定する。
