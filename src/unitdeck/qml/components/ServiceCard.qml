pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Templates as T
import org.kde.kirigami as Kirigami
import Blob.Kit as Kit

T.AbstractButton {
    id: card

    required property string key
    required property string title
    required property string description
    required property string scopeText
    required property string statusText
    required property string tone
    required property string suit
    required property string originText
    required property bool pinned
    required property bool busy
    required property bool canStart
    required property bool canStop
    required property bool canRestart

    property bool tabStops: true
    property bool highlighted: false
    property bool chosen: false
    property var pictures: ({})
    property QtObject gallery: null
    property bool plain: false

    readonly property var controls: more.item?.controls ?? null
    property bool held: false
    readonly property bool near: enabled && (hovered || activeFocus || highlighted || held)
    readonly property color stock: Kit.Look.mix(Kirigami.Theme.backgroundColor, Kit.Look.wash, 0.07)
    readonly property real edge: Math.round(width * 0.028)
    readonly property real inset: Math.round(width * 0.068)
    readonly property bool ringed: visualFocus || highlighted || chosen

    signal activated()
    signal menuRequested()
    signal actionRequested(string verb)

    function dropPress(): void {
        if (card.pressed || (controls?.pressed ?? false)) {
            enabled = false;
            enabled = true;
        }
    }

    Kirigami.Theme.colorSet: Kirigami.Theme.View
    Kirigami.Theme.inherit: false
    hoverEnabled: true
    focusPolicy: tabStops ? Qt.StrongFocus : Qt.NoFocus
    Keys.onReturnPressed: click()
    Keys.onEnterPressed: click()
    Keys.onMenuPressed: event => {
        event.accepted = tabStops;
        if (tabStops)
            menuRequested();
    }
    onClicked: activated()
    Accessible.name: card.title
    Accessible.description: i18n("%1, %2, %3, %4", statusText, scopeText, originText, description)

    HoverHandler { cursorShape: Qt.PointingHandCursor }
    TapHandler {
        acceptedButtons: Qt.RightButton
        onTapped: card.menuRequested()
    }
    TapHandler {
        acceptedDevices: PointerDevice.TouchScreen
        onLongPressed: card.menuRequested()
    }

    transform: Translate {
        y: card.near ? -Kirigami.Units.smallSpacing : 0
        Behavior on y { NumberAnimation { duration: Kirigami.Units.longDuration; easing.type: Easing.OutCubic } }
    }

    background: Rectangle {
        radius: Kit.Look.cardRadius
        color: card.stock
        border.width: card.ringed ? Kit.Look.ringWidth * 1.5 : 1
        border.color: card.ringed ? Kirigami.Theme.highlightColor
            : card.tone === "bad" ? Kirigami.Theme.negativeTextColor
            : Kit.Look.mix(card.stock, Kirigami.Theme.textColor, 0.16)
    }

    contentItem: Item {
        ArtPicture {
            x: card.edge
            y: card.edge
            width: card.width - card.edge * 2
            height: card.height - card.edge - plate.resting
            clip: height * ratio < width
            pictures: card.pictures
            gallery: card.gallery
            slot: card.suit
            rotation: card.tone === "bad" ? 180 : 0
            opacity: card.tone === "neutral" ? 0.42 : 1
        }

        Rectangle {
            id: plate
            readonly property real line: Kirigami.Units.gridUnit
            readonly property real resting: Math.round(title.implicitHeight / title.lineCount + band.height + card.inset + line * 0.7)
            readonly property real rise: more.active ? more.height : 0
            x: card.edge
            y: parent.height - card.edge - height
            width: card.width - card.edge * 2
            height: Math.round(title.implicitHeight + rise + band.height + card.inset + line * 0.7) - card.edge
            color: card.stock
            clip: growing.running
            Behavior on height {
                enabled: card.near || growing.running
                NumberAnimation { id: growing; duration: Kirigami.Units.longDuration; easing.type: Easing.OutCubic }
            }

            QQC2.Label {
                id: title
                x: card.inset
                y: plate.line * 0.3
                width: parent.width - x * 2
                text: card.title.replace(/\.service$/, "")
                textFormat: Text.PlainText
                font.weight: Font.DemiBold
                wrapMode: Text.Wrap
                maximumLineCount: 2
                elide: Text.ElideRight
            }
            Loader {
                id: more
                active: card.near
                x: title.x
                y: title.y + title.height
                width: title.width
                sourceComponent: details
            }
        }
        StateBand {
            id: band
            x: card.inset
            y: parent.height - card.inset - height
            width: parent.width - x * 2
            tone: card.tone
            text: card.statusText
            note: card.scopeText
        }
        CardFrame {
            anchors.fill: parent
            suit: card.suit
            plain: card.plain
        }
        Rectangle {
            x: card.inset
            y: card.inset
            width: Math.round(Kirigami.Units.iconSizes.small * 1.7)
            height: width
            radius: width / 2
            color: card.stock
            border.width: 1
            border.color: Kirigami.Theme.highlightColor
            SuitSign {
                anchors.centerIn: parent
                width: Math.round(parent.width * 0.56)
                height: width
                suit: card.suit
            }
        }
        Loader {
            active: card.pinned || card.busy
            visible: active
            x: parent.width - card.inset - width
            y: card.inset
            sourceComponent: Rectangle {
                implicitWidth: Math.round(Kirigami.Units.iconSizes.small * 1.7)
                implicitHeight: implicitWidth
                radius: width / 2
                color: card.stock
                Kirigami.Icon {
                    anchors.centerIn: parent
                    width: Kirigami.Units.iconSizes.small
                    height: width
                    visible: !card.busy
                    source: "pin"
                    isMask: true
                    color: Kirigami.Theme.highlightColor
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

    Component {
        id: details
        Column {
            readonly property alias controls: buttons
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
                Component.onDestruction: card.held = false
            }
        }
    }
}
