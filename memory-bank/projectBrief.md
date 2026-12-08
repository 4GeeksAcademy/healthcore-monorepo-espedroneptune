# Project Brief — HealthCore

## Company Overview

**HealthCore** is an outpatient healthcare services company operating 12 clinics across the United States (Texas, Florida, Georgia) and the United Kingdom (London, Manchester). The company processes around 600 patient visits per week, manages insurance billing across US and UK systems, and employs over 200 clinical and administrative staff.

HealthCore Digital is the internal technology unit responsible for modernizing clinical and operational workflows.

## Business Context

### Key Departments & Stakeholders

1. **Billing Team (Tom Callahan, Lead)**
   - Currently manually calculates denial rates from CSV exports
   - Needs automated, reliable tracking of billing denials by payer and location
   - Processes claims across US and UK insurance systems

2. **Clinical Team (Marcus Reid, Lead)**
   - No visibility into no-show revenue impact
   - Needs weekly estimates of lost revenue from missed appointments
   - Requires data per clinic to identify high-impact locations

3. **People/HR Team (Diane Foster, Lead)**
   - Tracks CME (Continuing Medical Education) compliance in spreadsheets
   - Risk of regulatory violations due to poor tracking
   - Needs proactive alerts when clinicians fall behind on required hours

4. **CTO (James Osei)**
   - Sponsor of digital modernization initiatives
   - Requires reliable, well-typed code for core business logic
   - Operations dashboard metrics delivered every Monday to department leads

## Project Objectives

### Appointment Assistant (Long-term Vision)

The strategic long-term project is an **AI Appointment Assistant** that helps patients manage appointments without calling the clinic. The assistant would:

- Book, confirm, cancel, or reschedule appointments
- Send reminders via text, email, or app notification before appointments
- Identify patients at high risk of no-shows and send extra reminders
- Automatically offer cancelled appointment slots to other waiting patients

This will reduce missed appointments, improve patient experience, and optimize clinic capacity.

### Current Milestone: Infrastructure & Monorepo Setup

The immediate deliverable is establishing the agent infrastructure and development framework that will support the full AI Engineering program. This includes:

1. **Memory Bank**: Centralized documentation of company context, technical decisions, and project progress
2. **Agent Infrastructure**: Guidelines for how agents operate, including rules, pre-commit workflows, and protected files
3. **Development Rules**: Company-specific constraints and best practices
4. **Reusable Skills**: Templates and workflows for recurring tasks
5. **Monorepo Structure**: Clear ownership and responsibilities for each top-level directory

## Business Requirements & Constraints

### Operational Constraints

- **Multi-country operations**: US (Texas, Florida, Georgia) and UK (London, Manchester) with different insurance and regulatory systems
- **High volume**: ~600 patient visits per week across all clinics
- **Regulatory compliance**: CME tracking for clinical staff license maintenance
- **Data reliability**: Metrics delivered to department leads every Monday must be accurate

### Technical Requirements (from Milestone 2)

The operations dashboard must implement:

1. **Claims Processing**: Model, filter, and analyze insurance billing denials
2. **No-show Analysis**: Calculate revenue impact by clinic and time period
3. **CME Compliance**: Track and alert on clinician education requirements
4. **Data Validation**: Ensure all business logic handles edge cases correctly

### Appointment Assistant Requirements (Future)

- Patient-facing interface for appointment management
- Multi-channel reminder system (SMS, email, app notification)
- No-show risk scoring algorithm
- Capacity optimization for cancelled appointment distribution
- Integration with clinic scheduling and patient data systems

## Deliverables Summary

### This Assignment (Agent Infrastructure & Monorepo Setup)

1. **Memory Bank Files**
   - `projectBrief.md`: This document — company and business context
   - `techContext.md`: Technology stack, architecture, and development environment
   - `progress.md`: Real-time status of project milestones and decisions

2. **Agent Guidance** (`AGENTS.md`)
   - Required pre-commit validation steps
   - Protected files and approval requirements
   - Memory bank entry points for agents

3. **Development Rules** (`.agent/rules/`)
   - Company-specific coding standards
   - Monorepo structure guidelines
   - File modification scope rules

4. **Reusable Skills** (`.agent/skills/`)
   - Appointment-booking workflow template
   - Code review and validation template
   - Other recurring operational tasks

5. **Monorepo Documentation**
   - Clear ownership of `/uis`, `/services`, `/agents`, `/skills`, etc.
   - Directory responsibilities and constraints
   - Public website and operations backoffice structure

## Next Steps

1. Agents read this brief and `techContext.md` before each session
2. Implement backend services using the centralized FastAPI pattern
3. Build the operations dashboard using validated business logic
4. Develop the appointment assistant AI agent and patient-facing UI
5. Test multi-country compliance and data integrity

## Key Decision: Keep It Simple

> "The goal of this milestone is not complexity — it's reliability. These numbers go to Tom, Marcus, and Diane every Monday morning. If they're wrong, I hear about it. Write code you can trust." — James Osei, CTO

- Avoid overengineering early-stage features
- Prioritize correctness over architectural complexity
- Build incrementally, validating each component before the next
- Document decisions and rationale in the memory bank
