#version 440

layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;

layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float strength;
    float stir;
    float melt;
    vec4 ground;
    vec4 tint;
    vec4 extent;
    vec4 first;
    vec4 second;
    vec4 third;
    vec4 pointer;
};

float drop(vec2 at, vec4 one, float phase) {
    vec2 off = at - one.xy;
    float angle = atan(off.y, off.x);
    float wave = 0.09 * sin(angle * 2.0 + phase) + 0.06 * sin(angle * 3.0 - phase * 1.3)
               + 0.03 * sin(angle * 5.0 + phase * 0.7);
    return length(off) - one.z * (1.0 + wave);
}

float fuse(float a, float b, float k) {
    float h = max(k - abs(a - b), 0.0) / k;
    return min(a, b) - h * h * h * k / 6.0;
}

float grain(vec2 at) {
    return fract(sin(dot(at, vec2(12.9898, 78.233))) * 43758.5453);
}

void main() {
    vec2 at = qt_TexCoord0 * extent.xy;
    float field = drop(at, first, first.w + stir);
    field = fuse(field, drop(at, second, second.w - stir * 0.8), melt);
    field = fuse(field, drop(at, third, third.w + stir * 1.2), melt);
    if (pointer.w > 0.001)
        field = fuse(field, drop(at, vec4(pointer.xy, pointer.z * pointer.w, 0.0), stir * 3.0), melt);

    float body = smoothstep(1.0, -1.0, field);
    float depth = smoothstep(0.0, -extent.x * 0.16, field);
    float gloss = exp(-abs(field + 3.0) / 14.0) * body;
    float halo = exp(-max(field, 0.0) / 70.0) * (1.0 - body);
    float amount = strength * (body * (1.0 + depth * 1.1) + gloss * 0.8 + halo * 0.35);

    vec3 shade = mix(ground.rgb, tint.rgb, clamp(amount, 0.0, 1.0));
    shade += (grain(gl_FragCoord.xy) - 0.5) / 255.0;
    fragColor = vec4(shade, 1.0) * qt_Opacity;
}
