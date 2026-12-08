# Skill: Appointment Booking Workflow

**Domain:** HealthCore Appointment Management

**Last Updated:** 2026-12-08

---

## Objective

Guide AI agents through validating patient eligibility, checking clinic capacity and availability, assessing no-show risk, and booking an appointment while respecting HealthCore's operational constraints. This workflow ensures appointments are booked reliably and patients receive appropriate confirmations and reminders.

---

## Inputs

The appointment booking workflow requires:

| Input | Type | Description | Example |
| --- | --- | --- | --- |
| `patient_id` | string | Unique identifier for the patient | `PAT-00142` |
| `requested_date_time` | ISO 8601 datetime | Preferred appointment date and time (UTC) | `2026-12-15T14:00:00Z` |
| `appointment_type` | string | Type of appointment (e.g., consultation, follow-up, procedure) | `consultation` |
| `clinic_location_id` | string | HealthCore clinic location | `LOC-TX-001` (Texas) or `LOC-UK-LDN-001` (London) |
| `insurance_payer` | string (optional) | Insurance company for billing | `BCBS` (Blue Cross Blue Shield) or `NHS` (UK) |
| `patient_notes` | string (optional) | Special requirements or notes from patient | `Prefers afternoon, wheelchair accessible` |

---

## Step-by-Step Instructions

### Step 1: Validate Patient Eligibility

**Goal:** Ensure the patient exists, is active, and has not been marked as ineligible.

**Actions:**
1. Query patient database: `SELECT patient_id, status, last_visit, is_active FROM patients WHERE patient_id = {patient_id}`
2. Check conditions:
   - Patient exists in the system
   - Patient status is `active` (not `inactive`, `deactivated`, or `suspended`)
   - Patient has not exceeded appointment cancellation limits in the past 30 days (if applicable)
3. If valid, proceed to Step 2
4. If invalid, return error with specific reason:
   - `PATIENT_NOT_FOUND`: Patient ID does not exist
   - `PATIENT_INACTIVE`: Patient account is inactive
   - `PATIENT_DELINQUENT`: Patient has unpaid balances (optional check per clinic policy)

**Success Condition:** Patient record retrieved and status is `active`.

---

### Step 2: Check Clinic Capacity & Availability

**Goal:** Verify the clinic is open at the requested time and has appointment slots available.

**Actions:**
1. Query clinic schedule: `SELECT clinic_id, timezone, hours_of_operation FROM clinics WHERE clinic_id = {clinic_location_id}`
2. Validate requested time:
   - Is the clinic open on the requested date? (Check hours of operation and holidays)
   - Is the requested time within operating hours for that clinic?
   - Adjust for clinic's local timezone if necessary
3. Query appointment inventory: `SELECT COUNT(*) as slots_available FROM appointment_slots WHERE clinic_id = {clinic_location_id} AND slot_date_time = {requested_date_time} AND is_available = TRUE`
4. If slots are available, proceed to Step 3
5. If not available:
   - Suggest 3 alternative times within the same week
   - Return available slots to the patient

**Success Condition:** Clinic is open at the requested time and at least one slot is available.

---

### Step 3: Retrieve Patient No-Show Risk Score

**Goal:** Determine whether the patient is at high risk of missing this appointment, allowing for targeted confirmations or reminders.

**Actions:**
1. Calculate or retrieve patient no-show risk:
   - Query: `SELECT no_show_rate FROM patient_analytics WHERE patient_id = {patient_id}`
   - Or calculate on-the-fly:
     - `no_show_rate = (appointments_no_showed / (total_appointments - no_shows)) * 100`
     - Use the past 12 months of appointment history
2. Classification:
   - **Low Risk:** No-show rate < 10% → Standard reminder schedule
   - **Medium Risk:** No-show rate 10–30% → Extra reminder 24 hours before
   - **High Risk:** No-show rate > 30% → Confirmation SMS/call + multiple reminders
