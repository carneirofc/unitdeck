pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import Blob.Kit as Kit

ServiceButton {
    id: tile

    readonly property real edge: Kit.Look.ringWidth * 1.5
    readonly property real pad: Kirigami.Units.smallSpacing * 2
    readonly property string hidden: [title.truncated ? tile.name : "",
        note.visible && !note.truncated ? "" : tile.description].filter(text => text !== "").join("\n")

    background: Rectangle {
        radius: Kit.Look.controlRadius
        color: tile.near ? Kit.Look.mix(tile.stock, Kit.Look.wash, 0.1) : tile.stock
        border.width: tile.ringed ? tile.edge : 1
        border.color: tile.rim
    }

    contentItem: Item {
        ArtPicture {
            id: leaf
            x: tile.edge
            y: tile.edge
            width: Math.round(height * ratio)
            height: parent.height - tile.edge * 2
            pictures: tile.pictures
            gallery: tile.gallery
            slot: tile.suit
            face: tile.face
            rotation: tile.tone === "bad" ? 180 : 0
            opacity: tile.tone === "neutral" ? 0.42 : 1
        }
        Plaque {
            id: badge
            x: leaf.x + leaf.width - Math.round(width * 0.45)
            anchors.verticalCenter: parent.verticalCenter
            width: Math.round(Kirigami.Units.iconSizes.small * 1.5)
            height: width
            stock: tile.stock
            SuitSign {
                anchors.centerIn: parent
                width: Math.round(parent.width * 0.62)
                height: width
                suit: tile.suit
                color: parent.border.color
            }
        }
        QQC2.Label {
            id: title
            x: badge.x + badge.width + tile.pad
            y: Math.round(parent.height * 0.27 - height / 2)
            width: (corner.active ? corner.x : parent.width) - x - tile.pad
            text: tile.name
            textFormat: Text.PlainText
            font.weight: Font.DemiBold
            elide: Text.ElideRight
        }
        StateBand {
            id: band
            x: title.x
            y: Math.round(parent.height * 0.71 - height / 2)
            width: Math.min(implicitWidth, (more.active ? more.x : parent.width - tile.pad) - x)
            tone: tile.tone
            text: tile.statusText
        }
        QQC2.Label {
            id: note
            readonly property real room: (more.active ? more.x : parent.width - tile.pad) - x
            anchors.verticalCenter: band.verticalCenter
            x: band.x + band.width + tile.pad
            width: Math.max(0, room)
            visible: more.active ? room > Kirigami.Units.gridUnit * 5 : implicitWidth <= room
            horizontalAlignment: more.active ? Text.AlignLeft : Text.AlignRight
            elide: Text.ElideRight
            text: more.active ? tile.description : tile.scopeText
            textFormat: Text.PlainText
            font: Kirigami.Theme.smallFont
            color: Kit.Look.quiet(Kirigami.Theme.textColor, tile.stock)
        }
        Loader {
            id: corner
            active: tile.pinned || tile.busy
            visible: active
            anchors.verticalCenter: title.verticalCenter
            x: parent.width - tile.pad - width
            width: Kirigami.Units.iconSizes.small
            height: width
            sourceComponent: tile.busy ? working : pin
        }
        Loader {
            id: more
            active: tile.open
            x: parent.width - tile.edge - width
            y: parent.height - tile.edge - height
            sourceComponent: details
        }
        Loader {
            anchors.fill: parent
            active: Kit.Look.motion > 0 && (tile.near || tile.moving)
            sourceComponent: Sheen {
                button: tile
                metalwork: leaf.image
                metal: false
                leaf: width
                paint: Qt.rect(leaf.x, leaf.y, leaf.width, leaf.height)
                onPresenceChanged: tile.moving = presence > 0
            }
        }
        Loader {
            anchors.fill: parent
            active: tile.open && tile.hidden !== ""
            sourceComponent: Item {
                QQC2.ToolTip.text: tile.hidden
                QQC2.ToolTip.visible: tile.near
                QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
            }
        }
    }

    Component {
        id: pin
        Kirigami.Icon {
            source: "pin"
            isMask: true
            color: Kit.Look.legible(Kirigami.Theme.highlightColor, tile.stock, Kirigami.Theme.textColor)
            Accessible.name: i18n("Pinned")
        }
    }
    Component {
        id: working
        QQC2.BusyIndicator { Accessible.name: i18n("Working…") }
    }
    Component {
        id: details
        UnitControls {
            canStart: tile.canStart
            canStop: tile.canStop
            canRestart: tile.canRestart
            enabled: !tile.busy
            tabStops: tile.tabStops
            onRequested: verb => tile.actionRequested(verb)
            onHeldChanged: tile.held = held
            Component.onCompleted: tile.controls = this
            Component.onDestruction: if (tile) { tile.held = false; tile.controls = null; }
        }
    }
}
