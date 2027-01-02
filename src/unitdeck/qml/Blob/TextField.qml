import QtQuick
import org.kde.desktop as Desktop
import org.kde.kirigami as Kirigami
import Blob.Kit

Desktop.TextField {
    id: control

    topPadding: Kirigami.Units.smallSpacing
    bottomPadding: Kirigami.Units.smallSpacing
    leftPadding: Kirigami.Units.gridUnit * 0.7
    rightPadding: Kirigami.Units.gridUnit * 0.7

    placeholderTextColor: Look.quiet(Kirigami.Theme.textColor, Kirigami.Theme.backgroundColor)

    background: FieldFill { control: control }
}
