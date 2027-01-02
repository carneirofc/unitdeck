import QtQuick
import QtQuick.Templates as T
import org.kde.kirigami as Kirigami
import Blob.Kit

Rectangle {
    id: fill

    required property T.AbstractButton control
    property bool quiet: false
    property bool strong: false
    property bool round: false

    readonly property color accent: Kirigami.Theme.highlightColor
    readonly property real presence: control.down ? 0.42 : control.hovered ? 0.3 : 0.18
    readonly property color ink: strong && control.enabled
        ? Look.readableOn(accent, Kirigami.Theme.textColor, Kirigami.Theme.backgroundColor)
        : control.enabled ? Kirigami.Theme.textColor : Kirigami.Theme.disabledTextColor

    radius: round ? height / 2 : control.down ? Look.controlRadius * 0.6 : Look.controlRadius
    color: {
        if (strong)
            return !control.enabled ? Qt.alpha(accent, 0.25)
                 : Look.mix(accent, Kirigami.Theme.backgroundColor, control.down ? 0.2 : control.hovered ? 0.1 : 0);
        if (quiet)
            return Qt.alpha(Look.wash, !control.enabled ? 0 : control.down ? 0.32 : control.hovered ? 0.18 : 0);
        return Qt.alpha(Look.wash, control.enabled ? presence : 0.08);
    }

    Behavior on radius {
        NumberAnimation { duration: Kirigami.Units.longDuration; easing.type: Easing.OutBack }
    }
    Behavior on color { ColorAnimation { duration: Kirigami.Units.shortDuration } }

    Spotlight {
        anchors.fill: parent
        control: fill.control
        radius: fill.radius
        tint: fill.strong ? fill.ink : fill.accent
        rim: !fill.strong
    }
    Rectangle {
        anchors.fill: parent
        anchors.margins: -Look.ringWidth * 2
        visible: fill.control.visualFocus
        radius: fill.radius + Look.ringWidth * 2
        color: "transparent"
        border.width: Look.ringWidth
        border.color: fill.accent
    }
}
