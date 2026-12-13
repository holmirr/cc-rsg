# Web エラー処理・ロギング規約

モノレポ構成においては、`monorepo/error-handling.md`（予期しないエラーのユーザー単位呼び出し元への伝播・`formatUserErrorMessage` による正規化ログ出力）と併せて本規約を適用する。

## 発生箇所・性質に応じたエラー処理

| エラーの種類 | 処理方法 |
| --- | --- |
| フォーム入力項目エラー | `ActionState.fieldErrors` で対象入力欄の近くに表示 |
| フォーム全体のエラー | `ActionState.message` でフォーム直近に表示 |
| 認証エラー | 詳細を開示しすぎない安全なメッセージ表示またはログイン誘導 |
| 認可エラー | 操作拒否、適切な HTTP ステータス（`401` / `403`）や安全なエラー応答 |
| 外部APIエラー | エラー内容を正規化し、必要に応じて再試行またはフォールバック |
| WebSocket 切断 | ハートビート検知と指数バックオフによる自動再接続 |
| 予期しない描画エラー | パス別 `error.tsx` または `global-error.tsx`（Error Boundary） |

## クライアント非公開情報と制御用例外の区別

- **内部例外の漏洩防止**: Server Actions や Route Handlers で発生した内部例外オブジェクトをそのままクライアントへ返してはならない。以下の情報はユーザー向けレスポンスに絶対に含めない。
  - スタックトレース
  - データベース接続情報（`DATABASE_URL` 等）や SQL エラー詳細
  - APIキー、アクセストークン、内部システムの秘密情報
- **制御用例外の保護**: Next.js の `redirect()` / `notFound()` や Auth.js の `signIn()` が投げるフレームワーク制御用例外は通常のエラー処理と区別し、`catch` 節で握りつぶさない。
- **Error Boundary の適正利用**: ページのレンダリング時に生じた予期しない例外には `error.tsx` / `global-error.tsx` を使用する一方、通常のフォーム入力エラーや想定内の業務エラーを意図的に Error Boundary へ委譲してはならない。

```tsx
// src/app/pathA/error.tsx（予期しない描画エラーのフォールバック例・内部詳細は表示しない）
"use client";

export default function ErrorBoundary({
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <div role="alert" className="space-y-2">
      <p>画面の表示中に問題が発生しました。</p>
      <button type="button" onClick={() => reset()}>
        再試行
      </button>
    </div>
  );
}
```

## ログ記録規約

- サーバー側ログには障害調査に必要なエラー種別、コンテキスト、ユーザー識別子やリクエスト識別子（`digest` 等）を記録し、画面上のエラー表示とサーバー側調査情報を対応付けられるようにする（監視サービスの採用はプロジェクトごとに決定）。
- パスワード、認証トークン、秘密鍵、不要な個人情報をログに出力してはならない。
