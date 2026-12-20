---
title: Form Design, Validation, Feedback, and Error Prevention
source_url: https://www.w3.org/WAI/tutorials/forms/
retrieval_date: 2026-10-21
content_type: original_educational_summary
metadata_note: Original DesignMate educational summary; consult WCAG for normative conformance requirements.
---
# Make the task and inputs clear

Explain what the form is for and what information is needed before a person starts. Give each input a persistent visible label and useful instructions. Mark required and optional fields in a consistent way. Do not use placeholder text as the only label because it disappears during entry and may be difficult to perceive.

Choose input types and controls that suit the information and work with assistive technology. Group related controls, such as a set of delivery choices, with an appropriate visible legend and programmatic grouping. Explain format requirements before an error occurs.

# Prevent avoidable errors

Use sensible defaults only when they are safe and do not make an unverified assumption about the person. Constrain input where doing so is understandable and helpful. Preserve entered values if validation fails. For high-impact actions, provide a chance to review, confirm, or correct details where appropriate to the task.

# Give actionable feedback

Identify an invalid field in text, explain what needs attention, and provide a correction hint when it is known. Associate the message with its field so assistive technology can discover it. A form-level summary can help people locate multiple issues; link summary items to the corresponding controls when possible.

After submission, communicate progress, success, or failure. Avoid silently clearing the form or implying success when the server rejected the request. For asynchronous operations, prevent accidental duplicate submission and explain whether the action completed.

# Validate at the right time

Use inline validation when it helps without interrupting entry; avoid announcing an error before a person has had a reasonable chance to enter a value. Validate again on submission because client-side validation cannot replace server-side validation. Provide clear recovery when a network or service failure prevents submission.

# How to use this source

This is an original educational summary. The linked W3C WAI Forms Tutorial provides implementation guidance. WCAG 2.2 includes relevant criteria such as 3.3.1 Error Identification (A), 3.3.2 Labels or Instructions (A), and 3.3.3 Error Suggestion (AA); consult the normative WCAG source for applicability.
