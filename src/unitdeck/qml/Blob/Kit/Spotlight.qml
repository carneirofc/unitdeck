pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Templates as T
import org.kde.kirigami as Kirigami

Item {
    id: spot

    required property T.AbstractButton control
    property real radius: Look.controlRadius
    property color tint: Kirigami.Theme.highlightColor
    property real reach: Math.max(Kirigami.Units.gridUnit * 5, Math.min(width, height) * 1.4)
    property bool rim: true
    property bool active: control.enabled

    property real presence: active && hover.hovered ? 1 : 0
    property real spread: 1
    property point origin

    readonly property bool shaded: GraphicsInfo.api !== GraphicsInfo.Software && GraphicsInfo.api !== GraphicsInfo.Unknown

    Behavior on presence {
        NumberAnimation { duration: Kirigami.Units.longDuration; easing.type: Easing.OutCubic }
    }

    HoverHandler {
        id: hover
        parent: spot.control
        enabled: spot.active
        cursorShape: Qt.PointingHandCursor
    }

    Connections {
        target: spot.control
        enabled: spot.active && spot.shaded
        function onPressed(): void {
            spot.origin = Qt.point(spot.control.pressX, spot.control.pressY);
            ripple.restart();
        }
    }

    NumberAnimation {
        id: ripple
        target: spot
        property: "spread"
        from: 0
        to: 1
        duration: Kirigami.Units.veryLongDuration * 2
        easing.type: Easing.OutQuad
    }

    Loader {
        anchors.fill: parent
        active: spot.shaded && (spot.presence > 0 || ripple.running)
        sourceComponent: ShaderEffect {
            readonly property real presence: spot.presence
            readonly property real reach: spot.reach
            readonly property real rim: spot.rim ? 1 : 0
            readonly property color tint: spot.tint
            readonly property vector4d box: Qt.vector4d(width, height, spot.radius, Look.ringWidth / 2)
            readonly property vector4d wave: Qt.vector4d(spot.origin.x, spot.origin.y, spot.spread, Math.hypot(width, height))
            readonly property point pointer: hover.point.position
            fragmentShader: "shaders/spotlight.frag.qsb"
        }
    }
}
