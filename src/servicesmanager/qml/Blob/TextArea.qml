import QtQuick
import org.kde.desktop as Desktop
import org.kde.kirigami as Kirigami
import Blob.Kit

Desktop.TextArea {
    id: control

    padding: Kirigami.Units.gridUnit * 0.6

    placeholderTextColor: Look.quiet(Kirigami.Theme.textColor, Kirigami.Theme.backgroundColor)

    background: FieldFill { control: control }
}
