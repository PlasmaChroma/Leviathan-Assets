#pragma once

#include <rack.hpp>
#include <algorithm>
#include <cmath>
#include <string>

// Raster artwork widget for VCV Rack 2.
// See RACK_INTEGRATION.md for asset geometry, setup and validation status.
// Every supplied image must use the same square canvas and center point.
namespace bathyal {

struct GlowButtonImages {
    std::string socket;       // Optional fixed recess / mounting shadow.
    std::string bezel;        // Fixed silver ring; transparent central aperture.
    std::string lensOff;      // Unlit cap only; no bezel or shadow.
    std::string lensOn;       // Illuminated cap only; no bezel or shadow.
    std::string lensOffPressed; // Same opaque cap footprint, depressed shading.
    std::string lensOnPressed;  // Same opaque cap footprint, depressed shading.
    std::string halo;         // Optional diffuse emission only.
};

struct BathyalGlowButton : rack::app::Switch {
    GlowButtonImages images;

    // Ratio of the full PNG canvas diameter to the visible bezel diameter.
    // The widget/hit box is the mechanical bezel; transparent padding is drawn
    // around it. Set this from manifest.json, not from PNG width alone.
    float canvasToBezel = 1.f / 0.72f;

    // UI-only texture interpolation. These never write module parameters.
    // Supplied pressed textures contain the depression; no additional scale
    // or translation is applied to either the cap or the metal bezel.
    float pressAttackSeconds = 0.065f;
    float pressReleaseSeconds = 0.120f;
    float minimumPressDisplaySeconds = 0.075f;
    bool animatePress = true;

    // If set, use a module Light for illumination instead of the parameter.
    // This keeps engine status independent of the button's physical travel.
    int lightId = -1;
    bool previewOn = true;
    float haloGain = 0.5f;
    bool showHaloInScreenshots = false;

    BathyalGlowButton() {
        box.size = rack::mm2px(rack::math::Vec(8.f, 8.f));
        momentary = false;
    }

    // Call before centering/placing the widget if changing its nominal size.
    void setBezelDiameterMm(float diameterMm) {
        const float d = std::max(diameterMm, 0.1f);
        box.size = rack::mm2px(rack::math::Vec(d, d));
    }

    void step() override {
        // Required: Switch::step() implements the host's momentary release
        // timing and ParamWidget's change dispatch / tooltip behavior.
        rack::app::Switch::step();

        float dt = 1.f / 60.f;
        if (APP && APP->window) {
            const double elapsed = APP->window->getLastFrameDuration();
            if (std::isfinite(elapsed) && elapsed > 0.0)
                dt = std::min(static_cast<float>(elapsed), 0.1f);
        }
        const bool showDown = mouseHeld_ || minimumHoldRemaining_ > 0.f;
        minimumHoldRemaining_ = std::max(0.f, minimumHoldRemaining_ - dt);
        const float target = showDown ? 1.f : 0.f;
        if (target != transitionTarget_) {
            transitionFrom_ = press_;
            transitionTarget_ = target;
            transitionElapsed_ = 0.f;
        }
        if (!animatePress) {
            press_ = target;
        }
        else {
            const float duration = std::max(0.001f,
                showDown ? pressAttackSeconds : pressReleaseSeconds);
            transitionElapsed_ += dt;
            const float t = clamp01(transitionElapsed_ / duration);
            const float eased = t * t * (3.f - 2.f * t);
            press_ = transitionFrom_ + (target - transitionFrom_) * eased;
        }
        brightness_ = readBrightness();
    }

    void onDragStart(const DragStartEvent& e) override {
        // The superclass owns toggling, modifier keys, and undo history.
        rack::app::Switch::onDragStart(e);
        if (e.button == GLFW_MOUSE_BUTTON_LEFT) {
            mouseHeld_ = true;
            minimumHoldRemaining_ = minimumPressDisplaySeconds;
        }
    }

    void onDragEnd(const DragEndEvent& e) override {
        // Release comes back to the captured widget, including when the
        // pointer has moved outside its bounds. Do not gate this on hover.
        rack::app::Switch::onDragEnd(e);
        if (e.button == GLFW_MOUSE_BUTTON_LEFT)
            mouseHeld_ = false;
    }

    // onButton/onDragLeave/onHoverKey are intentionally inherited. Thus the
    // normal parameter context menu, mapping, and host gestures remain intact.

    void onContextDestroy(const ContextDestroyEvent& e) override {
        // Image handles are never retained. Only reset the transient visual
        // gesture; the host and module continue to own parameter state.
        mouseHeld_ = false;
        minimumHoldRemaining_ = 0.f;
        press_ = 0.f;
        transitionFrom_ = 0.f;
        transitionTarget_ = 0.f;
        transitionElapsed_ = 0.f;
        rack::app::Switch::onContextDestroy(e);
    }

