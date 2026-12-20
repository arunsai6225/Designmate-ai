---
title: Mobile-First and Responsive Design
source_url: https://www.w3.org/WAI/WCAG22/Understanding/reflow.html
retrieval_date: 2026-10-21
content_type: original_educational_summary
metadata_note: Original DesignMate educational summary; WCAG criterion summaries refer to WCAG 2.2.
---
# Begin with content and task priorities

Mobile-first is a prioritization technique: identify the essential content and tasks under tighter space constraints, then progressively adapt the layout for larger viewports. It does not mean that every desktop feature must be hidden on mobile or that a single narrow screen represents every mobile context.

Establish responsive behavior from content needs rather than from one device list. Use flexible layout, readable line lengths, appropriately sized controls, and images or media that adapt to their container. Keep the page hierarchy and task labels consistent when layout changes.

# Preserve function across viewport and input changes

Test narrow and wide layouts, orientation changes, zoom, text enlargement, keyboard operation, and touch interaction. Menus and dialogs should remain operable and their focus should remain visible. Do not rely on hover as the only way to reveal important actions.

Reflow content so users can read and operate it without unnecessary two-dimensional scrolling at the viewport conditions described by the applicable WCAG criterion. Some content, such as a data table or map, may require two-dimensional layout; evaluate the criterion's scope and exceptions instead of applying a blanket rule.

# Performance and context

Prioritize the content needed for the current task. Avoid sending oversized media to constrained connections when a responsive source or lower-cost alternative is available. Make loading, offline, and retry states understandable; responsive design includes the conditions under which the interface is used, not just its pixel dimensions.

# Normative reference

WCAG 2.2 Success Criterion **1.4.10 Reflow — Level AA** addresses presentation without loss of information or functionality and without requiring scrolling in two dimensions for the specified viewport conditions, except for content that requires two-dimensional layout for usage or meaning. This is a summary, not normative wording; consult the official criterion at https://www.w3.org/TR/WCAG22/#reflow.

# How to use this source

This is an original educational summary. The linked W3C Understanding Reflow page provides guidance for interpreting the WCAG 2.2 criterion. A responsive visual check alone does not establish WCAG conformance.
