#!/usr/bin/env python3
"""Generate captions.ass — global timeline identical to original video times.
Strip is baked by ffmpeg drawbox; ASS provides white text + top-left screen labels."""
OUT = "/tmp/walk/captions.ass"

HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: 1280
PlayResY: 720
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,DejaVu Sans,27,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,1,0,0,0,100,100,0,0,1,0,0,2,90,90,10,1
Style: Label,DejaVu Sans,23,&H40FFFFFF,&H40FFFFFF,&H00000000,&H00000000,1,0,0,0,100,100,1,0,1,0,0,7,48,10,14,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

def ts(t):
    h = int(t // 3600); m = int((t % 3600) // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"

# (start, end, text) — absolute video times
CAPS = [
    (3.82, 9.2, "CafeFlow helps students decide what to order before they reach the café counter."),
    (9.2, 14.13, "In our field work we saw decision latency co-occurring with register congestion."),
    (14.62, 19.5, "Students were still choosing while the line waited."),
    (19.5, 24.36, "From the evidence we derived five requirements — three of them mattered most."),
    (25.01, 33.13, "Decide before the counter — reach a clear order-ready state — and do it with confidence."),
    (33.59, 37.11, "A fifth requirement — judging whether the visit is worth the wait — remained unsupported."),
    (38.54, 43.5, "Moving on to D5 — we tested our prototype using both expert evaluation and user testing."),
    (43.5, 47.57, "We involved eight real participants."),
    (48.15, 54.22, "Six of our classmates and two café customers. Now let's look at what worked well."),
    (54.88, 60.0, "Almost everyone could build an order card and reach the Done screen."),
    (60.0, 65.20, "Median time to order-ready was under 25 seconds."),
    (65.80, 70.5, "Average confidence was 4.1 out of five."),
    (70.5, 74.67, "Now — what did not work."),
    (75.76, 82.41, "First — the order-card bar at the bottom wasn't very noticeable."),
    (83.04, 87.5, "Three participants actually paused and asked what that bar was."),
    (87.5, 91.81, "Second — unavailable items."),
    (92.28, 97.0, "They were displayed alongside available ones, which created confusion."),
    (97.0, 102.0, "And finally — every single participant failed the task…"),
    (102.43, 107.2, "…the task of judging wait time — because the prototype had no wait or queue signal at all."),
    (107.2, 111.58, "These three findings became the direct backlog for D6."),
    (112.50, 118.0, "Here is exactly what we changed."),
    (118.0, 123.18, "First — the order-card bar."),
    (124.31, 130.0, "We gave it a persistent label that always says \"Your order card\" plus the item count."),
    (130.0, 134.48, "Stronger visual weight — plus a short entrance animation."),
    (135.06, 140.92, "So it is noticed the moment the first item is added. Second — unavailable items."),
    (141.95, 146.2, "They no longer sit mixed inside the main menu sections."),
    (146.2, 150.33, "They now collect at the bottom under a clear heading: \"Currently unavailable\"."),
    (151.38, 155.79, "The available items stay clean and scannable. Third — language."),
    (156.67, 163.01, "We removed every remaining payment-sounding phrase and the claim that implied a filter existed."),
    (163.69, 168.0, "The final screen now simply says: \"Show this list at the counter.\""),
    (169.02, 175.01, "We deliberately did not add a wait-time signal."),
    (175.71, 181.05, "Our D3 risk register had flagged herding risk — and D5 confirmed the feature was missing."),
    (182.0, 190.66, "Rather than invent a weak estimate, we scoped Requirement 5 out of this version — documented honestly."),
    # ---- walkthrough of the real product ----
    (191.2, 196.8, "So — here is the final working version."),
    (196.8, 202.17, "From the entry screen the message is now clean — decide before the counter, no payment in the app."),
    (203.0, 207.5, "On the board, available items are immediate."),
    (207.5, 213.62, "Unavailable items are grouped separately at the bottom — they no longer interrupt scanning."),
    (215.47, 222.0, "As soon as I add the first item — the order-card bar appears."),
    (222.52, 228.14, "With a clear label and a short animation. The total stays visible."),
    (228.79, 233.8, "I can open My Card — review or remove an item, then confirm."),
    (233.8, 237.4, "The final screen no longer says \"Card ready\"."),
    (237.9, 243.3, "It simply tells the user: \"Show this list at the counter.\""),
    (243.3, 248.9, "That is the complete core flow after the D6 iteration."),
    # ---- close ----
    (250.22, 259.42, "We still have limitations — a small sample, no dietary or screen-reader participants, and no real-time board feed yet."),
    (260.17, 266.0, "But the changes we shipped are directly traceable to what our participants and our own expert evaluation showed us."),
    (266.0, 268.3, "Thank you."),
]

LABELS = [
    (189.8, 203.6, "Entry — decide before the counter"),
    (204.3, 227.6, "Today's board"),
    (228.3, 234.6, "My card"),
    (235.6, 249.0, "Order card — show this list at the counter"),
]

lines = [HEADER]
for a, b, txt in CAPS:
    lines.append(f"Dialogue: 0,{ts(a)},{ts(b)},Cap,,0,0,0,,{txt}\n")
for a, b, txt in LABELS:
    lines.append(f"Dialogue: 1,{ts(a)},{ts(b)},Label,,0,0,0,,{txt}\n")

with open(OUT, "w") as f:
    f.writelines(lines)
print(f"wrote {OUT} with {len(CAPS)} captions + {len(LABELS)} labels")
