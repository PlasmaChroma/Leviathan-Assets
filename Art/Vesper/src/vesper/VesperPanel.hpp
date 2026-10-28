#pragma once

// VESPER panel adapter. Place this file in src/vesper/ inside Leviathan.
// The existing Leviathan widget implementations and assets retain their
// original authorship and notices. No persistent engine IDs are defined here.

#include "../common/visual/VisualAssets.hpp"
#include "VesperEchoField.hpp"
#include "VesperLayout.hpp"

namespace vesper_ui {

// Bind the host's existing stereo input IDs explicitly. Semantic layout names
// do not assume or define names in the private processor's enum.
struct AudioInputIds {
    int left;
    int right;

    AudioInputIds(int leftId, int rightId) : left(leftId), right(rightId) {}
};

// Five-pixel indicators are ordinary Rack module lights. Their brightness
// comes solely from the existing module light IDs, including in previews.
struct VesperCyanLight : rack::GrayModuleLightWidget {
    VesperCyanLight() {
        box.size = rack::math::Vec(5.f, 5.f);
        addBaseColor(nvgRGB(0x22, 0xe6, 0xef));
    }
};

struct VesperAmberLight : rack::GrayModuleLightWidget {
    VesperAmberLight() {
        box.size = rack::math::Vec(5.f, 5.f);
        addBaseColor(nvgRGB(0xf0, 0xc7, 0x7c));
    }
};

// The shared image helper owns framebuffer caching, mipmaps and graphics
// context lifetime. This panel never stores or deletes a raw image handle.
struct VesperPanelSurface : rack::widget::Widget {
    rack::widget::Widget* darkArt = nullptr;
    rack::widget::Widget* lightArt = nullptr;
    // Non-owning pointers; labels and field belong to the ModuleWidget.
    rack::widget::Widget* darkLabels = nullptr;
    rack::widget::Widget* lightLabels = nullptr;
    VesperEchoField* field = nullptr;
    bool lastDark = false;

    VesperPanelSurface() {
        box.size = rack::math::Vec(layout::WIDTH, layout::HEIGHT);
        const rack::math::Rect boundsMm(
            rack::math::Vec(0.f, 0.f),
            box.size.mult(25.4f / 75.f));
        darkArt = visual_assets::createAspectFitRasterImageWidget(
            "res/vesper/Vesper-dark-4x.png", boundsMm);
        lightArt = visual_assets::createAspectFitRasterImageWidget(
            "res/vesper/Vesper-light-4x.png", boundsMm);
        addChild(darkArt);
        addChild(lightArt);
        updateFinish(true);
    }

    void updateFinish(bool force = false) {
        const bool dark = rack::settings::preferDarkPanels;
        if (!force && dark == lastDark) return;
        lastDark = dark;
        darkArt->visible = dark;
        lightArt->visible = !dark;
        if (darkLabels) darkLabels->visible = dark;
        if (lightLabels) lightLabels->visible = !dark;
        if (field) field->setLightTheme(!dark);
    }

    void step() override {
        updateFinish();
        rack::widget::Widget::step();
    }

