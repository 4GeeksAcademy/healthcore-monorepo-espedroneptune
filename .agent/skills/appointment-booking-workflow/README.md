# Appointment Booking Workflow

This skill guides AI agents through validating and booking patient appointments with HealthCore clinics.

## Quick Start

1. **Read the full SKILL.md** for complete workflow steps and acceptance criteria
2. **Review example-input.json** for the required input format
3. **Check example-output.json** to see the expected successful output
4. **Implement** the 8-step booking workflow in your backend or agent service

## Workflow Overview

```
Step 1: Validate Patient → 
Step 2: Check Clinic Capacity → 
Step 3: Get No-Show Risk → 
Step 4: Validate Insurance → 
Step 5: Check Clinician Availability → 
Step 6: Book Appointment → 
Step 7: Queue Reminders → 
Step 8: Return Confirmation
```

## Key Decisions

- **Centralized Workflow:** All steps are in the FastAPI backend, not scattered across services
- **No-Show Risk Aware:** Reminders are adjusted based on patient's no-show history
- **Multi-Country Ready:** Clinic timezone and insurance payer handling for US + UK
- **Graceful Degradation:** Workflow continues even if secondary steps fail (e.g., SMS unavailable; fall back to email)

## Implementation Checklist

- [ ] Database schema: `patients`, `clinics`, `clinicians`, `appointment_slots`, `appointments`, `appointment_reminders`
- [ ] API endpoint: `POST /appointments` with workflow implementation
- [ ] Notification system: Email + SMS handlers
- [ ] Reminder scheduler: Background job or cron to send reminders at scheduled times
- [ ] Error handling: Specific error codes for each failure mode
- [ ] Logging: Audit trail for all appointment actions
- [ ] Testing: Unit tests for each step, integration tests for full workflow

## Related Files

- `SKILL.md` — Complete workflow specification with all 8 steps
- `example-input.json` — Sample input data for testing
- `example-output.json` — Expected success output
- [`../../../memory-bank/projectBrief.md`](../../../memory-bank/projectBrief.md) — Business context and HealthCore's appointment assistant vision
- [`../../rules/healthcore-monorepo-structure.md`](../../rules/healthcore-monorepo-structure.md) — Where to implement this skill (should be in `services/api/routers/appointments.py`)

## Questions?

Refer to the full SKILL.md document for detailed step-by-step instructions and acceptance criteria.