3. Store risk classification for use in Step 7
4. Proceed to Step 4 (validation is not blocked by risk; only reminder strategy changes)

**Success Condition:** No-show risk score retrieved and classified.

---

### Step 4: Validate Insurance & Billing

**Goal:** Confirm the patient has active insurance coverage (if required) and the appointment type is billable.

**Actions:**
1. Query patient insurance: `SELECT payer_name, group_number, member_id, coverage_status FROM insurance WHERE patient_id = {patient_id} AND is_primary = TRUE`
2. If insurance is provided in the input:
   - Verify it matches the patient's primary or active plan
   - If mismatch, alert (but do not block; note for billing)
3. Check appointment type:
   - Is this appointment type billable? (Consult, follow-up, etc.)
   - Or is it a check-up covered under a preventive care benefit?
4. If insurance check passes or is not required, proceed to Step 5
5. If insurance is invalid or expired:
   - Log warning for billing team
   - Ask patient to verify/update insurance before appointment
   - Proceed with appointment booking but flag for billing follow-up

**Success Condition:** Insurance coverage confirmed or flagged appropriately.

---

### Step 5: Check Clinician Availability

**Goal:** Ensure a qualified clinician is available to serve the appointment type at the requested time.

**Actions:**
1. Query clinician schedule: `SELECT clinician_id, name, specialties FROM clinicians WHERE clinic_id = {clinic_location_id} AND is_active = TRUE`
2. For each clinician:
   - Check if they offer the requested appointment type (e.g., consultation, procedure)
   - Query their calendar: `SELECT COUNT(*) FROM clinician_appointments WHERE clinician_id = {clinician_id} AND appointment_datetime = {requested_date_time}`
   - Is this clinician available at this time?
3. If a clinician is available, reserve the slot (tentatively)
4. If no clinician is available:
   - Suggest alternative times with available clinicians
   - Inform patient of scheduling constraints

**Success Condition:** At least one qualified clinician is available at the requested time.

---

### Step 6: Book the Appointment

**Goal:** Create the appointment record in the database and generate confirmation details.

**Actions:**
1. Create appointment record:
   ```
   INSERT INTO appointments (
     appointment_id,
     patient_id,
     clinic_id,
     clinician_id,
     appointment_datetime,
     appointment_type,
     status,
     insurance_payer,
     created_at,
     patient_notes
   ) VALUES (
     generate_uuid(),
     {patient_id},
     {clinic_location_id},
     {reserved_clinician_id},
     {requested_date_time},
     {appointment_type},
     'CONFIRMED',
     {insurance_payer},
     NOW(),
     {patient_notes}
   )
   ```
2. Mark the appointment slot as unavailable:
   ```
   UPDATE appointment_slots SET is_available = FALSE WHERE slot_id = {slot_id}
   ```
3. Log the booking action:
   ```
   INSERT INTO appointment_audit (appointment_id, action, timestamp, actor) 
   VALUES ({appointment_id}, 'BOOKED_BY_AGENT', NOW(), 'AI_APPOINTMENT_ASSISTANT')
   ```
4. If booking fails (e.g., slot was just taken), retry steps 2–6 with the next available slot
5. Proceed to Step 7 upon successful booking

**Success Condition:** Appointment record created with status `CONFIRMED` and unique `appointment_id` returned.

---

### Step 7: Queue Notification & Reminders

**Goal:** Ensure the patient receives confirmation and reminders based on their no-show risk profile.

**Actions:**
1. Send immediate confirmation:
   - Channel: Email + SMS (if patient has mobile number on file)
   - Message: "Your appointment is confirmed for {date_time} with {clinician_name} at {clinic_name}. Confirmation #: {appointment_id}"
   - Include: Clinic address, phone number, parking/accessibility notes
