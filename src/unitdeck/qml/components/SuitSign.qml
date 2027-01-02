import QtQuick
import org.kde.kirigami as Kirigami

Kirigami.Icon {
    property string suit: ""

    implicitWidth: Kirigami.Units.iconSizes.small
    implicitHeight: Kirigami.Units.iconSizes.small
    source: suit === "" ? "" : Qt.resolvedUrl("../../data/signs/" + suit + ".svg")
    isMask: true
    color: Kirigami.Theme.highlightColor
}
