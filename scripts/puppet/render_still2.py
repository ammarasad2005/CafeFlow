#!/usr/bin/env python3
"""Render stills of the SECOND puppet (uploaded Presenter Studio rig).

Loads the uploaded studio HTML in headless chromium, forces transparent
background, applies a preset, waits for the pose to settle, screenshots
the SVG element with omit_background -> RGBA PNG.

Usage: python3 render_still2.py <preset>[:prop] <outfile.png> [crop]
  preset: rest talk explain pointR pointL think shrug deadpan shocked
          celebrate wave facepalm
  prop:   mug | pointer | none   (appended as :mug etc.)
  crop:   chest | waist | full | close   (default chest)
"""
import sys, time, pathlib

HTML = pathlib.Path("/home/z/my-project/upload/gemini-code-1796163011208.html").resolve().as_uri()
OUT = "/tmp/puppet2"

def render(spec, outfile, crop="chest"):
    from playwright.sync_api import sync_playwright
    if ":" in spec:
        preset, prop = spec.split(":")
    else:
        preset, prop = spec, ""
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=["--force-color-profile=srgb"])
        page = b.new_page(viewport={"width": 1100, "height": 1600})
        page.goto(HTML)
        page.wait_for_timeout(400)
        # transparent stage: no checkerboard, no bg rect
        page.evaluate("""() => {
            el("bgSelect").value = "transparent";
            el("bgSelect").dispatchEvent(new Event("change"));
            el("stageBox").style.background = "transparent";
            el("stageBox").style.backgroundImage = "none";
            document.body.style.background = "transparent";
            el("groundShadow").style.display = "none";
        }""")
        page.select_option("#camSelect", crop)
        if prop:
            page.evaluate("""(prop) => {
                const id = prop === "mug" ? "chkMug" : "chkPointer";
                const c = document.getElementById(id);
                c.checked = true; c.dispatchEvent(new Event("change"));
            }""", prop)
        page.evaluate(f"applyPreset({preset!r})")
        page.wait_for_timeout(1400)   # let lerp settle
        outdir = pathlib.Path(OUT); outdir.mkdir(exist_ok=True)
        page.locator("#characterSvg").screenshot(
            path=str(outdir / outfile), omit_background=True, scale="device")
        b.close()
    print(f"{spec} [{crop}] -> {OUT}/{outfile}")

if __name__ == "__main__":
    render(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "chest")
