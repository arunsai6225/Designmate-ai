---
title: Accessibility Fundamentals, Keyboard Access, Focus, and Semantics
source_url: https://www.w3.org/WAI/fundamentals/accessibility-intro/
retrieval_date: 2026-10-21
content_type: original_educational_summary
metadata_note: Original DesignMate educational summary. Normative requirements are referenced by WCAG criterion, not quoted.
---
# Design for different ways of perceiving and operating

Accessibility is part of the service experience, not a final visual polish pass. Consider people who use keyboards, screen readers, voice control, magnification, captions, switch access, or a combination of tools. Also consider temporary and situational barriers such as glare, noise, injury, low bandwidth, and limited attention.

# Keyboard operation and focus

Every interactive control should be reachable and operable using a keyboard, in a logical sequence. Use native HTML controls where possible; custom widgets need deliberate keyboard behavior and state communication. Make the active focus location visible and do not let sticky or overlaid content hide it.

Avoid keyboard traps. A person should be able to move into and out of dialogs, menus, and other composite widgets using expected conventions. When a modal opens, move focus into it; keep focus within the modal while it is modal; on close, return focus to the initiating control when it still exists.

# Semantic structure and names

Use headings to describe content hierarchy, labels for controls, buttons for actions, and links for navigation. Group related controls and expose required state, errors, and instructions in a programmatically associated way. An icon-only control needs an accessible name that describes its action. Visual grouping should have an equivalent structure in the document.

Do not use visual styling alone to communicate status or error. Pair color with text, an icon, or another perceivable indicator. Ensure dynamic feedback such as validation and completion is announced appropriately without unexpectedly moving focus.

# Contrast, targets, and responsive behavior

Check text and non-text contrast against WCAG criteria. Preserve content and functionality when zoomed and on narrow screens; avoid fixed-width layouts that force horizontal scrolling for ordinary reading. Provide sufficiently large, separated interactive targets and accommodate users who need a more precise or alternate input method.

# How to use this source

This original educational summary points to W3C WAI accessibility introductory material. It is not a conformance determination. For normative requirements, consult the specific WCAG version and success criterion in the WCAG reference document included in this collection.
