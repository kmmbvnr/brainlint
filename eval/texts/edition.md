# Publishing the Saturday walking map

The visitor desk hands out a two-sided walking map every Saturday. The
front shows the paths and meeting points. The back lists the walks in
departure order. This guide takes a coordinator from Friday's submissions
to a print file and a web copy. Both copies must describe the same walks.

## Collect the submissions

At noon on Friday, open the board for the coming Saturday. The date in
the board title is the day of the walks. A card represents one departure,
so two departures with the same title need two cards. Keep the number
printed at the top of each card. The desk uses that number to find a walk
when someone phones about a change.

Choose **Download** and save the result as a spreadsheet. The export
includes cancelled walks so that the office can follow up with their
organizers. Keep them in the spreadsheet. They will be excluded when
you select the rows for the public list.

If a guide has submitted an update by email, copy it into the board
and download again. The import uses the spreadsheet, not the live board.
A note on the board alone will not reach either copy of the map.

## Set up the edition

In the map editor choose **New edition**. Use the date in the board title
and select the visitor desk from the list of sites. Leave the language
set to the language used by that desk. This controls day and month names
and the labels that appear beside each meeting point.

The editor starts with last Saturday's map as a background. It keeps
path names, landmarks and the scale bar. Walk numbers sometimes remain
visible in grey until the first import. They are guides for placing new
labels and never appear in a published copy.

Set the edition's overlap allowance before importing. This field requires
a number and has no default. The editor locks it once the first row is
imported. Changing it later means starting a new edition.

Click **Create**. The new edition opens with a blank departure list on the
right. The date and site appear above the map. Check both before continuing.
If the site is wrong, close the edition and start again. Each site has its
own list of meeting points.

## Import and check the list

Choose **Import**, select the spreadsheet and match the columns using the
table below. Leave any other columns unmapped. The editor retains the
original spelling of a walk title, including accents.

| Board column | Map field |
|---|---|
| Card number | Walk ID |
| Start | Departure |
| Walk | Title |
| Place | Meeting point |
| State | Status |

For the public list, select rows with status **Confirmed**. If there are
no confirmed rows, stop and tell the desk coordinator. The desk puts up
a notice instead of distributing an empty map.

The preview now shows every confirmed departure. Read it from top to
bottom. At this point you may see two walks with identical titles.
Resist the urge to merge them. A local history walk often leaves once
before lunch and once afterwards.

Try the following in the practice edition before changing the real list.
Select two rows and give both the same walk ID. The editor still shows
two walks in the preview. Now choose **Check list**. A red banner appears,
and neither row can be sent to print. Undo the change and run the check
again. This exercise shows why the preview alone cannot confirm that
the numbers are distinct.

Back in the real edition, run **Check list** and resolve any duplicate
numbers against the board. When the board itself has a duplicate, ask
the desk coordinator to assign a new number and download the corrected
spreadsheet. Replace the earlier import using **Import → Replace rows**.

## Place the labels

Select a departure to highlight its meeting point. Move its numbered
label until the line from the label to the point can be followed without
crossing another label. The small circle is the meeting point itself.
Dragging the number moves the label and leaves the circle in place.

Two departures can share a meeting point. Use **Stack** on their labels
to keep both numbers visible. If two walks leave the same meeting point
at exactly the same time, place the priority walk first in the stack.
The print desk rejects tied stacks in any other order.

Open **List view** after moving the labels. The list sorts by time, then
by card number. This order applies only to the back of the map. A change
to the stack on the front does not change the list.

## Proof the two sides

Choose **Proof** to see the front and back at print size. Long titles
wrap to a second line. A small yellow dot beside a title indicates a
line break, not an error. If the title runs beyond the bottom margin,
shorten it with the organizer's agreement. Keep the full title in the
board so that staff can still find the original submission.

Before you approve the proof, compare the number of departures on the
back with the count of confirmed rows in the spreadsheet. Each number
on the front should occur once on the back. If you used a stack, check
its numbers individually. One stack can stand for several rows.

Print a draft on ordinary paper. Fold along the dotted line and check
that the desk address remains visible. The dotted line is a proofing aid.
It is removed automatically from both final copies.

## Deliver the files

Approve the proof to unlock **Export**. Create a print PDF and a web PDF
from this edition. The print version includes the trim marks needed by
the printer. The web version has a smaller file size and no trim marks.
The editor puts them in separate folders with the same file name.

Send the print PDF to the print desk. Upload the web PDF to the visitor
page and follow its public link once to confirm that the date is right.
Keep both exports in their original folders until Monday.

A guide may cancel after you have delivered both files. In that case,
change the card's status to **Cancelled** and place a notice on the
visitor page. Replacing the web PDF alone would leave the printed map
out of date. Desk staff must use the late-change procedure before the
next copy is handed out.

## Close the edition

On Monday, record the number of copies left in the rack. Choose **Archive**
to move the edition out of the active list. The board and its spreadsheet
remain available to the office. Archiving does not change the public link.
