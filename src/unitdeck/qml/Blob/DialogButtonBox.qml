import QtQuick
import org.kde.desktop as Desktop
import org.kde.kirigami as Kirigami

Desktop.DialogButtonBox {
    spacing: Kirigami.Units.largeSpacing
    delegate: Button {}
    background: null
}
