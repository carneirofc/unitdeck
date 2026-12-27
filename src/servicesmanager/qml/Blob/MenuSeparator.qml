import QtQuick
import QtQuick.Templates as T
import org.kde.kirigami as Kirigami
import Blob.Kit

T.MenuSeparator {
    implicitWidth: implicitContentWidth + leftPadding + rightPadding
    implicitHeight: implicitContentHeight + topPadding + bottomPadding
    verticalPadding: Kirigami.Units.smallSpacing
    horizontalPadding: Kirigami.Units.largeSpacing

    contentItem: Rectangle {
        implicitHeight: Math.ceil(Look.ringWidth / 2)
        color: Qt.alpha(Kirigami.Theme.textColor, 0.12)
    }
}
