import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import Blob.Kit as Kit

RowLayout {
    id: section

    property string text: ""

    spacing: Kirigami.Units.largeSpacing
    Kirigami.Heading {
        Layout.maximumWidth: section.width
        text: section.text
        textFormat: Text.PlainText
        level: 2
        font.family: Kit.Look.displayFont
        font.weight: Font.DemiBold
        elide: Text.ElideRight
    }
    Rectangle {
        Layout.fillWidth: true
        implicitHeight: 1
        color: Qt.alpha(Kirigami.Theme.highlightColor, 0.35)
    }
}
