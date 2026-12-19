---
slug: build-boot-inactive-hook
noticed: 2026-12-19
where: scripts/build-boot _install_hook, tests/test_build_boot.py
---

The installer introduced in aafef2fc reports an existing hook as kept
if it contains the substring `scripts/build-boot`. Even a non-executable
copy or a comment passes that check. A successful check can therefore
leave subsequent commits without automatic boot regeneration.

Report a disabled hook or uncertain integration explicitly. Preserve
foreign hooks and configured shared paths. Test a disabled copy of the
generated hook and a foreign hook that mentions the tool in a comment.

Contributing-model: 6.3-astra
