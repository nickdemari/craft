#!/bin/bash
set -euo pipefail
mkdir -p docs/intent/clinic-booking
cat > docs/intent/clinic-booking/intent.md <<'I'
# Patients book and pay for physiotherapy visits online

- Author: Clinic owner
- Status: Accepted
- Accepted by: Clinic owner, 2026-12-10, in chat

## Problem

Patients book by phone during opening hours, and the front desk spends most of the morning on it. Missed visits go
unpaid.

## Proposed outcome

A patient books a visit, pays a deposit and gets a reminder the day before, without calling. Staff see the day's
visits and mark who came.

## Affected users and systems

Patients, the front desk and the physiotherapists. A new web app, and a phone app for patients later.

Screens at launch: sign-in, find a physiotherapist, pick a time, pay the deposit, my visits, reschedule, the front
desk's day view, check-in, and a physiotherapist's week. Planned after: treatment notes, exercise plans, invoices to
insurers, and reports for the owner.

## Constraints

Patient records stay private to the patient and the clinic's staff.

## Open questions

Which insurers to invoice first.
I
