# 共通エラーハンドリング規約

## 基本方針

アプリケーション全体（`@repo/web` および `@repo/container`）において、「予期しないエラー」と「予期しているエラー」を明確に区別して扱う。過度なエラー管理フレームワークや不必要な抽象化レイヤーは導入せず、標準の `Error` と `console.error()` を基本とする。

## 予期しないエラーの伝播・出力ルール

DB接続障害、外部APIの想定外エラー、プログラム上の例外など、通常フローへ回帰できない「予期しないエラー」については以下を必須とする。

1. **ユーザー単位の呼び出し元まで伝播させる**:
   下位のサービス関数やユーティリティ内で予期しないエラーを握りつぶさず、ユーザー単位を把握している呼び出し元関数（Next.js の Route Handler / Server Action、Node.js コンテナのリクエストハンドラ、ユーザー単位ジョブのエントリポイント等）まで伝播させる。
2. **正規化メッセージの出力と対象処理の終了**:
   ユーザー単位を把握している呼び出し元関数でエラーを捕捉し、**ユーザー識別子**（`userId` 等）と**エラー内容を正規化したメッセージ**を `console.error()` で出力したうえで、対象の処理を終了させる（HTTPリクエストであれば安全なエラーレスポンスを返して終了し、ユーザー単位のバックグラウンド処理であれば当該ユーザー分の処理を打ち切る）。
3. **発生元関数での詳細出力の許容と再スロー義務**:
   エラーが生じた下位の関数でも、原因調査に必要な詳細情報を `console.error()` で出力してよい。ただし、詳細を出力した場合もエラーを握りつぶさず、必ず呼び出し元へ再スロー（`throw error`）する。

## 予期しているエラーの扱い

入力バリデーションエラー、データ未存在時のフォールバック、通常フローに回帰可能な業務エラーなど「予期しているエラー」は、上記伝播・打ち切りルールの対象外とする。発生箇所または適切な層で捕捉し、通常フローへ回帰させる（WebのUI層・ActionStateでの表現については `web/error-handling.md` を参照）。

## エラー正規化ヘルパーと実装パターン

TypeScript / JavaScript では `Error` インスタンス以外の値も `throw` され得るため、`packages/shared/src/utils/error.ts` に軽量なエラー正規化ヘルパーを配置し、`@repo/web` と `@repo/container` で共通利用する。

- **機密情報の除外**: `console.error()` の出力には、パスワード、認証トークン、秘密鍵、DB接続URLなどの機密情報を絶対に含めない。

```ts
// packages/shared/src/utils/error.ts
export function formatUserErrorMessage(
  userId: string,
  error: unknown,
  context?: string
): string {
  const normalized =
    error instanceof Error
      ? `${error.name}: ${error.message}`
      : typeof error === "string"
        ? error
        : JSON.stringify(error);

  const prefix = context ? `[${context}] ` : "";
  return `${prefix}userId=${userId} error=${normalized}`;
}
```

```ts
// 下位関数での詳細ログと再スローの例
async function runCoreProcess(userId: string) {
  try {
    await externalOperation(userId);
  } catch (error) {
    console.error("externalOperation failed:", { userId, error });
    throw error;
  }
}

// ユーザー単位を把握している呼び出し元関数での捕捉・正規化出力・終了の例
import { formatUserErrorMessage } from "@repo/shared";

export async function handleUserTask(userId: string) {
  try {
    await runCoreProcess(userId);
  } catch (error) {
    console.error(formatUserErrorMessage(userId, error, "handleUserTask"));
    return; // APIの場合は安全なエラーレスポンスを返却して終了する
  }
}
```
