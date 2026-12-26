import QtQuick
import QtQuick.Templates as T
import org.kde.kirigami as Kirigami

T.ToolBar {
    implicitWidth: implicitContentWidth + leftPadding + rightPadding
    implicitHeight: implicitContentHeight + topPadding + bottomPadding
    horizontalPadding: Kirigami.Units.gridUnit
    verticalPadding: Kirigami.Units.smallSpacing
    spacing: Kirigami.Units.smallSpacing
}
