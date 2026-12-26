import QtQuick
import org.kde.kirigami as Kirigami
import Blob.Kit

Rectangle {
    id: fill

    required property Item control
    property bool active: control.activeFocus

    implicitHeight: Look.controlHeight
    radius: Look.controlRadius
    color: Look.mix(Kirigami.Theme.backgroundColor, Kirigami.Theme.highlightColor,
                    !control.enabled ? 0.04 : active ? 0.06 : control.hovered ? 0.16 : 0.1)
    border.width: active ? Look.ringWidth : 0
    border.color: Kirigami.Theme.highlightColor

    Behavior on color { ColorAnimation { duration: Kirigami.Units.shortDuration } }
}
