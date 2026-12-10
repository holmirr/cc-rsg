# Execution Host Adapters

cc-rsg の本文は実行ホストの固有ツール名ではなく、次の能力名を使います。実行ホストは自分が提供するツールへ対応付けてください。サブエージェントを開始できるだけではなく、独立コンテキストと完了結果の受け取りが必要です。

## Capability Contract

| cc-rsg capability | Required behavior |
|---|---|
| `agent.delegate` | Start one agent with a dedicated prompt and independent context |
| `agent.delegate_many` | Start independent chapter jobs within the host's concurrency limit |
| `user.ask` | Ask one question and receive a selected option or free-form answer |
| `workspace.read` | Read a file or selected line range |
| `workspace.search` | Search file names and file contents |
| `workspace.write` | Create or edit files |
| `process.run` | Run local scripts and commands |
| `web.fetch` | Fetch external documentation when the host permits it |

## Host Mapping

| Host | Delegation | Question interaction | Chapter-agent definition |
|---|---|---|---|
| Claude Code | `Agent` (`Task` is retained as an older alias) | `AskUserQuestion` or equivalent chat question | Markdown agent under the host's agent discovery path |
| GitHub Copilot / VS Code | Subagent invocation, including custom-agent delegation | Ask-question UI when available; otherwise a normal chat question | `.github/agents/<name>.agent.md` or another supported custom-agent location |
| GitHub Copilot CLI / app | Fleet or direct subagent delegation | Normal interactive question flow | Supported custom-agent profile |
| Codex | Spawn or delegate a subagent | Normal interactive question flow | `.codex/agents/<name>.toml` |
| Google Antigravity | `invoke_subagent` / dynamic-workflow orchestration | Normal interactive question flow | Host-discovered custom subagent Markdown or transient `define_subagent` |
| Other hosts | Equivalent isolated-agent launcher | Equivalent interactive question capability | Convert `agents/chapter-investigator.md` to the host's schema |

Tool names and configuration locations can change between host versions. The host should use its installed documentation or tool metadata when this table differs from the running environment.

## Adapter Rules

1. Keep the chapter prompt and result contract from `subagent-prompt.md` unchanged.
2. Give every delegated chapter agent an independent context. A queue of tasks in the main agent is not equivalent delegation.
3. Map the source agent's `Read`, `Write`, `Edit`, `Bash`, `Glob`, `Grep`, and web capabilities to host-supported equivalents.
4. Launch all independent chapter jobs as one delegation batch when the host supports batching. Otherwise launch them without serially waiting when the host permits concurrency.
5. If no independent delegation capability exists, run the chapters sequentially in the main agent and record that fallback in `state.json`.
6. If the host cannot start a custom `chapter-investigator`, delegate to its general-purpose independent agent with the full prompt from `subagent-prompt.md`.
7. If `user.ask` is unavailable, ask in chat with the same choices and record the user's actual answer. Do not mark a phase complete without an actual user response where the workflow requires it.

## Result Contract

A delegated chapter job must:

- write the chapter directly to the specified `drafts/<file_name>` path;
- return the path, concise findings, detailed questions, and blocked sections;
- avoid returning the full chapter body unless mode A explicitly requests it;
- preserve the machine-readable markers and file naming rules from this skill.
