import QtQuick
import org.kde.kirigami as Kirigami

Kirigami.Icon {
    id: sign

    property string tone: "neutral"
    readonly property color toneColor: {
        switch (tone) {
        case "good": return Kirigami.Theme.positiveTextColor;
        case "warn": return Kirigami.Theme.neutralTextColor;
        case "bad": return Kirigami.Theme.negativeTextColor;
        case "accent": return Kirigami.Theme.highlightColor;
        default: return Kirigami.Theme.disabledTextColor;
        }
    }

    implicitWidth: Math.round(Kirigami.Units.iconSizes.small * 0.8)
    implicitHeight: implicitWidth
    source: Qt.resolvedUrl("../../data/signs/state-" + tone + ".svg")
    isMask: true
    color: toneColor
}
