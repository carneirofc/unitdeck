import QtQuick
import org.kde.desktop as Desktop
import Blob.Kit
import org.kde.kirigami as Kirigami

Desktop.Menu {
    horizontalPadding: Kirigami.Units.smallSpacing * 1.5
    verticalPadding: Kirigami.Units.smallSpacing * 1.5

    delegate: MenuItem {}

    background: Floating { implicitWidth: Kirigami.Units.gridUnit * 10 }
}
