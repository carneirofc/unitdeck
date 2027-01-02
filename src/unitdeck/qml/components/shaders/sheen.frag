#version 440

// Light caught by a card as it is tilted: a band across the paint, and stronger on the metal.

layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;

layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float presence;
    float metal;
    vec2 extent;
    vec2 leaf;
    vec2 pointer;
    vec4 paint;
    vec4 glow;
};
layout(binding = 1) uniform sampler2D frame;

void main() {
    vec2 at = qt_TexCoord0 * extent;
    vec2 on = at / leaf;
    vec4 gold = on.x <= 1.0 ? texture(frame, on) * metal : vec4(0.0);

    vec2 corner = step(paint.xy, at) * step(at, paint.zw);
    float painted = corner.x * corner.y * (1.0 - gold.a);

    vec2 away = (at - pointer) / leaf.x;
    float across = dot(away, vec2(0.91, 0.41));
    float near = exp(-dot(away, away) * 2.6);
    float band = exp(-across * across * 26.0) + 0.35 * exp(-pow(across - 0.34, 2.0) * 90.0);

    vec3 light = gold.rgb * (0.85 * band + 0.25) * near
        + mix(vec3(1.0), glow.rgb, 0.5) * painted * (0.20 * band * near + 0.05 * near);
    fragColor = vec4(light * presence, 0.0) * qt_Opacity;
}
