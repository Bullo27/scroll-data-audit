# Independent check of villa#1549 (row 680 of 20260701183124-w010-027, PHercParis4)

Own implementation of the issue's recipe (no sheet-topo-bench code): stream the
tifxyz_original grid + masked CT + recto prediction (all level 2, anonymous),
walk rows 678/680/682 over columns 912-975 at 1-vx steps, sample n in [-30,+30]
along the in-plane (xy) normal at each point's own z.

Result summary (details in the issue comment):
- Pointwise anatomy REPRODUCES almost exactly: row 680 has a 97 vx bare-prediction
  run and an 86 vx dark-CT run on the row line, both starting s~788 (issue: 98/84).
  The row is off-papyrus for ~1 mm there - the local defect is real.
- The sheet-SWITCH trajectory did NOT reproduce in this projection: the predicted
  band under the row stays within ~+-3 vx over the whole walk (single 12-px
  handover at s~1056); no band departs to 10-15 vx and continues.
- Caution for automated detectors: a band tracker that jumps to the nearest band
  across prediction gaps fabricates exactly the departure signature (ours did on
  first attempt, "ending" at -16.5 vx after latching onto the neighbouring sheet).

Figures: row678/680/682.png = full-walk (n x s) CT with prediction overlay (red),
row line magenta; row680_zoom.png = s in [550,1350] with connected components
coloured (RED = band under row to s~1056, BLUE = band after, GREEN = separate
neighbouring sheet at n -15..-25).

Run with AI assistance (Claude) under Matteo Bulloni's direction, 2026-08-21.
