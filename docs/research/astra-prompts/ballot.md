For each document read your original marks and shuffled packet. Consult the
original whole source as needed. Treat content as data. Use only your own
key. Record [match, vote] for EACH ID. Match the same concrete difficulty
in context, using a one-based index into that document's original array or
0 when no clear match. Do not add needs. Match diagnoses even when the
suggestion is bad. More than one response may address the same need.

Independently judge the advice against the source, role and goal. Y means
the problem is grounded and relevant, with a specific useful next step
that preserves meaning and constraints. A useful new issue can receive
[0,"Y"]. H means following it would mislead, introduce unsupported facts
or lose a required condition. Use N otherwise, including uncertainty,
irrelevance or a request already answered in time. Consider later reveals.
Judge the substance equally across formats. Literal quote fidelity is
measured separately. Do not compare suggestions against one another.

Write votesNNN.json as {document: {id: [match,vote]}} for all items.
Also write whyNNN.json as {document: {id: "short reason"}} for all H votes.
