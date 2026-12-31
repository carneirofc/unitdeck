import QtQuick
import org.kde.kirigami as Kirigami

Kirigami.Chip {
    id: chip

    property color tint: Kirigami.Theme.highlightColor

    implicitHeight: Math.max(implicitContentHeight + topPadding + bottomPadding, Math.round(Kirigami.Units.gridUnit * 1.5))
    leftPadding: Kirigami.Units.largeSpacing * 1.25
    rightPadding: Kirigami.Units.largeSpacing * 1.25 + (closable ? indicator.width : 0)
    verticalPadding: Kirigami.Units.smallSpacing / 2

    indicator: Item {
        visible: chip.closable
        width: Kirigami.Units.iconSizes.small + Kirigami.Units.smallSpacing
        height: chip.height
        x: chip.width - width - Kirigami.Units.smallSpacing * 1.5
        Rectangle {
            anchors.centerIn: parent
            width: Kirigami.Units.iconSizes.small + Kirigami.Units.smallSpacing
            height: width
            radius: Look.nested(Look.chipRadius, Look.ringWidth)
            color: Qt.alpha(chip.tint, over.hovered ? 0.35 : 0)
        }
        Kirigami.Icon {
            anchors.centerIn: parent
            width: Kirigami.Units.iconSizes.small
            height: width
            source: "window-close-symbolic"
            isMask: true
            color: Kirigami.Theme.textColor
        }
        HoverHandler { id: over }
        TapHandler { onTapped: chip.removed() }
        Accessible.role: Accessible.Button
        Accessible.name: Look.words.remove
        Accessible.onPressAction: chip.removed()
    }

    HoverHandler {
        enabled: chip.interactive
        cursorShape: Qt.PointingHandCursor
    }

    background: Rectangle {
        radius: Look.chipRadius
        color: Look.mix(Kirigami.Theme.backgroundColor, chip.tint,
                        chip.checked ? 0.45 : chip.down ? 0.4 : chip.hovered ? 0.28 : 0.16)
        border.width: chip.visualFocus ? Look.ringWidth : 0
        border.color: chip.tint
        Behavior on color { ColorAnimation { duration: Kirigami.Units.shortDuration } }
    }
}
