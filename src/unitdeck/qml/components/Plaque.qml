import QtQuick
import org.kde.kirigami as Kirigami
import Blob.Kit as Kit

Rectangle {
    id: plaque

    property color stock: Kirigami.Theme.backgroundColor
    default property alias content: face.data

    implicitWidth: Math.round(Kirigami.Units.iconSizes.small * 1.9)
    implicitHeight: implicitWidth
    radius: width / 2
    color: stock

    Rectangle {
        id: face
        anchors.fill: parent
        anchors.margins: Kit.Look.ringWidth
        radius: width / 2
        color: plaque.stock
        border.width: Math.max(1, Kit.Look.ringWidth * 0.75)
        border.color: Kit.Look.legible(Kirigami.Theme.highlightColor, plaque.stock, Kirigami.Theme.textColor)
    }
}