2. Queue reminders based on no-show risk:
   - **Low Risk:** Reminder 1 day before appointment (email)
   - **Medium Risk:** Reminder 1 day + 2 hours before appointment (SMS + email)
   - **High Risk:** Reminder 1 day before + 2 hours before + 24 hours before (SMS + email + phone call)
3. Create reminder records:
   ```
   INSERT INTO appointment_reminders (appointment_id, reminder_type, scheduled_datetime, status)
   VALUES ({appointment_id}, 'EMAIL_1_DAY', {reminder_datetime}, 'PENDING')
   ```
4. If patient has opted in to SMS:
   - Queue SMS reminders to their verified phone number
5. If SMS delivery fails:
   - Fall back to email and log the attempt for manual follow-up

**Success Condition:** Confirmation sent and all reminders are queued successfully.

---

### Step 8: Return Confirmation to Patient

**Goal:** Deliver the appointment confirmation details to the patient through the requesting channel (chat, API, SMS, email).

**Actions:**
1. Compile confirmation response:
   ```json
   {
     "status": "SUCCESS",
     "appointment_id": "{appointment_id}",
     "appointment_datetime": "{ISO 8601 datetime}",
     "clinic_name": "{clinic_name}",
     "clinic_address": "{full_address}",
     "clinic_phone": "{phone}",
     "clinician_name": "{clinician_name}",
     "appointment_type": "{appointment_type}",
     "confirmation_message": "Your appointment is confirmed!",
     "next_steps": [
       "You'll receive a reminder 1 day before.",
       "Arrive 15 minutes early to check in.",
       "Bring your insurance card and photo ID."
     ],
     "cancellation_policy": "You can reschedule up to 24 hours before.",
     "support_contact": "{clinic_support_number}"
   }
   ```
2. Deliver confirmation through the channel used to request the appointment
3. Optionally, provide a shareable confirmation link with appointment details
4. Proceed to exit the workflow successfully

**Success Condition:** Confirmation delivered to patient and they acknowledge receipt (or message is queued for delivery).

---

## Expected Outputs

Upon successful completion, the workflow produces:

| Output | Type | Description | Example |
| --- | --- | --- | --- |
| `appointment_id` | string | Unique identifier for the booked appointment | `APT-20261215-001` |
| `appointment_datetime` | ISO 8601 | Confirmed appointment date and time | `2026-12-15T14:00:00Z` |
| `clinic_id` | string | HealthCore clinic location | `LOC-TX-001` |
| `clinician_id` | string | Assigned clinician ID | `CLI-00847` |
| `confirmation_message` | string | Human-readable confirmation for patient | `"Your appointment is confirmed for Dec 15 at 2:00 PM with Dr. Smith at HealthCore Austin."` |
| `reminder_schedule` | array | List of queued reminders with timestamps | `[{type: "EMAIL_1_DAY", datetime: "2026-12-14T14:00:00Z"}, ...]` |
| `status` | string | Final status of the booking | `"CONFIRMED"` |

**On Error:**
| Output | Type | Description |
| --- | --- | --- |
| `status` | string | `"ERROR"` or `"CONFLICT"` |
| `error_code` | string | Machine-readable error (e.g., `PATIENT_NOT_FOUND`, `NO_CAPACITY`) |
| `error_message` | string | Human-readable error explanation |
| `suggested_alternatives` | array (optional) | List of alternative times if the requested time is unavailable |

---

## Explicit & Verifiable Acceptance Criteria

✓ **Criterion 1: Appointment Created with Correct Metadata**
- **Verification:** Query the appointments table and confirm:
  - Appointment exists with the correct `patient_id`, `clinic_id`, `appointment_datetime`
  - Status is `CONFIRMED` (not `PENDING` or `CANCELLED`)
  - `created_at` timestamp is recent (within the last minute)
- **Success Evidence:** `SELECT * FROM appointments WHERE appointment_id = {returned_id}` returns a valid record

