import QtQuick
import QtQuick.Templates as T
import org.kde.kirigami as Kirigami

T.AbstractButton {
    id: card

    property bool interactive: true
    property bool highlighted: false
    property color tint: Kirigami.Theme.highlightColor
    property bool tinted: false
    property bool tilts: false

    readonly property color ground: Look.mix(Kirigami.Theme.backgroundColor, tinted ? tint : Look.wash, tinted ? 0.18 : 0.09)
    readonly property bool lit: interactive && (hovered || visualFocus)

    Kirigami.Theme.colorSet: Kirigami.Theme.View
    Kirigami.Theme.inherit: false

    implicitWidth: implicitContentWidth + leftPadding + rightPadding
    implicitHeight: implicitContentHeight + topPadding + bottomPadding
    padding: Kirigami.Units.gridUnit * 0.75
    hoverEnabled: interactive
    focusPolicy: interactive ? Qt.StrongFocus : Qt.NoFocus
    scale: tilts && down ? 0.97 : 1

    Behavior on scale {
        NumberAnimation { duration: Kirigami.Units.shortDuration; easing.type: Easing.OutCubic }
    }

    Keys.onReturnPressed: event => {
        event.accepted = interactive;
        if (interactive)
            click();
    }

    HoverHandler { id: over; enabled: card.interactive && card.tilts }

    transform: [
        Rotation {
            origin { x: card.width / 2; y: card.height / 2 }
            axis { x: 1; y: 0; z: 0 }
            angle: over.hovered ? (0.5 - over.point.position.y / card.height) * 9 : 0
            Behavior on angle { SpringAnimation { spring: 4; damping: 0.4; epsilon: 0.05 } }
        },
        Rotation {
            origin { x: card.width / 2; y: card.height / 2 }
            axis { x: 0; y: 1; z: 0 }
            angle: over.hovered ? (over.point.position.x / card.width - 0.5) * 9 : 0
            Behavior on angle { SpringAnimation { spring: 4; damping: 0.4; epsilon: 0.05 } }
        }
    ]

    background: Kirigami.ShadowedRectangle {
        shadow {
            size: card.lit ? Kirigami.Units.gridUnit : 0
            yOffset: Kirigami.Units.smallSpacing
            color: Qt.rgba(0, 0, 0, 0.3)
        }
        radius: Look.cardRadius
        color: card.highlighted ? Look.mix(card.ground, card.tint, 0.22)
             : card.lit ? Look.mix(card.ground, card.tint, 0.06) : card.ground
        border.width: card.visualFocus || card.highlighted ? Look.ringWidth : 0
        border.color: card.tint
        Behavior on color { ColorAnimation { duration: Kirigami.Units.shortDuration } }

        Spotlight {
            anchors.fill: parent
            control: card
            active: card.interactive && card.enabled
            radius: Look.cardRadius
            tint: card.tint
            reach: Math.max(card.width, card.height) * 0.75
        }
    }
}
