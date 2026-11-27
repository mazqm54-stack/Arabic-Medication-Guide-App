# DISPATCH — Worker M2 (Cloudflare Worker Prescription Prompt Enhancement & Deployment)

**Milestone**: M2 (Cloudflare Worker Prescription Prompt Enhancement & Deployment)
**Working Directory**: c:\Users\PC\Documents\antigravity\fervent-mendel\.agents\teamwork\teamwork_worker_m2_1\
**Original Request**: c:\Users\PC\Documents\antigravity\fervent-mendel\.agents\teamwork\ORIGINAL_REQUEST.md
**Scope Document**: c:\Users\PC\Documents\antigravity\fervent-mendel\.agents\teamwork\orchestrator_1\PROJECT.md
**Spec Miner Report**: c:\Users\PC\Documents\antigravity\fervent-mendel\.agents\teamwork\teamwork_spec_miner_survey_2\handoff.md

## Objectives & Scope Boundaries
Update the existing prescription prompt in the Cloudflare Worker (`worker/src/index.ts`) without creating new endpoints:
1. **Prescription Prompt Rules (`PRESCRIPTION_SYSTEM_PROMPT`)**:
   - Read all legible medicines first with high/medium confidence and copy doctor instructions verbatim.
   - For unclear handwritten medicines: extract visible letters, use confirmed medicines as clinical context to deduce the condition (e.g. infection, hypertension, diabetes, pain).
   - Suggest up to two potential medicines matching visible letters and condition context.
   - Mark suggestions clearly as "possible, not confirmed" with confidence ratings (high / medium / low).
   - Never provide dosages for suggested medicines, and instruct the user to consult a pharmacist.
   - Return "unclear" if no plausible match exists, never presenting guesses as confirmed medicines.
2. **Prescription Schema (`PRESCRIPTION_RESPONSE_SCHEMA`)**:
   - Enhance the item schema to distinguish confirmed medicines from suggested ones:
     - `is_confirmed`: boolean
     - `status`: enum `["confirmed", "suggested", "unclear"]`
     - `visible_letters`: string
     - `suggested_medicines`: array of objects with `{ name_ar, name_en, confidence }`
     - `deduced_condition`: string (overall or per-prescription)
     - `warning_note`: string
     Ensure backward compatibility with all required fields (`line_text_as_written`, `medicine_name_ar`, `medicine_name_en`, `active_ingredient`, `confidence`, `written_instructions`, `short_explanation`).
3. **Tests & Verification**:
   - Run Vitest tests (`npx.cmd vitest run tests/worker.test.ts`, etc.) and ensure all pass. Add or update unit tests to assert the new prompt rules, clinical reasoning, and schema outputs.
   - Update `test-prescription.ps1` so that it can test the prescription functionality cleanly, verifying live endpoint or mock prescription verification with accessible project fixtures.
   - Deploy worker via `npx.cmd wrangler deploy` if network permits (or verify deployment configuration and scripts cleanly).
4. **Write Ownership**:
   - You own `worker/src/index.ts`, `worker/wrangler.toml`, `test-prescription.ps1`, and worker test suites in `tests/`. Do NOT modify `src/` or `flutter_app/`.

## Mandatory Integrity Warning
DO NOT CHEAT. All implementations must be genuine. DO NOT hardcode test results, create dummy/facade implementations, or circumvent the intended task. A teamwork_auditor will independently verify your work. Integrity violations WILL be detected and your work WILL be rejected.

## Completion Criteria
- `worker/src/index.ts` contains the updated prompt and schema implementing all R2 requirements.
- Worker unit and contract tests pass 100%.
- `test-prescription.ps1` verification flow documented.
- Detailed report written to `handoff.md` in your working directory, and notification sent via `send_message`.


## 2026-11-07T17:25:57Z
Received dispatch message:
You are a Backend Worker responsible for Milestone 2: Cloudflare Worker Prescription Prompt Enhancement & Deployment.
Working directory: c:\Users\PC\Documents\antigravity\fervent-mendel\.agents\teamwork\teamwork_worker_m2_1\
Original request path: c:\Users\PC\Documents\antigravity\fervent-mendel\.agents\teamwork\ORIGINAL_REQUEST.md
Scope document: c:\Users\PC\Documents\antigravity\fervent-mendel\.agents\teamwork\orchestrator_1\PROJECT.md
Spec Miner findings: c:\Users\PC\Documents\antigravity\fervent-mendel\.agents\teamwork\teamwork_spec_miner_survey_2\handoff.md
Please read ORIGINAL_REQUEST.md and your DISPATCH.md at c:\Users\PC\Documents\antigravity\fervent-mendel\.agents\teamwork\teamwork_worker_m2_1\DISPATCH.md before starting work.
