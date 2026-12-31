import QtQuick
import org.kde.desktop as Desktop
import org.kde.kirigami as Kirigami
import Blob.Kit

Desktop.Switch {
    id: control

    spacing: Kirigami.Units.largeSpacing

    HoverHandler { cursorShape: Qt.PointingHandCursor }

    indicator: Rectangle {
        id: track
        readonly property real rim: Math.round(height * 0.14)
        implicitHeight: Math.round(Kirigami.Units.gridUnit * 1.35)
        implicitWidth: Math.round(implicitHeight * 1.75)
        x: !control.contentItem || control.contentItem.width <= 0
            ? control.leftPadding + (control.availableWidth - width) / 2
            : control.mirrored ? control.width - width - control.rightPadding : control.leftPadding
        y: control.topPadding + Math.round((control.availableHeight - height) / 2)
        radius: height / 2
        opacity: control.enabled ? 1 : 0.4
        color: control.checked ? Kirigami.Theme.highlightColor : Qt.alpha(Look.wash, control.hovered ? 0.24 : 0.14)
        border.width: control.visualFocus ? Look.ringWidth : 0
        border.color: Kirigami.Theme.textColor
        Behavior on color { ColorAnimation { duration: Kirigami.Units.shortDuration } }

        Rectangle {
            id: thumb
            readonly property real full: track.height - track.rim * 2
            height: control.checked || control.down ? full : full * 0.7
            width: control.down ? height * 1.35 : height
            radius: height / 2
            anchors.verticalCenter: parent.verticalCenter
            x: track.rim + (full - height) / 2
                + control.visualPosition * (track.width - track.rim * 2 - (full - height) - width)
            color: control.checked
                ? Look.readableOn(Kirigami.Theme.highlightColor, Kirigami.Theme.textColor, Kirigami.Theme.backgroundColor)
                : Look.mix(Kirigami.Theme.backgroundColor, Kirigami.Theme.textColor, 0.65)
            Behavior on x {
                enabled: !control.down
                NumberAnimation { duration: Kirigami.Units.longDuration; easing.type: Easing.OutBack }
            }
            Behavior on height { NumberAnimation { duration: Kirigami.Units.shortDuration } }
            Behavior on width { NumberAnimation { duration: Kirigami.Units.shortDuration } }
        }
    }
}
