import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami

Item {
    id: card

    default property alias delegates: column.data
    property real maximumWidth: Kirigami.Units.gridUnit * 40
    readonly property real side: Math.max(Kirigami.Units.gridUnit, (width - maximumWidth) / 2)

    Kirigami.Theme.colorSet: Kirigami.Theme.View
    Kirigami.Theme.inherit: false

    Layout.fillWidth: true
    implicitWidth: column.implicitWidth + Kirigami.Units.gridUnit * 2
    implicitHeight: column.implicitHeight

    Rectangle {
        anchors.fill: column
        radius: Look.cardRadius
        color: Look.mix(Kirigami.Theme.backgroundColor, Kirigami.Theme.highlightColor, 0.09)
    }

    ColumnLayout {
        id: column

        readonly property real _cornerRadius: Look.cardRadius
        readonly property list<Item> _shown: visibleChildren.filter(child => child.height !== 0)
        readonly property Item _firstVisibleItem: _shown[0] ?? null
        readonly property Item _lastVisibleItem: _shown[_shown.length - 1] ?? null

        x: card.side
        width: card.width - card.side * 2
        spacing: 0
    }
}
