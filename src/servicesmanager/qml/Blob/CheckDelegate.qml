import QtQuick
import org.kde.desktop as Desktop
import Blob.Kit

Desktop.CheckDelegate {
    id: control

    indicator: CheckMark {
        control: control
        x: control.mirrored ? control.width - width - control.horizontalPadding : control.horizontalPadding
        y: control.topPadding + (control.availableHeight - height) / 2
    }
    background: RowFill { control: control; chosen: control.highlighted }
}
