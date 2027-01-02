import QtQuick
import org.kde.desktop as Desktop
import Blob.Kit
import org.kde.kirigami as Kirigami

Desktop.ToolTip {
    horizontalPadding: Kirigami.Units.largeSpacing
    verticalPadding: Kirigami.Units.smallSpacing
    background: Floating { radius: Look.controlRadius }
}
