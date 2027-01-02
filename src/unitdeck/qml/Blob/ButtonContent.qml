import QtQuick
import QtQuick.Layouts
import QtQuick.Templates as T
import org.kde.kirigami as Kirigami

Item {
    id: content

    required property T.AbstractButton control
    required property color ink
    required property string label
    property bool menuArrow: false

    readonly property bool stacked: control.display === T.AbstractButton.TextUnderIcon
    readonly property var picture: control.icon.name !== "" ? control.icon.name : control.icon.source
    readonly property bool pictured: picture.toString() !== "" && control.display !== T.AbstractButton.TextOnly
    readonly property bool worded: control.text !== ""
        && (control.display !== T.AbstractButton.IconOnly || !pictured)

    implicitWidth: grid.implicitWidth
    implicitHeight: grid.implicitHeight

    GridLayout {
        id: grid
        anchors.centerIn: parent
        width: Math.min(implicitWidth, parent.width)
        flow: content.stacked ? GridLayout.TopToBottom : GridLayout.LeftToRight
        rows: content.stacked ? 3 : 1
        columns: content.stacked ? 1 : 3
        columnSpacing: Kirigami.Units.smallSpacing * 1.5
        rowSpacing: Kirigami.Units.smallSpacing

        Kirigami.Icon {
            Layout.alignment: Qt.AlignCenter
            Layout.preferredWidth: content.control.icon.width
            Layout.preferredHeight: content.control.icon.height
            visible: content.pictured
            source: content.picture
            isMask: content.control.icon.name === "" || !Qt.colorEqual(content.ink, Kirigami.Theme.textColor)
            color: Qt.colorEqual(content.control.icon.color, "transparent") ? content.ink : content.control.icon.color
        }
        Text {
            Layout.fillWidth: true
            Layout.alignment: Qt.AlignCenter
            visible: content.worded
            text: content.label
            textFormat: Text.StyledText
            font: content.control.font
            color: content.ink
            elide: Text.ElideRight
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
            Accessible.ignored: true
        }
        Kirigami.Icon {
            Layout.alignment: Qt.AlignCenter
            Layout.preferredWidth: Kirigami.Units.iconSizes.small
            Layout.preferredHeight: Kirigami.Units.iconSizes.small
            visible: content.menuArrow && content.worded
            source: "arrow-down-symbolic"
            isMask: true
            color: content.ink
        }
    }
}
