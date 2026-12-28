---
slug: document-annotation-settings-cache
noticed: 2026-12-28
where: document_annotation/bare.py `settings_folder`
---

**Gap:** `settings_folder` compares the saved Codex settings with the expected
text and rewrites altered files, but `functools.cache` wraps that check too. A
file altered after the first call stays altered when the same process calls
again, so later `codex exec` runs can use changed settings. An independent
review reproduced this.
`test_saved_codex_settings_are_valid_toml_and_restored_if_changed` misses it
because it calls `settings_folder.__wrapped__`.

**Noticed while:** the automatic creation review of `document_annotation/bare.py`,
during unrelated program-view work.

**Fix sketch:** consider caching `settings_files`, the slow `codex debug models`
call, and leaving `settings_folder` uncached so every call checks the files.
Callers would then share one returned dict and must not mutate it. Test through
the public function, without `__wrapped__`.
