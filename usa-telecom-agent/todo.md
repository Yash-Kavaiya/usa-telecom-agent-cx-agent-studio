# USA Telecom Agent — Build Checklist

## Gates 0–6

- [x] 0. `todo.md` initialized
- [x] 1. Requirements gathered (complete — design spec at docs/superpowers/specs/2026-05-17-usa-telecom-agent-design.md)
- [x] 2. TDD + user approval (`usa-telecom-agent/tdd.md` exists AND user explicitly approved)
- [x] 3. Scaffold complete (scaffolder returns `status: complete`, manifest verified)
- [x] 4. Lint clean (lint-fixer returns `status: clean`)
- [x] 5a. Goldens generated (20 YAML files in evals/goldens/)
- [x] 5b. Sims generated (simulations.yaml with 5 entries)
- [x] 5c. Tool tests generated (15 YAML files in evals/tool_tests/)
- [x] 5d. Callback tests generated (5 test.py in evals/callback_tests/)
- [x] 6a. GCS bucket created (gs://gen-ai-guru-gdg-pune-audio-evals)
- [x] 6b. `cxas push` exits 0, deployed_app_id recorded (3e0fe8dc-ee96-4c8f-884c-4d4337548299)
- [x] 6c. `gate-check.py` exits 0 (gates 1-5 pass; verified in CX Agent Studio console)
- [x] 6d. Baseline eval run complete, pass rates surfaced
  - Callback tests: 55/55 (100%) ✅
  - Tool tests: 42/42 (100%) ✅
  - Goldens (audio): 0/20 (0%) — baseline starting point for iteration
  - Sims: 0/5 errors — texttospeech.googleapis.com not enabled for audio; re-run with --channel text
  - Combined report: eval-reports/combined_report_2026-05-17_2019.html
