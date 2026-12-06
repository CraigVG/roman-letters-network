# Hormisdas L6235 — Thiel 54

The independent review confirmed the complete Latin of Thiel p. 847 and the English translation. Both replacements share one transaction guarded by the post-resolution catalogue fingerprint, four reference/source/translation checks and full before/after SHA-256s. Rehearsal apply and rollback each changed one record; repeats changed zero. A stale source blocked replay.

Reproduce the journal with `python3 -B data/source_maps/import_wave30/6235/prepare.py AUDIT_DIRECTORY INITIAL_DATABASE` against the prior receipt `826d8abcd0d0270aea862a77bf2f0d74b9b45e69`. Use the existing wave 28 apply command with `--packet data/source_maps/import_wave30/6235`, adding `--rollback` for reversal. Reverse this packet before the six conflict resolutions and the original Hormisdas packet when rolling back all of wave 30.

## Publication

Content `a16e3015e936c5bb9097138e47780773f92cf796` passed the Node 22.23.5 build. Both backups matched the prior 32,411-file export. All 32,411 files in each deployed root matched the new export. All 142 post-deployment HTTP comparisons matched the expected pages. [Publication receipt](deployment.json)
