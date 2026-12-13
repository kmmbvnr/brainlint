# First reading

Treat the supplied reader's stated prior as reliable. Each item stands alone.
Read in order, with no information beyond the last sentence provided. Identify
the first sentence where this reader needs a missing connection, meaning or
premise to pursue the stated goal. A question that opens a topic need not block
reading. Judge what the reader can follow. Avoid supplying unmentioned local
conventions. Ignore other items when deciding. Do not propose an edit yet.

For each ID return a JSON array [line, note]. Use the one-based sentence
number, 0 for no blockage, or -1 for uncertain. Give a short specific reason
in the language of the text. Submit every ID exactly once. Freeze each batch
before viewing the next. Never revise earlier answers after seeing new details.
