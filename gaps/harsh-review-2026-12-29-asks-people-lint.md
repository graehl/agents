# Private-entry lint: what the 2026-12-29 review left open

Contributing-model: opus-5.6

The other findings of the review of `da70b3def1f2..663fe69a5c94` are fixed or
settled: `commit-msg-lint` stays stricter than the push hook about naming the
co-author trailer in prose.

- **`scripts/people` lint:** a tracked dossier with the same slug as a private
  entry is not itself checked, since the private one replaces it in the index.
  `people --public lint` checks it.
