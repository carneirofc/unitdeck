#version 440

// What moves over a cover's painting: pools of light, the pointer's own glow, and a few motes.
// It lies below the veil that keeps the words readable.

layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;

layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    float time;
    float drift;
    float beam;
    float kind;
    float unit;
    vec2 pointer;
    vec2 extent;
    vec2 lean;
    vec4 place;
    vec4 spared;
    float from;
    vec4 glow;
    vec4 tint;
};
layout(binding = 1) uniform sampler2D paint;

float pool(vec2 at, vec2 centre, float radius) {
    vec2 away = (at - centre) / radius;
    return exp(-dot(away, away) * 2.0);
}

float chance(float seed) {
    return fract(sin(seed * 12.9898) * 43758.5453);
}

float outside(vec2 at, vec4 box, float soft) {
    vec2 away = max(max(box.xy - at, at - box.zw), 0.0);
    return smoothstep(0.0, soft, length(away));
}

void main() {
    vec2 at = qt_TexCoord0 * extent;
    vec3 art = texture(paint, (at - place.xy) / place.zw).rgb;
    float bright = dot(art, vec3(0.3, 0.6, 0.1));

    float candle = kind == 2.0 ? 1.0 + 0.09 * sin(time * 2.1) * sin(time * 0.83 + 1.0) : 1.0;
    vec2 first = extent * vec2(0.70 + 0.13 * sin(time * 0.113), 0.28 + 0.16 * sin(time * 0.087 + 1.0));
    vec2 second = extent * vec2(0.52 + 0.22 * sin(time * 0.071 + 2.0), 0.75 + 0.15 * sin(time * 0.095));
    float light = drift * (0.34 * candle * pool(at, first, extent.y * 0.75) + 0.24 * pool(at, second, extent.y * 0.9) - 0.09)
        + beam * 0.38 * pool(at, pointer, unit * 7.0);

    vec2 inside = step(place.xy, at) * step(at, place.xy + place.zw);
    light *= inside.x * inside.y;
    vec3 sum = art * mix(vec3(1.0), glow.rgb * 1.5, 0.45) * max(light, 0.0) * (1.25 - bright);
    float shade = max(-light, 0.0) + max(light, 0.0) * bright * bright * 0.12;
    vec3 under = vec3(0.0);

    float room = smoothstep(from - unit, from + unit * 2.0, at.x) * outside(at, spared, unit * 1.5);
    for (float i = 1.0; i < 15.0 && drift * room > 0.0; ++i) {
        float one = chance(i), two = chance(i + 20.0), three = chance(i + 40.0), four = chance(i + 60.0);
        float pace = time * (0.018 + 0.016 * three) + one;
        float life = fract(pace);
        float turn = floor(pace);
        two = fract(two + turn * 0.618);
        float seen = sin(life * 3.14159);
        seen *= seen * drift * room;
        vec2 spot = vec2(mix(from, extent.x, two), 0.0);
        float depth = 1.0 + three * 2.0;
        if (kind == 0.0) {
            spot.y = extent.y * (1.1 - life * (0.7 + 0.4 * four));
            vec2 away = at - spot - lean * depth;
            away.x += sin(away.y / unit * 0.8 + four * 6.28 + time * 0.35) * unit * 0.5;
            away /= unit * vec2(0.30, 1.9) * (0.7 + three * 0.7);
            sum += tint.rgb * tint.rgb * exp(-dot(away, away)) * seen * 0.42;
        } else if (kind == 1.0) {
            spot.y = extent.y * (0.08 + 0.84 * fract(four + turn * 0.382));
            vec2 away = at - spot - lean * depth;
            float wobble = 1.0 + 0.10 * sin(atan(away.y, away.x) * 3.0 + four * 6.28) + 0.05 * sin(atan(away.y, away.x) * 7.0 + one * 6.28);
            float far = length(away) / (unit * (0.22 + 0.75 * three * three) * (0.55 + 0.45 * sqrt(life)) * wobble);
            float blot = (1.0 - smoothstep(0.82, 1.0, far)) * (0.55 + 0.45 * smoothstep(0.55, 0.92, far)) * seen * 0.30;
            under = under * (1.0 - blot) + mix(tint.rgb, glow.rgb, step(0.72, two)) * blot;
            shade = shade + blot - shade * blot;
        } else if (kind == 2.0) {
            spot += vec2(sin(time * 0.21 + four * 6.28) * unit * 1.5, extent.y * (0.95 - life * 0.8 * (0.5 + four * 0.5)));
            vec2 away = (at - spot - lean * depth) / (unit * (0.06 + 0.09 * three));
            sum += glow.rgb * exp(-dot(away, away)) * seen * 0.75;
        } else {
            spot += vec2(sin(time * 0.4 + four * 6.28) * unit * 1.2 - life * unit * 3.0, extent.y * (life * 1.15 - 0.08));
            vec2 away = at - spot - lean * depth;
            float angle = time * 0.5 * (four - 0.5) + one * 6.28;
            away = mat2(cos(angle), -sin(angle), sin(angle), cos(angle)) * away / (unit * (0.07 + 0.08 * three) * vec2(1.0, 0.55));
            float flake = (1.0 - smoothstep(0.6, 1.1, length(away))) * seen * 0.6;
            under = under * (1.0 - flake) + tint.rgb * flake;
            shade = shade + flake - shade * flake;
        }
    }
    fragColor = vec4(sum + under, clamp(shade, 0.0, 1.0)) * qt_Opacity;
}
