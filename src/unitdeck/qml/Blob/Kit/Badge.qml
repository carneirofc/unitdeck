import QtQuick
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

QQC2.Label {
    id: badge

    property string tone: "neutral"
    property bool dot: false

    readonly property color toneColor: {
        switch (tone) {
        case "good": return Kirigami.Theme.positiveTextColor;
        case "warn": return Kirigami.Theme.neutralTextColor;
        case "bad": return Kirigami.Theme.negativeTextColor;
        case "accent": return Kirigami.Theme.highlightColor;
        default: return Kirigami.Theme.disabledTextColor;
        }
    }

    visible: text !== ""
    textFormat: Text.PlainText
    font: Kirigami.Theme.smallFont
    readonly property color ground: Look.mix(Kirigami.Theme.backgroundColor, toneColor, 0.18)
    color: tone === "neutral" ? Look.mix(Kirigami.Theme.backgroundColor, Kirigami.Theme.textColor, 0.75)
                              : Look.legible(toneColor, ground, Kirigami.Theme.textColor)
    topPadding: Look.ringWidth
    bottomPadding: Look.ringWidth
    leftPadding: Kirigami.Units.largeSpacing + (dot ? Kirigami.Units.largeSpacing + Kirigami.Units.smallSpacing : 0)
    rightPadding: Kirigami.Units.largeSpacing
    verticalAlignment: Text.AlignVCenter
    background: Rectangle {
        radius: Look.chipRadius
        color: badge.ground
        Rectangle {
            visible: badge.dot
            x: Kirigami.Units.largeSpacing
            anchors.verticalCenter: parent.verticalCenter
            width: Kirigami.Units.largeSpacing
            height: width
            radius: width / 2
            color: badge.toneColor
        }
    }
    Accessible.name: text
}
