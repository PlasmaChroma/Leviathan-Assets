# Validation — VESPER hybrid 0.3

Date: 2026-10-28.

## Revision scope and current status

Revision 0.3 changes the surface materials and label styling. It retains revision 0.2's 36 component positions and sizes, stereo input bindings, display and branding rectangles, and C++ control/animation implementation.

**Current status: the 0.3 surface checks passed.** Direct comparison confirmed that all component records, display/branding geometry, C++ headers and preview behavior source match revision 0.2. The engineering results below were executed for revision 0.2 on 2026-10-27 and are carried forward; they have not been rerun as a new engineering test cycle for this material revision.

## Carried-forward engineering results from 0.2

| Check | Established result |
| --- | --- |
| Rack footprint | 20 HP; 300 × 380 px; 101.6 × 128.693333333 Rack mm |
| Functional inventory | 14 parameters (13 knobs, one button), 12 inputs, three outputs, three lights; 36 components with four screws |
| Control geometry | All logical control circles fit the panel and do not overlap |
| Native control sizes | Existing 46 px Halo, 34 px Eclipse2, 24 px tiny controls/button, 24.5 px port bodies |
| Display rectangle | Top-left (84, 38), size 132 × 66 px |
| Original assets | All 15 copied control/branding files matched their recorded SHA-256 hashes |
| C++ installer | Actual template instantiation passed C++11 syntax checks with Rack SDK headers, real Leviathan widgets, semantic stereo anchors and explicit private-style input bindings; module-present and browser calls compiled |
| Animation model | Executed verification passed with -O2 and with -O3 -ffast-math |
| HTML behavior | All 18 behavior/interaction checks passed in a real headless Chromium browser |
| Responsive behavior | The 390 px mobile view had no horizontal overflow |

The retained model checks covered independent input channels, mean-power aggregation, independently balanced wet outputs, silence, pre-delay queuing and release, continuous direction reversal, reduced motion, stale-publication fade, fixed-capacity pools, finite-value sanitation and publication heartbeat.

The retained browser checks covered stereo geometry, left-only/right-only activity, mean-power aggregation, pre-delay, deterministic replay, settled silence, bounded sustained input, reduced motion, sliders, both Reverse controls, finish selection, panel knob dragging, mobile sizing and an empty browser-error list. `PREVIEW-VALIDATION.json` records that **0.2 behavior baseline**; it is not evidence that the new 0.3 images or labels were loaded or visually reviewed.

These RMS checks operate on energy measurements. They do not test signed audio samples, phase cancellation or the private processor's stereo DSP. The UI combines channel powers, and the integration notes require effective L/R measurements after the host's actual routing.

## Current 0.3 surface checks

| Check | Status |
| --- | --- |
| Preserved geometry and code | Passed: all 36 component records and display/branding rectangles are identical; C++ headers, motion verification source and preview generator are byte-identical |
| Package/export validator | Passed on the rebuilt 0.3 assets, with zero errors and all 15 original component hashes intact |
| Runtime textures | Passed: RGB PNG, exact 300:380 ratio, correct 1×/2×/4× dimensions |
| Changed label SVGs | Passed outlined-path contract; actual NanoSVG parses both at 300 × 380 px, 186 shapes each |
| Native-scale visual review | Passed: normal and enlarged assembled views, label contrast and control clearances checked |
| Surface composition | Passed: continuous curved skin, dominant oval rim, two circuit cutouts and common stereo I/O terrace; no individual control collars or label plaques in the surface |
| Rebuilt HTML preview | Passed nine focused surface checks, including both new material/label loads, finish selection, advancing animation and no page/console/request errors |
| Derived presentation media | Refreshed comparisons and both interactive screenshots; full-panel MP4 and focused GIF each decode at 180 frames, 20 fps, nine seconds |

`SURFACE-PREVIEW-VALIDATION.json` contains the revision 0.3 surface report and source hashes. `PREVIEW-VALIDATION.json` remains the revision 0.2 behavior baseline.

The changed surface does not require repeating the full motion-model, C++ integration or interaction suite while their implementation and geometry remain unchanged. If a final comparison finds a functional change, verify that specific change before carrying its earlier result forward.

## Scope limits

A full target-plugin link and a live Rack or Rack Pro/DAW session were not performed. The available SDK supported header compilation and NanoSVG parsing, but its runtime library was a placeholder. This is a panel/UI handoff; the audio processor is a separate integration concern.

The host must publish actual effective controls and correctly normalized RMS energy, with wet taps taken before dry/wet mixing. The HTML demonstration and any exported movie use explicit synthetic envelopes and contain no reverb DSP or audio output. Standard control previews approximate procedural rings, bloom, hover and shadows; the actual Rack widgets remain authoritative.

Rack/DAW follow-up checks are listed in `INTEGRATION.md`. Display semantics, work limits, threading and quiet-state behavior are documented in `ANIMATION.md`.

## Relevant repeatable commands

Run the package/export check from the extracted bundle directory:

    python scripts/validate_bundle.py

The optional `scripts/verify_svg.cpp` accepts the two runtime SVG paths. Compile it with the real Rack SDK `dep/include` directory, then invoke it at 75 px/in as implemented in the source.

Rebuild the self-contained preview after replacing its embedded assets:

    python scripts/build_preview.py

The carried-forward standalone model check remains available when implementation changes justify it:

    c++ -std=c++11 -O2 -Isrc/vesper scripts/verify_motion.cpp -o /tmp/vesper-verify
    /tmp/vesper-verify

No network requests are made by the generated HTML.
