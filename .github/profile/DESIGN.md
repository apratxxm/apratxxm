# Profile design rules (blueprint)

Read this before changing the README or `build.py`. The global rules in the owner's design-rules file apply too; this file adds the exact values.

**Order:** name, pitch and links, then the room in the same card (no divider, no signature), Experience, Projects, Flight Path. Proof before decoration.

- **Style:** white line drawings on blueprint blue. Panels are `#0a2766` lit to `#12398f` in the middle, with a faint 16/80 px grid and one thin white edge.
- **Colour only inside screens:** the Branchglance animation, the laptop's Claude Code window, the gold star on the monitor. Everything else is white or `#cdd8f6`.
- **Two line weights:** outlines 2 px white, detail 1 px at 55%. Dimension lines 1 px at 40% with tick ends.
- **Text, desktop:** 44 name and numbers, 26 pitch and company, 20 body, 18 notes. **Phones:** 36, 30, 23, 23, because 420 px panels are shown about 326 px wide; 23 lands at 18. Nothing readable under 18 as seen.
- **Section titles:** line icon, a short rule, the title in wide capitals (20 px, spacing 4).
- **Glow is for three things:** the monitor's star, the HDFC gains, the Branchglance film (kept faint).
- **The room** rests slightly exploded with dotted leader lines and assembles on an 11 s loop. Phones rest assembled and open briefly. Reduced motion shows it assembled. Phones crop it to the lamp, desk, monitor, laptop, shelf and dog.
- **The monitor** leads with GitHub stars (glowing gold star with a small twinkle, bold number); total contributions sit smaller underneath.
- **Experience:** newest first. Each job is name, dates, role, then points with the numbers in bold. HDFC keeps its three gauges; jobs are split by a hairline.
- **Links:** white-filled buttons with an arrow. Work that isn't public says so and has no link.
- **Branchglance is the biggest project.** Three touching images: the heading with version and stars on the right (live SVG), the film row (WebP), a foot (SVG). Desktop film row `branchglance-float.webp` is 840x431: logo, copy (narrow column) and the "View on GitHub" button on the left, the widget film 480 wide on the right with room on every side. Phones: heading, logo and copy (SVG), `branchglance-float-m.webp` 840x684 full width, button in the foot. Frames come from the launch video with background, captions and voice removed and the halo at 30%. Only static text (logo, copy, button) may be baked into the WebP, never version or stars. Rebuild it by hand with `FILM_BG` and `xvid/pack3.py` when the video or card layout changes, and keep `FILM_ROW` / `VIDEO_H_M` in `build.py` equal to the WebP heights.
- **Never:** colour outside screens, dots between words, labels above a heading, a third line weight, a third font.
- **The intro card is seven images, and the Branchglance card three,** so its three buttons can link. They must stay touching in the README: no spaces or line breaks between them.
