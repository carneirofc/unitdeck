import QtQuick
import QtQuick.Templates as T
import org.kde.kirigami as Kirigami

T.ScrollView {
    id: control

    readonly property real barRoom: T.ScrollBar.vertical.policy === T.ScrollBar.AlwaysOff ? 0 : T.ScrollBar.vertical.width

    clip: true
    implicitWidth: contentWidth + leftPadding + rightPadding
    implicitHeight: contentHeight + topPadding + bottomPadding
    leftPadding: mirrored ? barRoom : 0
    rightPadding: mirrored ? 0 : barRoom

    data: Kirigami.WheelHandler {
        target: control.contentItem
    }

    T.ScrollBar.vertical: ScrollBar {
        parent: control
        z: 1
        x: control.mirrored ? 0 : control.width - width
        y: control.topPadding
        height: control.availableHeight
        active: control.T.ScrollBar.horizontal.active
    }
    T.ScrollBar.horizontal: ScrollBar {
        parent: control
        z: 1
        x: control.leftPadding
        y: control.height - height
        width: control.availableWidth
        active: control.T.ScrollBar.vertical.active
    }
}
