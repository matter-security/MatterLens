### Phase: consolidation (session {{session_number}})

Make the profile consistent and complete enough to model from. Do not operate
the testbed except to re-check a single fact that the documents contradict.

1. Read every document in the profile directory.
2. Check each claim: its evidence link exists and supports it, and its
   observed / code / inferred label is right. Fix or downgrade what does not
   hold; resolve contradictions between documents, or state them as open
   questions.
3. Write `summary.md` with three sections, one per focus area (cloud APIs,
   Matter flow, delegation lifecycle). Each is a short list of the key facts,
   each linking to the document and evidence behind it; boundary-explore
   results go with the API or flow they concern (e.g. which roles the
   certificate API accepted, which caller-chosen fields it checked). Add a fourth section, *Not established*, listing the open questions that remain
   (including planned probes that were not done) and what would settle each.
4. Update the journal's open questions and next steps.

End with `phase_done`.