    void draw(const DrawArgs& args) override {
        drawImage(args, images.socket, 1.f);
        drawCapPair(args, images.lensOff, images.lensOffPressed, 1.f);
        // The metal never scales or moves when pressed.
        drawImage(args, images.bezel, 1.f);
        // Also preserves ParamWidget's parameter-mapping indicator.
        rack::app::Switch::draw(args);
    }

    void drawLayer(const DrawArgs& args, int layer) override {
        if (layer == 1 && brightness_ > 0.f) {
            // Keep illumination visible when Rack's room brightness is low.
            // Halo follows the host preference; lens luminance does not.
            const float halo = brightness_ * std::max(0.f, haloGain)
                * rack::settings::haloBrightness;
            if (halo > 0.f && (!args.fb || showHaloInScreenshots))
                drawImage(args, images.halo, clamp01(halo));
            drawCapPair(args, images.lensOn, images.lensOnPressed, brightness_);
        }
        rack::app::Switch::drawLayer(args, layer);
    }

private:
    bool mouseHeld_ = false;
    float press_ = 0.f;
    float minimumHoldRemaining_ = 0.f;
    float transitionFrom_ = 0.f;
    float transitionTarget_ = 0.f;
    float transitionElapsed_ = 0.f;
    float brightness_ = 1.f;

    static float clamp01(float x) {
        return std::isfinite(x) ? std::max(0.f, std::min(1.f, x)) : 0.f;
    }

    float readBrightness() {
        if (module && lightId >= 0
            && static_cast<std::size_t>(lightId) < module->lights.size())
            return clamp01(module->lights[lightId].getBrightness());
        if (rack::engine::ParamQuantity* pq = getParamQuantity()) {
            const float span = pq->getMaxValue() - pq->getMinValue();
            if (span > 0.f)
                return pq->getValue() >= pq->getMinValue() + span * 0.5f
                    ? 1.f : 0.f;
            return 0.f;
        }
        return previewOn ? 1.f : 0.f;
    }

    void drawImage(const DrawArgs& args, const std::string& path, float opacity) {
        if (path.empty() || opacity <= 0.f || !APP || !APP->window)
            return;
        // This is a cache lookup after the first use. Retaining Image objects
        // or raw handles across frames is unsafe when Rack Pro recreates its
        // editor graphics context.
        const auto image = APP->window->loadImage(path);
        if (!image || image->handle <= 0)
            return;
        const float ratio = std::max(1.f, canvasToBezel);
        const float w = box.size.x * ratio;
        const float h = box.size.y * ratio;
        const float x = (box.size.x - w) * 0.5f;
        const float y = (box.size.y - h) * 0.5f;
        nvgSave(args.vg);
        nvgGlobalCompositeOperation(args.vg, NVG_SOURCE_OVER);
        nvgBeginPath(args.vg);
        nvgRect(args.vg, x, y, w, h);
        nvgFillPaint(args.vg, nvgImagePattern(args.vg, x, y, w, h,
            0.f, image->handle, clamp01(opacity)));
        nvgFill(args.vg);
        nvgRestore(args.vg);
    }

    void drawCapPair(const DrawArgs& args, const std::string& up,
        const std::string& down, float opacity) {
        if (opacity <= 0.f)
            return;
        if (down.empty()) {
            drawImage(args, up, opacity);
            return;
        }
        if (up.empty()) {
            drawImage(args, down, opacity);
            return;
        }
        // Source-over weights chosen so that, inside the common opaque cap
        // footprint, the result is exactly:
        //   (1-opacity)*destination
        //   + opacity*((1-press)*up + press*down).
        // This avoids increasing lamp brightness halfway through a press.
        const float downAlpha = clamp01(opacity) * press_;
        const float upAlpha = downAlpha < 1.f
            ? (clamp01(opacity) - downAlpha) / (1.f - downAlpha)
            : 0.f;
        drawImage(args, up, upAlpha);
        drawImage(args, down, downAlpha);
    }

};

inline GlowButtonImages glowButtonImages(rack::Plugin* plugin, int resolution = 256) {
    const std::string folder = "res/BathyalGlowButton/"
        + std::to_string(resolution) + "/layers/";
    const auto file = [plugin, &folder](const char* name) {
        return rack::asset::plugin(plugin, folder + name);
    };
    GlowButtonImages result;
    result.socket = file("socket.png");
    result.bezel = file("bezel.png");
    result.lensOff = file("lens-off.png");
    result.lensOn = file("lens-on.png");
    result.lensOffPressed = file("lens-off-pressed.png");
    result.lensOnPressed = file("lens-on-pressed.png");
    result.halo = file("glow.png");
    return result;
}

// Set momentary in the constructor so createParam()/createParamCentered()
// initializes ParamQuantity with the correct host behavior.
struct BathyalMomentaryGlowButton : BathyalGlowButton {
    BathyalMomentaryGlowButton() {
        momentary = true;
    }
};

} // namespace bathyal
