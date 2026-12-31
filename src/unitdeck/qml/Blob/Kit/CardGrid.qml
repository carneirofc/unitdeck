import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami

GridLayout {
    property real minimumCardWidth: Kirigami.Units.gridUnit * 15
    readonly property real room: parent?.width ?? 0

    Layout.fillWidth: true
    columns: Math.max(1, Math.floor((room + columnSpacing) / (minimumCardWidth + columnSpacing)))
    columnSpacing: Kirigami.Units.largeSpacing * 1.5
    rowSpacing: Kirigami.Units.largeSpacing * 1.5
    uniformCellWidths: true
}
