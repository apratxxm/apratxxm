# Profile design rules

Read this before changing the README or `build.py`.

**Order:** name, pitch and links, the room, Experience, Projects, Flight Path. Proof before decoration.

- **Text:** name 46, lead lines 30, pitch 24, what you read 20, notes 18 px. **Nothing readable goes under 18.**
- **Contrast:** white on near-black `#06080e`. The quietest grey is `#b9c4d6`.
- **Light and dark mode:** no bare text on the page. Section headings sit inside their panel, so they're always on black.
- **Glow is for three things:** the room, the HDFC gains and the Branchglance screenshot.
- **Colour:** green is headings, "open to", scores and contributions. Gold is the hi-score. A project icon has its own colour; its card doesn't.
- **Links:** a white edge or a pixel arrow. Work that isn't public says so.
- **Branchglance is the biggest project.** Nothing under it may be louder.
- **Space:** 32 px inside big panels, 28 in cards, 24 on phones. One left edge.
- **Phones:** every panel has a 420 px version (`-m.svg`).
- **Never:** dots or "·" between words, labels above a heading, boxes inside a panel, pills, dashed lines, icons that mean nothing, a third font.
- **The intro card is seven images** so its three buttons can link. They must stay touching in the README: no spaces or line breaks between them.
- **The Branchglance animation is its own README's** (`docs/images/widget.svg`), fetched on every build. If it can't be fetched, the still screenshot shows.
