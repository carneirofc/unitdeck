import QtQuick
import org.kde.kirigami as Kirigami

Item {
    id: root

    property string source: ""
    property string seedText: source
    property color tone: Kirigami.Theme.highlightColor
    property bool lively: false
    property bool filled: false
    property real iconSize: Kirigami.Units.iconSizes.smallMedium
    property bool plain: true

    readonly property color fill: Look.mix(Kirigami.Theme.backgroundColor, tone, filled ? 1 : 0.22)

    implicitWidth: Math.round(iconSize * 1.9)
    implicitHeight: implicitWidth

    BlobShape {
        anchors.fill: parent
        seed: Look.seedOf(root.seedText)
        color: root.fill
        rotation: root.lively ? 60 : 0
        scale: root.lively ? 1.08 : 1
        Behavior on rotation {
            NumberAnimation { duration: Kirigami.Units.veryLongDuration; easing.type: Easing.OutBack }
        }
        Behavior on scale {
            NumberAnimation { duration: Kirigami.Units.longDuration; easing.type: Easing.OutBack }
        }
        Behavior on color { ColorAnimation { duration: Kirigami.Units.shortDuration } }
    }
    Kirigami.Icon {
        anchors.centerIn: parent
        width: root.iconSize
        height: root.iconSize
        source: root.source
        isMask: root.plain
        color: root.plain
            ? (root.filled ? Look.readableOn(root.fill, Kirigami.Theme.textColor, Kirigami.Theme.backgroundColor)
                           : root.tone)
            : "transparent"
    }
}