    void draw(const DrawArgs& args) override {
        // Opaque fallback if an asset is missing; preserves the Rack footprint.
        nvgBeginPath(args.vg);
        nvgRect(args.vg, 0.f, 0.f, box.size.x, box.size.y);
        nvgFillColor(args.vg, lastDark
            ? nvgRGB(0x09, 0x10, 0x18) : nvgRGB(0xe3, 0xe8, 0xea));
        nvgFill(args.vg);
        rack::widget::Widget::draw(args);
    }
};

// M is the existing engine Module class (or a type exposing the same enum
// names for all controls other than the explicitly supplied stereo inputs).
// Call setModule(module) in the owning ModuleWidget first. This function binds
// the existing effect's UI only: no DSP configuration or engine ID reordering.
template <typename M>
VesperEchoField* installVesperPanel(
    rack::app::ModuleWidget* owner,
    M* module,
    AudioInputIds audioInputs,
    EchoTelemetry* telemetry = nullptr,
    bool addScrews = true) {
    if (!owner) return nullptr;

    using rack::math::Vec;
    // JSON owns geometry; M and the required audio binding retain the engine
    // IDs. This one table drives both validation and actual port construction.
    struct PortBinding { Vec position; int id; };
    const PortBinding inputs[] = {
        {layout::SIZE_CV_INPUT(), M::SIZE_CV_INPUT},
        {layout::DECAY_CV_INPUT(), M::DECAY_CV_INPUT},
        {layout::PREDELAY_CV_INPUT(), M::PREDELAY_CV_INPUT},
        {layout::SPEED_CV_INPUT(), M::SPEED_CV_INPUT},
        {layout::DEPTH_CV_INPUT(), M::DEPTH_CV_INPUT},
        {layout::TILT_CV_INPUT(), M::TILT_CV_INPUT},
        {layout::ABSORB_CV_INPUT(), M::ABSORB_CV_INPUT},
        {layout::AUDIO_L_INPUT(), audioInputs.left},
        {layout::AUDIO_R_INPUT(), audioInputs.right},
        {layout::MIX_CV_INPUT(), M::MIX_CV_INPUT},
        {layout::REVERSE_GATE_INPUT(), M::REVERSE_GATE_INPUT},
        {layout::TEMPO_INPUT(), M::TEMPO_INPUT}
    };

    // Reject a mistaken stereo binding before adding any widgets. In Rack's
    // browser module is null: sign and uniqueness checks still apply, while
    // engine bounds can only be checked for an actual configured instance.
    const std::size_t inputCount = sizeof(inputs) / sizeof(inputs[0]);
    for (std::size_t i = 0; i < inputCount; ++i) {
        if (inputs[i].id < 0 || (module &&
            static_cast<std::size_t>(inputs[i].id) >= module->inputs.size())) {
            WARN("VESPER panel: input ID %d is outside the configured input range", inputs[i].id);
            return nullptr;
        }
        for (std::size_t j = 0; j < i; ++j) {
            if (inputs[i].id == inputs[j].id) {
                WARN("VESPER panel: duplicate input ID %d; stereo and CV ports need distinct bindings", inputs[i].id);
                return nullptr;
            }
        }
    }

    auto* surface = new VesperPanelSurface;
    owner->setPanel(surface);

    auto* field = new VesperEchoField;
    field->box = layout::echoField();
    field->telemetry = module ? telemetry : nullptr;
    field->setDemoPreview(false);
    owner->addChild(field);
    surface->field = field;

    // Large, fixed-size Leviathan Halo controls.
    owner->addParam(rack::createParamCentered<LeviathanHaloKnob2>(
        layout::SIZE_PARAM(), module, M::SIZE_PARAM));
    owner->addParam(rack::createParamCentered<LeviathanHaloKnob2>(
        layout::DECAY_PARAM(), module, M::DECAY_PARAM));

    auto addEclipse = [&](Vec p, int id, bool bipolar = false) {
        auto* knob = rack::createParamCentered<Eclipse2Knob>(p, module, id);
        if (bipolar) knob->setProgressRingBipolar(true);
        owner->addParam(knob);
    };
    addEclipse(layout::PREDELAY_PARAM(), M::PREDELAY_PARAM);
    addEclipse(layout::SPEED_PARAM(), M::SPEED_PARAM);
    addEclipse(layout::DEPTH_PARAM(), M::DEPTH_PARAM, true);
    addEclipse(layout::TILT_PARAM(), M::TILT_PARAM, true);
    addEclipse(layout::ABSORB_PARAM(), M::ABSORB_PARAM);
    addEclipse(layout::LEVEL_PARAM(), M::LEVEL_PARAM);
    addEclipse(layout::MIX_PARAM(), M::MIX_PARAM);

    auto addAmount = [&](Vec p, int id) {
        owner->addParam(rack::createParamCentered<BipolarDarkTinyClockworkGearKnob>(
            p, module, id));
    };
    addAmount(layout::SIZE_CV_AMOUNT_PARAM(), M::SIZE_CV_AMOUNT_PARAM);
    addAmount(layout::DECAY_CV_AMOUNT_PARAM(), M::DECAY_CV_AMOUNT_PARAM);
    addAmount(layout::DEPTH_CV_AMOUNT_PARAM(), M::DEPTH_CV_AMOUNT_PARAM);
    addAmount(layout::TILT_CV_AMOUNT_PARAM(), M::TILT_CV_AMOUNT_PARAM);
    owner->addParam(rack::createParamCentered<GoldButton>(
        layout::REVERSE_PARAM(), module, M::REVERSE_PARAM));

    for (const PortBinding& binding : inputs) {
        owner->addInput(rack::createInputCentered<Magitek2InputJack>(
            binding.position, module, binding.id));
    }
    const PortBinding outputs[] = {
        {layout::CV_OUTPUT(), M::CV_OUTPUT},
        {layout::LEFT_OUTPUT(), M::LEFT_OUTPUT},
        {layout::RIGHT_OUTPUT(), M::RIGHT_OUTPUT}
    };
    for (const PortBinding& binding : outputs) {
        owner->addOutput(rack::createOutputCentered<Magitek2OutputJack>(
            binding.position, module, binding.id));
    }

    owner->addChild(rack::createLightCentered<VesperCyanLight>(
        layout::SPEED_LIGHT(), module, M::SPEED_LIGHT));
    owner->addChild(rack::createLightCentered<VesperAmberLight>(
        layout::REVERSE_LIGHT(), module, M::REVERSE_LIGHT));
    owner->addChild(rack::createLightCentered<VesperAmberLight>(
        layout::CV_LIGHT(), module, M::CV_LIGHT));

    if (addScrews) {
        for (const Vec p : {layout::TOP_LEFT_SCREW(), layout::TOP_RIGHT_SCREW(),
                           layout::BOTTOM_LEFT_SCREW(), layout::BOTTOM_RIGHT_SCREW()}) {
            owner->addChild(rack::createWidgetCentered<CyanOrbScrew>(p));
        }
    }

    // Original Leviathan wordmark. Its generated destination rectangle follows
    // the same geometry source as the assembly preview; the image helper
    // preserves the source aspect ratio inside that rectangle.
    const rack::math::Rect logoPx = layout::brandingLogo();
    constexpr float rackMmPerPx = 25.4f / 75.f;
    owner->addChild(visual_assets::createAspectFitRasterImageWidget(
        "res/icon/Leviathan_Logo.png",
        rack::math::Rect(
            logoPx.pos.mult(rackMmPerPx), logoPx.size.mult(rackMmPerPx))));

    // Text is outlined vector artwork; no runtime font dependency. Keep it
    // independent of raster material and the visualizer.
    surface->darkLabels = visual_assets::createPanelLabelsWidget(
        "res/vesper/Vesper-labels-dark.svg", surface->box.size);
    surface->lightLabels = visual_assets::createPanelLabelsWidget(
        "res/vesper/Vesper-labels-light.svg", surface->box.size);
    owner->addChild(surface->darkLabels);
    owner->addChild(surface->lightLabels);
    surface->updateFinish(true);
    return field;
}

} // namespace vesper_ui
