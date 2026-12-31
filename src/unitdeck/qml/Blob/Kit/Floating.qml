import QtQuick
import org.kde.kirigami as Kirigami

Kirigami.ShadowedRectangle {
    Kirigami.Theme.colorSet: Kirigami.Theme.View
    Kirigami.Theme.inherit: false
    radius: Look.cardRadius
    color: Look.mix(Kirigami.Theme.backgroundColor, Kirigami.Theme.highlightColor, 0.09)
    shadow {
        size: Kirigami.Units.gridUnit * 1.5
        yOffset: Kirigami.Units.smallSpacing
        color: Qt.rgba(0, 0, 0, 0.35)
    }
}
