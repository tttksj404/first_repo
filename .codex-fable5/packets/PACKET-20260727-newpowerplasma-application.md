# Evidence Packet: New Power Plasma AI/AX Application

- Date: 2026-07-27
- Scope: Rewrite and save the job-specific resume; update the private `tttksj404/recurit` repository.
- User-facing target: `https://ssafy-jobfair.kr/resume-view.php?idx=20137`
- Repository: `/Users/tttksj/recurit`

## Acceptance criteria

- Four self-introduction answers focus on Codex, Claude Code, harness engineering, loop engineering, skills, project-specific automation, and New Power Plasma AX adoption.
- Each answer is within the site's 1,000-character limit.
- The saved resume readback contains the four new answer markers and project markers.
- The GitHub repository is private, the new evidence file exists remotely, and the working tree is clean.
- No personal identifiers, credentials, cookies, sessions, or API keys are added to the repository.

## Evidence

- Local length check: 891, 861, 840, 918 characters for answers 1-4.
- Browser readback: title `뉴파워프라즈마 생성형AI 도입·활용`; all four answer markers true; StockPulse AI, quiz-validator, Strategy Arena, and we-meet markers true.
- Git commit: `e19f91c0023b4724882de8871e1f58490b4de35a`
- Remote readback: `tttksj404/recurit` reports `private=true`; `evidence/ai_harness_and_ax.md` exists at remote SHA `24bfa782aa78c1402b31ad0b3b325c1e3fa17d3f`.
- Secret/PII scan: no actual matches; matches in the policy document are exclusion-list words only.

## Claim boundaries

- Codex and Claude evidence describes the user's local development harness and project practices, not New Power Plasma's existing internal systems.
- Sentinel-30 is recorded as a concept/presentation artifact, not a production voice/RAG service.
- AX items are proposed pilots based on public job/company context and require internal validation after joining.

## Independent audit status

No direct Fable5 auditor tool is callable in this session. A fresh browser readback, GitHub readback, diff check, length check, and secret scan were completed; independent Fable5 PASS/NEEDS_FIX/FAIL remains pending.
