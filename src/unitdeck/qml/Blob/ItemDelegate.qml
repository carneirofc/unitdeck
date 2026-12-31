import QtQuick
import QtQuick.Layouts
import QtQuick.Templates as T
import org.kde.desktop as Desktop
import org.kde.kirigami as Kirigami
import Blob.Kit

Desktop.ItemDelegate {
    id: control

    readonly property color ink: highlighted || down
        ? Look.readableOn(Kirigami.Theme.highlightColor, Kirigami.Theme.textColor, Kirigami.Theme.backgroundColor)
        : enabled ? Kirigami.Theme.textColor : Kirigami.Theme.disabledTextColor

    contentItem: RowLayout {
        property alias truncated: label.truncated
        spacing: control.spacing

        Kirigami.Icon {
            Layout.preferredWidth: control.icon.width
            Layout.preferredHeight: control.icon.height
            visible: control.display !== T.AbstractButton.TextOnly && valid
            source: control.icon.name !== "" ? control.icon.name : control.icon.source
            color: control.ink
        }
        Desktop.Label {
            id: label
            Layout.fillWidth: true
            visible: control.display !== T.AbstractButton.IconOnly
            text: control.text
            font: control.font
            color: control.ink
            elide: Text.ElideRight
            Accessible.ignored: true
        }
    }

    background: RowFill { control: control; chosen: control.highlighted }
}
