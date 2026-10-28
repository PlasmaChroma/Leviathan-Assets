#pragma once
#include <rack.hpp>
namespace vesper_ui { namespace layout {
constexpr float WIDTH = 300.f;
constexpr float HEIGHT = 380.f;
constexpr int HP = 20;
inline rack::math::Vec LEVEL_PARAM() { return rack::math::Vec(40.f, 337.f); }
inline rack::math::Vec MIX_PARAM() { return rack::math::Vec(260.f, 337.f); }
inline rack::math::Vec SIZE_PARAM() { return rack::math::Vec(44.f, 68.f); }
inline rack::math::Vec SIZE_CV_AMOUNT_PARAM() { return rack::math::Vec(44.f, 119.f); }
inline rack::math::Vec SPEED_PARAM() { return rack::math::Vec(40.f, 209.f); }
inline rack::math::Vec PREDELAY_PARAM() { return rack::math::Vec(150.f, 144.f); }
inline rack::math::Vec ABSORB_PARAM() { return rack::math::Vec(260.f, 209.f); }
inline rack::math::Vec DEPTH_PARAM() { return rack::math::Vec(95.f, 209.f); }
inline rack::math::Vec DEPTH_CV_AMOUNT_PARAM() { return rack::math::Vec(95.f, 250.f); }
inline rack::math::Vec TILT_PARAM() { return rack::math::Vec(205.f, 209.f); }
inline rack::math::Vec TILT_CV_AMOUNT_PARAM() { return rack::math::Vec(205.f, 250.f); }
inline rack::math::Vec DECAY_PARAM() { return rack::math::Vec(256.f, 68.f); }
inline rack::math::Vec DECAY_CV_AMOUNT_PARAM() { return rack::math::Vec(256.f, 119.f); }
inline rack::math::Vec REVERSE_PARAM() { return rack::math::Vec(150.f, 228.f); }
inline rack::math::Vec SIZE_CV_INPUT() { return rack::math::Vec(44.f, 153.f); }
inline rack::math::Vec DECAY_CV_INPUT() { return rack::math::Vec(256.f, 153.f); }
inline rack::math::Vec PREDELAY_CV_INPUT() { return rack::math::Vec(150.f, 185.f); }
inline rack::math::Vec SPEED_CV_INPUT() { return rack::math::Vec(40.f, 289.f); }
inline rack::math::Vec DEPTH_CV_INPUT() { return rack::math::Vec(95.f, 289.f); }
inline rack::math::Vec TILT_CV_INPUT() { return rack::math::Vec(205.f, 289.f); }
inline rack::math::Vec ABSORB_CV_INPUT() { return rack::math::Vec(260.f, 250.f); }
inline rack::math::Vec AUDIO_L_INPUT() { return rack::math::Vec(78.f, 337.f); }
inline rack::math::Vec AUDIO_R_INPUT() { return rack::math::Vec(116.f, 337.f); }
inline rack::math::Vec MIX_CV_INPUT() { return rack::math::Vec(260.f, 289.f); }
inline rack::math::Vec REVERSE_GATE_INPUT() { return rack::math::Vec(150.f, 269.f); }
inline rack::math::Vec TEMPO_INPUT() { return rack::math::Vec(40.f, 250.f); }
inline rack::math::Vec CV_OUTPUT() { return rack::math::Vec(150.f, 337.f); }
inline rack::math::Vec LEFT_OUTPUT() { return rack::math::Vec(184.f, 337.f); }
inline rack::math::Vec RIGHT_OUTPUT() { return rack::math::Vec(222.f, 337.f); }
inline rack::math::Vec REVERSE_LIGHT() { return rack::math::Vec(169.f, 247.f); }
inline rack::math::Vec SPEED_LIGHT() { return rack::math::Vec(15.f, 178.f); }
inline rack::math::Vec CV_LIGHT() { return rack::math::Vec(150.f, 306.f); }
inline rack::math::Vec TOP_LEFT_SCREW() { return rack::math::Vec(10.f, 10.f); }
inline rack::math::Vec TOP_RIGHT_SCREW() { return rack::math::Vec(290.f, 10.f); }
inline rack::math::Vec BOTTOM_LEFT_SCREW() { return rack::math::Vec(10.f, 370.f); }
inline rack::math::Vec BOTTOM_RIGHT_SCREW() { return rack::math::Vec(290.f, 370.f); }
inline rack::math::Rect echoField() { return {{84.0f,38.0f},{132.0f,66.0f}}; }
inline rack::math::Rect brandingLogo() { return {{97.5f,360.036585f},{105.0f,17.926829f}}; }
}} // namespace vesper_ui::layout
