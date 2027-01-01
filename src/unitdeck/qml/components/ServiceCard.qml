pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import Blob.Kit as Kit

ServiceButton {
    id: card

    property bool landscape: false
    property url frames

    readonly property real leaf: landscape ? Math.round(height / 1.4) : width
    readonly property real edge: Math.round(leaf * 0.028)
    readonly property real border: Math.round(leaf * 0.058)
    readonly property real inset: Math.round(leaf * 0.078)

    property real dealt: 1
    readonly property bool bad: tone === "bad"
    property bool born: false
    Component.onCompleted: born = true
    onKeyChanged: motion.item?.settle()
    onBadChanged: {
        if (!born || !visible || !Kit.Look.moving)
            return;
        moving = true;
        motion.item.turnOver();
    }

    opacity: Math.min(1, dealt * 2)
    transform: Matrix4x4 { matrix: motion.item?.pose ?? Qt.matrix4x4() }

    background: Rectangle {
        radius: Kit.Look.cardRadius
        color: card.stock
        border.width: card.ringed ? Kit.Look.ringWidth * 1.5 : 1
        border.color: card.rim
    }

    contentItem: Item {
        ArtPicture {
            id: painting
            x: card.border
            y: card.border
            width: card.leaf - card.border * 2
            height: card.height - card.border - (card.landscape ? card.border : plate.resting + card.edge)
            clip: height * ratio < width
            pictures: card.pictures
            gallery: card.gallery
            slot: card.suit
            face: card.face
            rotation: card.bad !== (motion.item?.early ?? false) ? 180 : 0
            opacity: card.tone === "neutral" ? 0.42 : 1
        }

        Rectangle {
            id: plate
            readonly property real line: Kirigami.Units.gridUnit
            readonly property real resting: Math.round(title.implicitHeight / title.lineCount + band.height + card.inset + line * 0.7)
            readonly property real rise: more.active ? more.height : 0
            x: card.landscape ? card.leaf : card.edge
            y: parent.height - card.edge - height
            width: card.width - card.edge - x
            height: card.landscape ? card.height - card.edge * 2 : Math.round(title.implicitHeight + rise + band.height + card.inset + line * 0.7) - card.edge
            color: card.stock
            clip: growing.running
            Behavior on height {
                enabled: card.open || growing.running
                NumberAnimation { id: growing; duration: Kirigami.Units.longDuration; easing.type: Easing.OutCubic }
            }

            QQC2.Label {
                id: title
                x: card.inset
                y: plate.line * (card.landscape ? 0.6 : 0.3)
                width: parent.width - x * 2 - (card.landscape && corner.active ? corner.width : 0)
                text: card.name
                textFormat: Text.PlainText
                font.weight: Font.DemiBold
                wrapMode: Text.Wrap
                maximumLineCount: 2
                elide: Text.ElideRight
            }
            Loader {
                id: more
                active: card.open || card.landscape
                x: title.x
                y: title.y + title.height
                width: title.width
                sourceComponent: details
            }
        }
        StateBand {
            id: band
            x: plate.x - card.edge + card.inset
            y: parent.height - card.inset - height
            width: parent.width - card.inset - x
            tone: card.tone
            text: card.statusText
            note: card.scopeText
        }
        CardFrame {
            id: gilding
            width: card.leaf
            height: parent.height
            suit: card.suit
            frames: card.frames
        }
        Plaque {
            x: card.inset
            y: card.inset
            stock: card.stock
            SuitSign {
                anchors.centerIn: parent
                width: Math.round(parent.width * 0.6)
                height: width
                suit: card.suit
                color: parent.border.color
            }
        }
        Loader {
            id: corner
            active: card.pinned || card.busy
            visible: active
            x: parent.width - card.inset - width
            y: card.inset
            sourceComponent: Plaque {
                stock: card.stock
                Kirigami.Icon {
                    anchors.centerIn: parent
                    width: Math.round(parent.width * 0.62)
                    height: width
                    visible: !card.busy
                    source: "pin"
                    isMask: true
                    color: parent.border.color
                    Accessible.name: i18n("Pinned")
                }
                QQC2.BusyIndicator {
                    anchors.fill: parent
                    running: card.busy
                    visible: running
                    Accessible.name: i18n("Working…")
                }
            }
        }
    }

    Loader {
        id: motion
        parent: card.contentItem
        anchors.fill: parent
        active: card.near || card.moving || card.dealt < 1
        sourceComponent: CardMotion {
            button: card
            metalwork: gilding
            dealt: card.dealt
            leaf: card.leaf
            paint: Qt.rect(painting.x, painting.y, painting.width, Math.min(painting.height, (card.landscape ? card.height : plate.y) - painting.y))
        }
    }
    Component {
        id: details
        Column {
            spacing: Kirigami.Units.smallSpacing
            bottomPadding: Kirigami.Units.smallSpacing
            QQC2.Label {
                width: parent.width
                text: card.description
                textFormat: Text.PlainText
                font: Kirigami.Theme.smallFont
                color: Kit.Look.quiet(Kirigami.Theme.textColor, card.stock)
                wrapMode: Text.Wrap
                maximumLineCount: 3
                elide: Text.ElideRight
            }
            UnitControls {
                id: buttons
                x: -Math.round((Kit.Look.controlHeight - Kirigami.Units.iconSizes.smallMedium) / 2)
                canStart: card.canStart
                canStop: card.canStop
                canRestart: card.canRestart
                enabled: !card.busy
                tabStops: card.tabStops
                onRequested: verb => card.actionRequested(verb)
                onHeldChanged: card.held = held
                Component.onCompleted: card.controls = this
                Component.onDestruction: if (card) { card.held = false; card.controls = null; }
            }
        }
    }
}
