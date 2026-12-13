# Web（Vercel）デプロイ・環境変数・GitHub連携規約

## Vercel 実行環境の前提と制約

`@repo/web`（Next.js）は Vercel へデプロイすることを前提とし、不要な独自サーバー構成を避ける。サーバーレス実行環境の特性として以下を厳守する。

- Function の実行時間には上限があり、プロセスの継続稼働は保証されない。Next.js サーバー内で `setInterval` を回して永続的なバックグラウンド処理を行ってはならない（ブラウザ側の定期更新とは明確に区別する）。
- メモリ上の状態が複数リクエスト・複数 Function インスタンス間で維持される前提を置かない。
- ファイルシステムを永続ストレージとして扱わず、永続データは DB や外部ストレージへ保存する。

## Web の環境変数管理と公開範囲

- **`NEXT_PUBLIC_` プレフィックス**: ブラウザ側から参照する公開設定にのみ付与する。ビルド時にクライアント成果物へ埋め込まれ値が固定される場合があることを考慮し、Preview・Production それぞれの環境で適切な接続先（`NEXT_PUBLIC_API_BASE_URL` 等）を設定してビルドする。**秘密情報や `DATABASE_URL` に `NEXT_PUBLIC_` を絶対に付けてはならない**。
- **ローカルと Vercel の設定分離**:
  - モノレポ構成では、ローカル開発時は `scripts/dev.mjs` がルートの `.env` + `.env.development` を読み込んで `@repo/web` プロセスへ注入する。Vercel 側には Development / Preview / Production の各 Environment Variables へ共通 `.env` と環境別 `.env.<stage>` をマージした値を登録する（環境識別には `APP_ENV` を使い、`NODE_ENV=preview` は使用しない）。
  - Next.js 単体構成の場合はローカルで `.env.local` を使用し、必要な変数一覧を実値なしで記載した `.env.example` を用意することを推奨する（`AUTH_URL` と `AUTH_TRUST_HOST` は定義しない）。

```env
# .env.example（単体構成時の記載例・秘密情報の実値は記載しない）
AUTH_SECRET=
# DATABASE_URL=
# EXTERNAL_API_URL=
# NEXT_PUBLIC_WEBSOCKET_URL=
```

## モノレポにおける GitHub・Vercel 連携とリリース順序

- **プロジェクト設定**: Vercel には正式なソース管理先である GitHub リポジトリを接続する（GitLab は接続しない）。`Root Directory` を `apps/web` に設定し、npm workspaces で `@repo/shared` を先にビルドしてから `@repo/web` をビルドするコマンド（ルートの `build:web` 相当）を構成する。
- **ブランチ運用**: `main` ブランチを Vercel Production、`preview` ブランチを Vercel Preview の標準対象とする（他作業ブランチの Preview デプロイも可能だが、OCI 側の Preview API が単一共有環境であるため、API との整合確認は原則 `preview` ブランチに揃える）。
- **DBマイグレーションとの順序保証**: GitHub への push だけでは開発PCからの DB マイグレーション完了を保証できないため、以下の標準リリース手順を守る。
  1. 開発PCでコード変更・Drizzle マイグレーション生成と SQL 確認を行い、ローカルコミットする。
  2. `npm run deploy:preview` または `npm run deploy` を実行し、開発PCからの DB マイグレーションと OCI コンテナ更新の成功を確認する。
  3. 対応コミットを GitHub の `preview` または `main` ブランチへ push し、Vercel のビルド・デプロイ後に Web と API の接続を確認する。
  - Vercel Preview デプロイ自体の自動停止や、GitHub Actions による完全自動デプロイは初期仕様の対象外とする（push 時の厳密な順序制御が必要になった段階で追加する）。

## デプロイ前検証とプロジェクト文書化

デプロイ前には以下を独立して実行し、すべて成功することを確認する（Next.js v16 では `next build` が ESLint を自動実行する前提を置かない）。

```bash
npm run lint
npm run typecheck
npm run build
```

第三者が再現できるよう、`README.md` またはプロジェクト固有仕様書に目的、採用技術とバージョン、セットアップ・環境変数、起動・ビルド・デプロイ手順、ディレクトリ構成、認証認可対象、外部連携・定期更新・WebSocket設定、固有の注意事項を記載することを推奨する。
