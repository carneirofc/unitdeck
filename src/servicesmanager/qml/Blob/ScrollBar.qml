import QtQuick
import QtQuick.Templates as T
import org.kde.kirigami as Kirigami

T.ScrollBar {
    id: control

    readonly property bool needed: policy === T.ScrollBar.AlwaysOn || size < 0.999
    readonly property bool awake: needed && (hovered || pressed)

    implicitWidth: orientation === Qt.Vertical ? Kirigami.Units.largeSpacing * 1.5 : Kirigami.Units.gridUnit
    implicitHeight: orientation === Qt.Vertical ? Kirigami.Units.gridUnit : Kirigami.Units.largeSpacing * 1.5
    padding: Kirigami.Units.smallSpacing / 2
    hoverEnabled: true
    interactive: !Kirigami.Settings.tabletMode
    minimumSize: Math.min(0.9, Kirigami.Units.gridUnit * 2 / Math.max(1, orientation === Qt.Vertical ? height : width))
    visible: policy !== T.ScrollBar.AlwaysOff

    contentItem: Item {
        opacity: control.needed ? 1 : 0
        Rectangle {
            property real slim: control.awake ? 1 : 0.55
            anchors.right: control.orientation === Qt.Vertical && !control.mirrored ? parent.right : undefined
            anchors.bottom: control.orientation === Qt.Vertical ? undefined : parent.bottom
            width: control.orientation === Qt.Vertical ? parent.width * slim : parent.width
            height: control.orientation === Qt.Vertical ? parent.height : parent.height * slim
            radius: Math.min(width, height) / 2
            color: Qt.alpha(Kirigami.Theme.highlightColor, control.pressed ? 0.9 : control.awake ? 0.7 : 0.35)
            Behavior on slim { NumberAnimation { duration: Kirigami.Units.longDuration; easing.type: Easing.OutBack } }
            Behavior on color { ColorAnimation { duration: Kirigami.Units.shortDuration } }
        }
    }
}
