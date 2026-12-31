import QtQuick
import org.kde.desktop as Desktop
import org.kde.kirigami as Kirigami
import Blob.Kit

Desktop.Drawer {
    id: control

    leftInset: edge === Qt.RightEdge ? Look.gap : 0
    rightInset: edge === Qt.LeftEdge ? Look.gap : 0
    leftPadding: leftInset
    rightPadding: rightInset

    background: Floating { radius: Look.islandRadius }
}
