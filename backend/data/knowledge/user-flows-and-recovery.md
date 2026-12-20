---
title: User Flows, Decision Points, and Error Recovery
source_url: https://www.gov.uk/service-manual/design
retrieval_date: 2026-10-21
content_type: original_educational_summary
metadata_note: Original DesignMate educational summary; flow examples should be validated.
---
# Map the task before the screen

A user flow describes a person’s progress toward a goal through a service. State the user, goal, starting context, and successful outcome before drawing screens. Include the task trigger and any prerequisites such as sign-in, permissions, or information the user must provide.

Represent actions and system responses in order. At a decision point, name the question being decided and show each meaningful outcome. Avoid treating every screen as a separate step if that hides the actual choice or handoff that matters.

# Include alternate paths

Map plausible alternatives such as a person choosing a different item, pausing and returning, changing an answer, declining an optional action, or finding no suitable result. Mark where a branch rejoins the main path and where the person needs a clear route back.

Consider user-initiated exits and interruption: can the person cancel, save progress, revisit details, or understand whether an action has already taken effect? These behaviors often shape trust more than the happy path does.

# Plan for errors and recovery

For each important failure, record what caused it, what the person needs to know, and the next safe action. Examples include invalid input, a full event, lost connectivity, expired sign-in, unavailable content, and a repeated submission. Prevent duplicate or irreversible actions where possible, and explain whether user-entered data was kept.

Recovery should preserve context and offer a clear retry, edit, or alternate route when one exists. Do not blame the person for system failures. Validate error states and the language used in them with the same care as the nominal path.

# Review a flow

Walk through the flow with a keyboard and, where appropriate, assistive technology. Check that every decision has a visible and understandable outcome, the back path does not discard work unexpectedly, and errors have an actionable recovery route. Test important paths with representative users; a diagram by itself does not demonstrate usability.

# How to use this source

This is an original educational summary informed by public service design guidance. The linked GOV.UK Service Manual is a starting point; adapt the flow to the product context and test assumptions with users.
