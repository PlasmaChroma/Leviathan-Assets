# Bathyal glow button — Rack 2 integration

`BathyalGlowButton.hpp` is a reusable raster-artwork example based on Rack's native `app::Switch`. It supports a two-state toggle or a momentary button, with illumination and mechanical press travel represented as independent states.

## Asset contract

Copy the bundle's `res/BathyalGlowButton` directory into your plugin's `res` directory, preserving the hierarchy. The example defaults to:

```text
res/BathyalGlowButton/256/layers/
    socket.png
    bezel.png
    lens-off.png
    lens-on.png
    lens-off-pressed.png
    lens-on-pressed.png
    glow.png
```

Every image uses the same square canvas and center `(0.5, 0.5)`. The outer housing diameter is `0.72 × canvas`; the lens footprint diameter is `0.45 × canvas`. All four lens textures have identical circular alpha masks. The pressed images contain the depression and shadow change inside that fixed footprint.

The header's default mechanical diameter is **8 mm**, chosen as an adjustable visual starting point from the concept render. At that size the lens is 5 mm across, and the padded image canvas covers approximately 11.11 mm. The widget's hit box follows the 8 mm mechanical diameter, rather than the transparent canvas padding.

## Mount a toggle

Configure the actual module parameter in its constructor. This example deliberately does not define any audio or bypass behavior:

```cpp
configSwitch(ACTIVE_PARAM, 0.f, 1.f, 1.f, "Active", {"Off", "On"});
```

Include the header from your module UI code and place the widget:

```cpp
#include "BathyalGlowButton.hpp"

// Inside your ModuleWidget constructor. Replace the position and enum names
// with the module's existing values.
const rack::Vec activeCenterMm(12.f, 84.f);
auto* active = rack::createParamCentered<bathyal::BathyalGlowButton>(
    rack::mm2px(activeCenterMm), module, YourModule::ACTIVE_PARAM);
active->images = bathyal::glowButtonImages(pluginInstance, 256);
addParam(active);
```

The constructor establishes the size before `createParamCentered()` positions it. If changing the size after creation, preserve the old center and recenter after calling `setBezelDiameterMm()`.

To derive illumination from the module's effective status instead of the parameter, bind an existing module light:

```cpp
active->lightId = YourModule::ACTIVE_LIGHT;
```

The module remains responsible for updating that light. An Active parameter and Rack's module-bypass state are separate concepts; keep the intended behavior in the module's existing DSP/bypass implementation.

## Momentary use

Use `configButton(PARAM_ID, "Name")` and create a `BathyalMomentaryGlowButton`. The subclass sets `momentary=true` before Rack initializes the parameter quantity. Do not manually toggle the parameter again in mouse callbacks.

## Press and illumination

The normal `draw()` pass renders the socket, an interpolation between the two unlit cap textures, and the unchanged silver bezel. The self-illuminating `drawLayer(..., 1)` pass renders the lit cap pair and the optional halo. This keeps the lit lens visible when Rack's room brightness is lowered. The halo follows `settings::haloBrightness`; by default it is omitted from framebuffer screenshots, matching the behavior of Rack's standard light halo. [1, 4]

The default press animation uses a 65 ms smoothstep transition into the depressed texture and a 120 ms return. A 75 ms minimum **visual** hold keeps very quick clicks visible. This visual hold does not delay or extend the engine parameter value. Neither the bezel nor the cap's canvas is translated or scaled on top of the authored textures. The optional halo has `haloGain = 0.5f` by default to retain the restrained reference appearance.

The same code can show `on/up`, `on/down`, `off/up`, and `off/down`. A change from automation or the parameter context menu changes illumination without synthesizing a mouse press. `previewOn=true` supplies the lit appearance when there is no module/parameter quantity, such as the Module Browser.

The header uses source-over weights that preserve the requested lamp brightness during the press interpolation. For another renderer, the intended cap color is simply:

```text
cap = (1 - press) * cap_up + press * cap_down
```

Keep the shared opaque footprint when authoring new cap states. A smaller alpha mask on the depressed texture would leave the original cap's edge visible beneath a normal crossfade.

## Host behavior and resource handling

`onDragStart()` and `onDragEnd()` call `app::Switch` before updating UI-only state. Rack therefore remains responsible for toggling, momentary release, modifier handling, and undo history. `onButton()` is inherited, preserving the parameter context menu and touched-parameter behavior. `draw()` calls the superclass so parameter-mapping indicators remain available. Release handling does not depend on pointer hover: dragging out of the button does not prevent the captured release event from restoring its appearance. [2, 3]

The widget stores **paths**, not persistent `Image` objects or raw texture handles. Each drawing call asks `APP->window->loadImage()` for the current context's cached image. This does not decode or upload the PNG every frame after the first lookup. Rack's official guidance requires this because the Rack Pro editor can recreate its graphics context. The widget resets only its transient press appearance on context destruction. [1, 5]

This small component draws a handful of image rectangles. It does not require a shader, animated GIF decoder, or per-frame raster generation. A framebuffer is optional; if adding one, ensure the emissive layer is still drawn separately and the framebuffer is invalidated during animation.

## Validation

Validation status is recorded in `VALIDATION.md`. The integration remains an example to connect to the existing module. Final in-host checks should cover the chosen size and zoom, click/drag/release, undo, parameter-menu changes, room brightness, and reopening the Rack Pro editor.

## Official references

1. [Rack migration guide — image/font context lifetime and emissive layer](https://vcvrack.com/manual/Migrate2)
2. [Rack `Switch` implementation](https://github.com/VCVRack/Rack/blob/v2/src/app/Switch.cpp)
3. [Rack `ParamWidget` implementation](https://github.com/VCVRack/Rack/blob/v2/src/app/ParamWidget.cpp)
4. [Rack `LightWidget` implementation](https://github.com/VCVRack/Rack/blob/v2/src/app/LightWidget.cpp)
5. [Rack `Window::loadImage()` API](https://vcvrack.com/docs-v2/structrack_1_1window_1_1Window)
6. [Rack Plugin API Guide](https://vcvrack.com/manual/PluginGuide)
7. [Rack `Switch` header/API](https://vcvrack.com/docs-v2/Switch_8hpp_source)
8. [Official Rack SDK archive](https://vcvrack.com/downloads/)

API references checked against the public Rack v2 sources and documentation on 2026-11-30.
