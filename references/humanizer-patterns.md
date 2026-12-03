# Humanizer Patterns Reference

Adapted from `blader/humanizer` (v4.0.0). Hunt and strip these patterns during every `edit-sentence` pass:

1. **Contrast templates (`not X, but Y`):** Eliminate *"not only X, but also Y"*, *"it's not X, it's Y"*, and unprompted *"rather than"* pivots. State the direct claim.
2. **One-line closers & fragments:** Cut standalone summary lines that merely restate the previous paragraph.
3. **Deep-sounding aphorisms:** Replace *"at its core"*, *"what really matters"*, *"the real question is"*, *"fundamentally"* with concrete facts.
4. **Staged run-ups:** Cut *"Here's the thing"*, *"Let's explore"*, *"It is worth noting"*.
5. **Forced triads:** Avoid defaulting to three-item lists (`A, B, and C`) unless the facts genuinely require three items.
6. **Repeated sentence openings:** Do not start adjacent sentences with the same subject or frame.
7. **Em/en dashes & curly quotes:** Replace `—` and `–` in prose with commas, colons, parentheses, or periods. Keep straight ASCII quotes.
8. **Overused AI vocabulary:** Ban `delve`, `foster`, `leverage`, `robust`, `tapestry`, `testament`, `seamless`, `pivotal`, `multifaceted`, `landscape`, `navigate`, `underscore`, `genuinely`, `importantly`, `crucial`, `intricate`, `vibrant`, `palpable`, `profound`, `resonate`, `elevate`, `embrace`, `transcend`, `unravel`, `ignite`, `grapple`, `weave`, `myriad`, `nuance`, `beacon`, `journey`, `realm`, `enhance`, `align with`, `stands as`, `serves as`.
9. **Shallow `-ing` add-ons:** Rewrite trailing participial clauses (`", highlighting..."`, `", graduating with..."`) as finite-verb clauses or separate sentences.
10. **Bold/heading decoration:** Remove unnecessary bold labels and use sentence case for headings.
