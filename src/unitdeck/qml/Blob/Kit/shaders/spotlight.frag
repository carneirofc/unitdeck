#version 440

layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;

layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float presence;
    float reach;
    float rim;
    vec4 tint;
    vec4 box;
    vec4 wave;
    vec2 pointer;
};

float edge(vec2 at, vec2 extent, float radius) {
    vec2 q = abs(at - extent * 0.5) - extent * 0.5 + radius;
    return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - radius;
}

void main() {
    vec2 at = qt_TexCoord0 * box.xy;
    float shape = edge(at, box.xy, min(box.z, min(box.x, box.y) * 0.5));
    float inside = clamp(0.5 - shape, 0.0, 1.0);

    float near = 1.0 - clamp(distance(at, pointer) / reach, 0.0, 1.0);
    float glow = near * near * 0.10;
    float line = smoothstep(-box.w - 0.75, -box.w + 0.25, shape) * near * rim;

    float front = wave.z * wave.w;
    float far = distance(at, wave.xy);
    float ripple = smoothstep(front, front - max(front * 0.35, 1.0), far) * (1.0 - wave.z) * 0.38;

    float alpha = inside * clamp((glow + line * 0.85) * presence + ripple, 0.0, 1.0);
    fragColor = vec4(tint.rgb, 1.0) * alpha * tint.a * qt_Opacity;
}
