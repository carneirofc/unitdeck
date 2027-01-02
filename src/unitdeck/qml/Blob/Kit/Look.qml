pragma Singleton

import QtQuick
import org.kde.kirigami as Kirigami

QtObject {
    readonly property real chipRadius: Kirigami.Units.cornerRadius
    readonly property real controlRadius: Math.round(Kirigami.Units.cornerRadius * 1.4)
    readonly property real rowRadius: controlRadius
    readonly property real cardRadius: Kirigami.Units.cornerRadius * 2
    readonly property real islandRadius: Math.round(Kirigami.Units.cornerRadius * 2.6)
    readonly property real ringWidth: Math.max(1, Math.round(Kirigami.Units.smallSpacing / 2))
    readonly property real gap: Kirigami.Units.largeSpacing
    readonly property real side: Math.round(Kirigami.Units.gridUnit * 1.25)
    readonly property real controlHeight: Math.round(Kirigami.Units.gridUnit * 1.9)

    property color wash: Kirigami.Theme.highlightColor
    property string displayFont: Kirigami.Theme.defaultFont.family

    // Without animations in Plasma every duration is 1, not 0.
    // How much may move: 0 nothing, 1 what answers the user, 2 also what moves by itself, and that
    // only in a window in use.
    property int motion: 0
    property bool lively: false
    readonly property bool moving: motion > 1 && lively

    property var words: ({ back: qsTr("Back"), close: qsTr("Close"), menu: qsTr("Menu"), remove: qsTr("Remove") })

    function nested(outer: real, inset: real): real {
        return Math.max(ringWidth, outer - inset);
    }

    function mix(base: color, tint: color, amount: real): color {
        const keep = 1 - amount;
        return Qt.rgba(base.r * keep + tint.r * amount, base.g * keep + tint.g * amount,
                       base.b * keep + tint.b * amount, base.a * keep + tint.a * amount);
    }

    function quiet(ink: color, ground: color): color {
        return mix(ink, ground, 0.25);
    }

    function luminance(shade: color): real {
        const linear = channel => channel <= 0.04045 ? channel / 12.92 : Math.pow((channel + 0.055) / 1.055, 2.4);
        return 0.2126 * linear(shade.r) + 0.7152 * linear(shade.g) + 0.0722 * linear(shade.b);
    }

    function contrast(one: color, other: color): real {
        const levels = [luminance(one), luminance(other)].sort((a, b) => b - a);
        return (levels[0] + 0.05) / (levels[1] + 0.05);
    }

    function legible(ink: color, ground: color, anchor: color): color {
        let shade = ink;
        for (let step = 1; step <= 10 && contrast(shade, ground) < 4.5; ++step)
            shade = mix(ink, anchor, step / 10);
        return shade;
    }

    function readableOn(fill: color, first: color, second: color): color {
        return contrast(fill, first) >= contrast(fill, second) ? first : second;
    }

    function seedOf(name: string): int {
        let seed = 7;
        for (let i = 0; i < name.length; ++i)
            seed = (seed * 31 + name.charCodeAt(i)) % 9973;
        return seed;
    }
}