✓ **Criterion 2: Patient Receives Confirmation**
- **Verification:** 
  - Email log shows an outbound message to the patient's email address with the appointment details
  - SMS log (if applicable) shows a confirmation SMS sent to their phone number
  - Confirmation includes appointment date, time, clinic name, clinician name, and confirmation ID
- **Success Evidence:** Email or SMS delivery confirmation in the system logs

✓ **Criterion 3: Reminders Are Queued at Correct Intervals**
- **Verification:**
  - Query `appointment_reminders` table: `SELECT * FROM appointment_reminders WHERE appointment_id = {id}`
  - Confirm reminders are scheduled at correct times based on patient's no-show risk:
    - Low risk: 1 reminder at T-1 day
    - Medium risk: 2 reminders at T-1 day and T-2 hours
    - High risk: 3+ reminders at T-24 hours, T-1 day, T-2 hours
  - All reminders have status `PENDING` (not `FAILED`)
- **Success Evidence:** Reminders table has correct number of rows with valid `scheduled_datetime` values

✓ **Criterion 4: Workflow Handles Conflicts & Edge Cases**
- **Verification:**
  - **Double-booking:** If a slot is booked between Step 2 and Step 6, the workflow detects the conflict and either:
    - Retries with the next available slot, OR
    - Returns `CONFLICT` error with alternative times
  - **Patient Inactive:** If patient is deactivated, workflow returns `PATIENT_INACTIVE` and does NOT proceed
  - **Clinic Closed:** If clinic is closed on the requested date, workflow suggests alternatives
  - **No Clinician Available:** If no clinician can serve the appointment type, workflow returns `NO_CAPACITY` and suggests alternatives
  - **Insurance Invalid:** If insurance is expired, workflow logs a warning but proceeds with booking (flag for billing team)
- **Success Evidence:** Workflow either recovers gracefully or returns a specific error code; no silently failed bookings

✓ **Criterion 5: Dry Run with Sample Data Succeeds**
- **Verification:** Execute the workflow with the provided sample input data (see `example-input.json`):
  - Input: Patient PAT-00142, requested time 2026-12-15 at 2:00 PM, Austin clinic
  - Expected output: Appointment created, confirmation sent, reminders queued
  - No errors or warnings in logs
- **Success Evidence:** Workflow completes with status `SUCCESS` and all outputs match the expected schema (see `example-output.json`)

---

## Skill Usage

### How to Invoke This Skill

```python
# Pseudocode for agents
appointment_booking_workflow = load_skill("appointment-booking-workflow")

result = appointment_booking_workflow.execute({
    "patient_id": "PAT-00142",
    "requested_date_time": "2026-12-15T14:00:00Z",
    "appointment_type": "consultation",
    "clinic_location_id": "LOC-TX-001",
    "insurance_payer": "BCBS"
})

if result.status == "SUCCESS":
    print(f"Appointment {result.appointment_id} confirmed!")
    print(f"Confirmation sent to patient")
else:
    print(f"Booking failed: {result.error_message}")
    print(f"Alternatives: {result.suggested_alternatives}")
```

### Composable with Other Skills

This skill can be composed with:
- **Billing Analysis Skill:** Validate insurance and flag denials
- **CME Audit Skill:** Check clinician CME compliance before booking
- **Patient Risk Assessment Skill:** Deep-dive no-show prediction and intervention

---

## Related Documentation

- **Business Context:** [`memory-bank/projectBrief.md`](../../../memory-bank/projectBrief.md) — Appointment assistant vision and HealthCore's operational constraints
- **Tech Stack:** [`memory-bank/techContext.md`](../../../memory-bank/techContext.md) — API patterns and data models
- **Development Rules:** [`.agent/rules/healthcore-monorepo-structure.md`](../../rules/healthcore-monorepo-structure.md) — Where to implement this skill
- **API Design:** See `services/api/routers/appointments.py` (future implementation)

---

**Last Updated:** 2026-12-08  
**Version:** 1.0  
**Status:** Ready for implementation and testing
