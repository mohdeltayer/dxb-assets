# Cover kit v1.3, shadow integration (advisor order, 16 Dec 2026)

Branch feature/cover-kit-v1-3 only. SHADOW MODE: nothing here is wired into render-live, slip.yml, serverpost, the
line, Buffer or either Production run. ops/cadence.json is unchanged; the kit's own stations read `cover_kit`, which is
absent, so they are "shadow" and every claim or release fails closed.

- kit/: the v1.3 handoff as delivered (slim copy; report images removed by the advisor), unedited. `sh check.sh`: 94 tests.
- integration/flags.py: worker readback (bootId, configHash, readOK, effective per station) from the executing process.
- integration/authority.py: review ledger on the render server, HMAC-chained with a secret the server keeps for itself.
- integration/claims.py: one claim per story, platform and account, shared by both senders through a git branch (CAS).
- integration/coverhook.py: cover_hook step, two lines fitted before any artwork, per-line feedback for one rewrite.
- integration/gate.py: corrections (3, persistent, per-story quarantine), render reservation, send, Buffer payload.
- integration/test_integration.py: spy renderer and mock Buffer transport (33 tests).
- integration/replay_build.py, deliver_real.py, fontreport.py: reference runs (replay input, real-MP4 hold, Dubai fit).
- .github/workflows/coverkit-shadow.yml: readback and authority facts on dxb-render-1; Dubai fit on a runner.

Rollback: delete the branch. Nothing on main depends on it; unresolved items stay held by the existing checks.
