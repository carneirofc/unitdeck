import QtQuick
import org.kde.desktop as Desktop
import org.kde.kirigami as Kirigami

Desktop.CheckBox {
    id: control

    spacing: Kirigami.Units.largeSpacing

    HoverHandler { cursorShape: Qt.PointingHandCursor }

    indicator: CheckMark {
        control: control
        x: !control.contentItem || control.contentItem.width <= 0
            ? control.leftPadding + (control.availableWidth - width) / 2
            : control.mirrored ? control.width - width - control.rightPadding : control.leftPadding
        y: control.topPadding + ((control.contentItem as Text)?.lineCount > 1
            ? 0 : Math.round((control.availableHeight - height) / 2))
    }
}
