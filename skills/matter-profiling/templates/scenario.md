# Scenario: <name>

## Setup

Testbed state before (who has which role, devices present), and the session.

## Steps

Numbered steps, each saying which phone (owner / guest) did what.

## Observed

- **Cloud**: requests and responses that matter, with decoded credentials.
- **Device**: what the virtual device received (AddNOC, CaseAdminSubject, ACL
  writes, CommissioningComplete, CASE sessions: who, which fabric).
- **Apps**: what each app showed.

## State after

Fabrics, NOC chains and ACL of the devices involved; credentials held by each
app. What changed, and what did not.

## Findings

The behavior this scenario establishes, each labelled observed / code /
inferred with evidence. Link into cloud-api.md / chip-sdk.md where updated.

## Open questions
