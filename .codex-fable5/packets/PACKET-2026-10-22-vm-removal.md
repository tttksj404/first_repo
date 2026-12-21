# FABLE5 AUDIT PACKET — authorized VM removal

Status: actual Fable5 audit pending. No direct Fable provider is configured and no Fable invocation is claimed. This packet was prepared under the user's AGENTS.md irreversible-operation audit rule.

User authorization: `claude 가상머신 삭제 해도된다 colima도` after the prior report explicitly named Claude VM 11.3 GiB and Colima 9.0 GiB.

Goal: remove those authorized VM/container stores and Colima cache, stop Colima autostart, preserve other apps, source/personal data and settings. No backup was requested for these now explicitly disposable targets.

Targets:
- `/Users/tttksj/Library/Application Support/Claude/vm_bundles/claudevm.bundle`
- `/Users/tttksj/.colima`
- `/Users/tttksj/Library/Caches/colima`

Evidence root: `/Users/tttksj/Library/Logs/CodexCleanup/vm-removal-20261022-061826`
- `contract.json`, `baseline.json`: exact scope, inode/ownership baseline, protected root identities and SHA-256 fingerprints; no credentials printed or uploaded.
- `pre-delete.json`: both Colima profiles stopped; Claude VM unused; complete lsof scan.
- `actions.jsonl`: Homebrew service stopped; Colima daemons stopped; native `colima delete <profile> --data --force` for card-bench and default returned 0; detached Docker contexts removed and default selected; inode/open-file guards preceded bounded path deletion.
- `self-verification.json`: 23/23 checks passed, full target/quarantine absence, protected identities/config hashes, Docker other-field fingerprint, no target processes/open files, disabled autostart.
- `independent-verification.json` / `.md`: fresh Codex reviewer result, if present; this is not an actual Fable5 invocation.

Observed available space: 2.560 → 22.833 GiB, net +20.273 GiB. Measurements can change with system activity.

A native teardown warning said the card-bench disk was already stopped/failed to unlock. The command then completed container-data deletion with exit 0; final absence of the complete `.colima` tree is the acceptance proof.

Review questions: Is the scope supported by the explicit user authority? Are protected data/settings preserved? Are the native teardown and absence proofs sufficient? Return PASS / NEEDS_FIX / FAIL with any concrete missing evidence. Do not infer a Fable verdict from the Codex checks.

Fresh independent Codex check received: PASS at 2026-10-22T06:22:20.244279+09:00; target absence 3/3, protected root identities 11/11, config hashes 4/4. See `/Users/tttksj/Library/Logs/CodexCleanup/vm-removal-20261022-061826/independent-verification.json`. Actual Fable5 audit remains pending.
