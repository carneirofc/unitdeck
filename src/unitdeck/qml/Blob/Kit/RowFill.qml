import QtQuick
import QtQuick.Templates as T
import org.kde.kirigami as Kirigami

Rectangle {
    id: fill

    required property T.AbstractButton control
    property bool chosen: false
    property bool soft: false
    property bool ringed: control.visualFocus

    radius: Look.rowRadius
    color: {
        if (chosen || control.down)
            return Qt.alpha(Kirigami.Theme.highlightColor, soft ? 0.18 : 1);
        return Qt.alpha(Kirigami.Theme.highlightColor, control.hovered || control.visualFocus ? 0.12 : 0);
    }
    border.width: ringed ? Look.ringWidth : 0
    border.color: Kirigami.Theme.highlightColor

    HoverHandler { parent: fill.control; cursorShape: Qt.PointingHandCursor }

    Behavior on color { ColorAnimation { duration: Kirigami.Units.shortDuration } }
}
