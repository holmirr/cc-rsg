# Web Server Actions・フォーム規約

## Server Actions の配置と責務

- パス固有の Action は `src/app/<path>/actions.ts`、複数の独立パスで共有する Action は `src/actions/` に配置する。
- ファイル先頭に `"use server";` を記述し、エクスポートするランタイム関数は非同期関数とする。型・定数・汎用ヘルパーは別ファイルへ分離する。
- Server Actions は「入力受取 → 独立した認証・認可 → サーバー側入力検証 → `libs` の業務処理呼び出し → 必要に応じたキャッシュ無効化 → 結果の正規化」を担当する入口とし、複雑な業務ロジックは `libs` に分離する。

### 共通戻り値 `ActionState<T>` 型

フォーム連携用の Server Actions には共通の `ActionState` 型を使用する。処理中状態は `useActionState` の `isPending` で扱うため型に含めない。シリアライズ可能な値のみを返し、内部例外オブジェクトや秘密情報を含めない。

```ts
// src/types/action-state.ts
export type ActionState<T = unknown> =
  | { status: "idle" }
  | { status: "success"; message?: string; data?: T }
  | {
      status: "error";
      message: string;
      fieldErrors?: Record<string, string[]>;
    };
```

```ts
// src/app/pathA/actions.ts（実装例）
"use server";

import { auth } from "@/auth";
import { revalidatePath } from "next/cache";
import type { ActionState } from "@/types/action-state";
import { createItem } from "./libs/mutations";

export async function createItemAction(
  _prevState: ActionState,
  formData: FormData
): Promise<ActionState> {
  try {
    const session = await auth();
    if (!session?.user?.id) {
      return { status: "error", message: "ログインが必要です。" };
    }

    const name = formData.get("name");
    if (typeof name !== "string" || !name.trim()) {
      return {
        status: "error",
        message: "入力内容を確認してください。",
        fieldErrors: { name: ["名前を入力してください。"] },
      };
    }

    await createItem({ userId: session.user.id, name: name.trim() });
    revalidatePath("/pathA");
    return { status: "success", message: "登録が完了しました。" };
  } catch (error) {
    console.error("createItemAction failed", error);
    return { status: "error", message: "登録に失敗しました。" };
  }
}
```

## フォーム実装規約（`useActionState`）

- フォームは Client Components で管理し、原則 React の `useActionState` と `<form action={formAction}>` で送信する。同一送信処理を `onSubmit` や `fetch` 等と重複実装しない。
- `state` や `isPending` と重複する送信結果・ローディング用の `useState` を別途作らない。
- **送信中制御と重複対策**: 送信ボタンに `disabled={isPending}` を設定して連続送信を防ぐ。ネットワーク再送等による重複実行が問題となる処理ではサーバー側でも冪等性・重複防止策を実装する。
- **エラー表示と入力保持**: フィールドエラーは該当入力欄の近く、全体エラーや成功通知はフォーム内・直近に表示する（トースト通知のみのエラー表示は避ける）。`aria-invalid`、`aria-describedby`、`role="alert"` / `role="status"` でアクセシビリティに配慮し、Action完了時の非制御入力リセットを考慮してエラー時に再入力範囲が最小限になるよう値を管理する。
- **入力検証**: クライアント側検証や `required` 属性だけに依存せず、必ず Server Actions 側で検証する（バリデーションライブラリの選定はプロジェクトごとに決定）。

```tsx
// src/app/pathA/components/FormA.tsx（抜粋例）
"use client";

import { useActionState, useState } from "react";
import { createItemAction } from "../actions";
import type { ActionState } from "@/types/action-state";

const initialState: ActionState = { status: "idle" };

export default function FormA() {
  const [state, formAction, isPending] = useActionState(createItemAction, initialState);
  const [name, setName] = useState("");
  const fieldErrors = state.status === "error" ? state.fieldErrors?.name : undefined;

  return (
    <form action={formAction} className="space-y-4">
      <div>
        <label htmlFor="item-name">名前</label>
        <input
          id="item-name"
          name="name"
          value={name}
          onChange={(e) => setName(e.target.value)}
          required
          aria-invalid={Boolean(fieldErrors?.length)}
          aria-describedby={fieldErrors?.length ? "item-name-error" : undefined}
          className="block rounded-md border px-3 py-2"
        />
        {fieldErrors?.map((msg, i) => (
          <p key={i} id="item-name-error" className="text-sm text-red-600">{msg}</p>
        ))}
      </div>
      {state.status === "error" && <p role="alert" className="text-red-600">{state.message}</p>}
      {state.status === "success" && <p role="status" className="text-green-600">{state.message}</p>}
      <button type="submit" disabled={isPending}>
        {isPending ? "送信中..." : "登録"}
      </button>
    </form>
  );
}
```

## ログインフォームと制御用例外の扱い

独自ログイン画面（`src/app/login/{page.tsx,actions.ts,components/LoginForm.tsx}`）でも `useActionState` と `@/auth` の `signIn("credentials", ...)` を使用する。ログイン失敗時はユーザー存在有無や不一致箇所を必要以上に具体的に開示しない。

```ts
// src/app/login/actions.ts
"use server";

import { AuthError } from "next-auth";
import { signIn } from "@/auth";
import type { ActionState } from "@/types/action-state";

export async function loginAction(
  _prevState: ActionState,
  formData: FormData
): Promise<ActionState> {
  try {
    await signIn("credentials", {
      username: formData.get("username"),
      password: formData.get("password"),
      redirectTo: "/dashboard",
    });
  } catch (error) {
    if (error instanceof AuthError) {
      if (error.type === "CredentialsSignin") {
        return { status: "error", message: "認証情報が正しくありません。" };
      }
      console.error("Authentication failed", error.type);
      return { status: "error", message: "ログイン処理に失敗しました。" };
    }
    throw error; // リダイレクト等のフレームワーク制御用例外は必ず再スローする
  }
  return { status: "success" };
}
```

- Next.js の `redirect()` や Auth.js の `signIn()` は内部例外でリダイレクトを制御するため、`catch` 節で握りつぶしてはならない。`redirect()` を直接呼ぶ場合は原則 `try-catch` の外側で実行する。
