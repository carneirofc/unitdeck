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
    float smoke;
    float gloom;
    float cold;
    vec2 candle0;
    vec2 candle1;
    vec2 candle2;
    vec2 candle3;
    vec2 eye0;
    vec2 eye1;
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

float knot(vec2 cell) {
    cell = mod(cell, 289.0);
    return fract(sin(dot(cell, vec2(12.9898, 4.1414))) * 43758.5453);
}

float value(vec2 at) {
    vec2 cell = floor(at), into = fract(at);
    into = into * into * (3.0 - 2.0 * into);
    return mix(mix(knot(cell), knot(cell + vec2(1.0, 0.0)), into.x),
               mix(knot(cell + vec2(0.0, 1.0)), knot(cell + 1.0), into.x), into.y);
}

float billow(vec2 at) {
    float sum = 0.0, part = 0.5;
    for (int i = 0; i < 4; ++i) {
        sum += value(at) * part;
        at = mat2(1.6, 1.2, -1.2, 1.6) * at + 7.3;
        part *= 0.5;
    }
    return sum;
}

// A breath now and then: it swells and goes within `length` seconds, once every `gap`.
float breath(float gap, float length, float shift) {
    float into = mod(time + shift, gap) / length;
    return into < 1.0 ? pow(sin(into * 3.14159), 2.0) : 0.0;
}

vec2 wick(float i) {
    return i < 0.5 ? candle0 : i < 1.5 ? candle1 : i < 2.5 ? candle2 : candle3;
}

const vec3 FLAME = vec3(1.0, 0.60, 0.27);
const vec3 COLD = vec3(0.55, 0.72, 1.0);

