import QtQuick
import org.kde.desktop as Desktop
import org.kde.kirigami as Kirigami
import Blob.Kit

Desktop.MenuItem {
    id: control

    horizontalPadding: Kirigami.Units.largeSpacing
    verticalPadding: Kirigami.Units.smallSpacing * 1.5
    implicitHeight: Math.max(implicitContentHeight + topPadding + bottomPadding, Look.controlHeight)

    HoverHandler { cursorShape: Qt.PointingHandCursor }

    indicator: CheckMark {
        x: control.mirrored ? control.width - width - control.rightPadding : control.leftPadding
        y: control.topPadding + (control.availableHeight - height) / 2
        visible: control.checkable
        control: control
        round: control.autoExclusive
    }

    background: Rectangle {
        implicitWidth: Kirigami.Units.gridUnit * 10
        radius: Look.rowRadius
        color: control.down ? Kirigami.Theme.highlightColor
             : Qt.alpha(Kirigami.Theme.highlightColor, control.highlighted ? 0.24 : 0)
    }
}