void main() {
    vec2 at = qt_TexCoord0 * extent;
    vec3 art = texture(paint, (at - place.xy) / place.zw).rgb;
    float bright = dot(art, vec3(0.3, 0.6, 0.1));

    float candle = kind == 2.0 ? 1.25 + 0.16 * sin(time * 2.1) * sin(time * 0.83 + 1.0) : 1.0;
    vec2 first = extent * vec2(0.70 + 0.13 * sin(time * 0.113), 0.28 + 0.16 * sin(time * 0.087 + 1.0));
    vec2 second = extent * vec2(0.52 + 0.22 * sin(time * 0.071 + 2.0), 0.75 + 0.15 * sin(time * 0.095));
    float light = drift * (0.34 * candle * pool(at, first, extent.y * 0.75) + 0.24 * pool(at, second, extent.y * 0.9) - 0.09)
        + beam * 0.38 * pool(at, pointer, unit * 7.0);

    vec2 inside = step(place.xy, at) * step(at, place.xy + place.zw);
    light *= inside.x * inside.y * mix(0.3, 1.0, smoothstep(from - unit * 4.0, from + unit * 2.0, at.x));
    vec3 sum = art * mix(vec3(1.0), glow.rgb * 1.5, 0.45) * max(light, 0.0) * (1.25 - bright);
    float shade = max(-light, 0.0) + max(light, 0.0) * bright * bright * 0.12;
    vec3 under = vec3(0.0);

    float open = smoothstep(from - unit, from + unit * 3.0, at.x) * drift;
    for (float i = 0.0; i < 4.0; ++i) {
        if (wick(i).x < 0.0 || open <= 0.0)
            continue;
        vec2 flame = place.xy + wick(i) * place.zw;
        float flicker = 0.5 + 0.75 * value(vec2(time * 1.3, i * 19.0)) + 0.25 * value(vec2(time * 3.1, i * 31.0));
        float reach = pool(at, flame, min(extent.y, place.w) * 0.58);
        sum += open * flicker * FLAME * (art * reach * 1.15 + 0.03 * reach + 0.42 * pool(at, flame, unit * 2.4));
    }
    if (cold > 0.0 && open > 0.0) {
        vec2 down = vec2(at.x - mix(from, extent.x, 0.42) - at.y * 0.35, at.y) / extent.y;
        float shaft = exp(-down.x * down.x * 5.0) * (1.0 - 0.75 * down.y);
        sum += open * cold * COLD * shaft * breath(31.0, 9.0, 24.0) * (art * 1.3 + 0.05);
    }
    for (float i = 0.0; i < 2.0; ++i) {
        vec2 eye = i < 0.5 ? eye0 : eye1;
        if (eye.x < 0.0 || drift <= 0.0)
            continue;
        vec2 away = (at - place.xy - eye * place.zw) / (place.w * vec2(0.015, 0.008));
        sum += drift * tint.rgb * vec3(0.75, 0.45, 1.0) * exp(-dot(away, away)) * breath(43.0, 3.0, 12.0) * 0.85;
    }

    float room = smoothstep(from - unit, from + unit * 2.0, at.x) * outside(at, spared, unit * 1.5);
    if (smoke > 0.0 && open > 0.0) {
        // Behind the figure it shows on the dark of the picture only; in front it lies low.
        vec2 spot = at / (unit * 9.0);
        float behind = billow(spot * vec2(0.8, 1.2) + vec2(time * 0.035, -time * 0.012) + 1.6 * billow(spot * 0.7 - time * 0.01));
        float front = billow(spot * vec2(0.55, 1.5) + vec2(-time * 0.055, time * 0.01) + 21.0 + 1.2 * billow(spot * 0.5 + 9.0 + time * 0.012));
        float dark = 1.0 - smoothstep(0.10, 0.42, bright);
        float low = smoothstep(0.25, 0.95, at.y / extent.y);
        float veil = smoke * open * smoothstep(from, from + unit * 9.0, at.x) * (0.95 * smoothstep(0.30, 0.62, behind) * dark * mix(0.45, 1.0, at.y / extent.y)
            + 0.85 * smoothstep(0.34, 0.64, front) * low * outside(at, spared, unit * 3.0));
        vec3 haze = mix(tint.rgb * vec3(0.66, 0.78, 0.92), FLAME * 0.5, 0.3 * smoothstep(0.55, 1.0, at.x / extent.x));
        veil = min(veil, 0.85) * 0.62;
        under = under * (1.0 - veil) + haze * veil;
        shade = shade + veil - shade * veil;
    }
    if (gloom > 0.0) {
        vec2 rim = min(at, extent - at) / (unit * vec2(7.0, 4.5));
        float edge = 1.0 - smoothstep(0.0, 1.0, min(rim.x, rim.y)) * smoothstep(0.0, 1.0, min(rim.x, rim.y) + 0.35);
        float keep = 1.0 - 0.75 * (1.0 - outside(at, spared, unit * 4.0));
        float dusk = gloom * edge * keep * 0.85;
        sum *= 1.0 - dusk;
        under *= 1.0 - dusk;
        shade = shade + dusk - shade * dusk;
    }

    float last = kind == 3.0 && smoke > 0.0 ? 31.0 : 15.0;
    for (float i = 1.0; i < 31.0; ++i) {
        if (i >= last || drift * room <= 0.0)
            break;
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
            float far = length(away) / (unit * (0.28 + 0.80 * three * three) * (0.55 + 0.45 * sqrt(life)) * wobble);
            float blot = (1.0 - smoothstep(0.82, 1.0, far)) * (0.55 + 0.45 * smoothstep(0.55, 0.92, far)) * seen * 0.42;
            under = under * (1.0 - blot) + mix(tint.rgb, glow.rgb, step(0.72, two)) * blot;
            shade = shade + blot - shade * blot;
        } else if (kind == 2.0) {
            spot += vec2(sin(time * 0.21 + four * 6.28) * unit * 1.5, extent.y * (0.95 - life * 0.8 * (0.5 + four * 0.5)));
            vec2 away = (at - spot - lean * depth) / (unit * (0.08 + 0.12 * three));
            sum += glow.rgb * (exp(-dot(away, away)) + 0.16 * exp(-dot(away, away) * 0.06)) * seen * 0.9;
        } else if (i > 21.0) {
            // An ember: up from one of the candles, glowing and dying.
            vec2 flame = wick(mod(i, 2.0) < 0.5 ? 0.0 : mod(i, 4.0));
            if (flame.x < 0.0 || flame.x > 1.0)
                continue;
            life = fract(time * (0.10 + 0.05 * three) + one);
            spot = place.xy + flame * place.zw;
            spot += vec2(sin(life * 7.0 + four * 6.28) * unit * (0.3 + 1.3 * life) - life * unit * 2.0 * two, -life * unit * (4.0 + 5.0 * three));
            vec2 away = (at - spot) / (unit * (0.085 + 0.05 * four));
            float heat = smoothstep(0.0, 0.12, life) * pow(1.0 - life, 1.5) * (0.75 + 0.25 * value(vec2(time * 2.0, i)));
            sum += drift * room * (FLAME * exp(-dot(away, away)) + FLAME * 0.28 * exp(-dot(away, away) * 0.05)) * heat;
        } else if (smoke > 0.0) {
            // Ash at every depth: what is near is larger, softer and faster.
            float near = three * three;
            pace = time * (0.022 + 0.05 * near) + one;
            life = fract(pace);
            two = fract(chance(i + 20.0) + floor(pace) * 0.618);
            spot = vec2(mix(from, extent.x * 1.1, two) + sin(time * (0.25 + 0.3 * near) + four * 6.28) * unit * (0.6 + near) - life * unit * (2.0 + 5.0 * near),
                        extent.y * (life * 1.2 - 0.1));
            vec2 away = at - spot - lean * (1.0 + near * 3.0);
            float angle = time * 0.6 * (four - 0.5) + one * 6.28;
            away = mat2(cos(angle), -sin(angle), sin(angle), cos(angle)) * away / (unit * (0.08 + 0.17 * near) * vec2(1.0, 0.6));
            float flake = (1.0 - smoothstep(0.75 - 0.6 * near, 1.1, length(away))) * sin(life * 3.14159) * drift * room * (0.75 - 0.35 * near);
            under = under * (1.0 - flake) + tint.rgb * 0.85 * flake;
            shade = shade + flake - shade * flake;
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
    sum += (chance(dot(floor(at), vec2(1.0, 0.0071))) - 0.5) / 255.0 * step(0.001, drift * smoke);
    fragColor = vec4(max(sum + under, 0.0), clamp(shade, 0.0, 1.0)) * qt_Opacity;
}
