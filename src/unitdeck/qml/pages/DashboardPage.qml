pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import Blob.Kit as Kit
import "../components"

// At a glance: the cover with counts that open the library filtered, what failed, what is pinned,
// and the services that are the user's own (unit files written on this machine, not by a package).
Kirigami.ScrollablePage {
    id: page

    readonly property var window: applicationWindow()
    readonly property QtObject app: window.app
    readonly property QtObject services: app.services

    title: i18n("Dashboard")

    actions: [
        ViewAction { window: page.window },
        Kirigami.Action {
            text: i18n("Refresh"); icon.name: "view-refresh"
            shortcut: StandardKey.Refresh
            enabled: page.visible
            onTriggered: page.services.refresh()
        },
        Kirigami.Action {
            objectName: "changePicture"
            text: i18n("Change Picture"); icon.name: "insert-image"
            onTriggered: page.window.changeCover("")
        },
        Kirigami.Action {
            text: i18n("Reload Unit Files"); icon.name: "document-revert"
            displayHint: Kirigami.DisplayHint.AlwaysHide
            onTriggered: page.services.daemonReload("all")
        }
    ]

    leftPadding: Kit.Look.side
    rightPadding: Kit.Look.side - Kirigami.Units.largeSpacing
    topPadding: Kit.Look.gap
    bottomPadding: Kirigami.Units.gridUnit

    readonly property var pictures: app.art.pictures
    property alias cover: cover
    readonly property bool silent: services.errorText !== "" && services.totalCount === 0
    readonly property string news: {
        if (!services.ready)
            return i18n("Asking systemd…");
        if (silent)
            return i18n("systemd does not answer");
        if (services.failedCount > 0)
            return i18np("%1 service failed", "%1 services failed", services.failedCount);
        return i18n("Nothing failed");
    }

    header: ColumnLayout {
        spacing: 0
        BusyLine {
            Layout.fillWidth: true
            Layout.leftMargin: Kit.Look.side
            Layout.rightMargin: Kit.Look.side
            busy: page.services.loading
        }
        Kit.Notice {
            Layout.fillWidth: true
            Layout.leftMargin: Kit.Look.side
            Layout.rightMargin: Kit.Look.side
            type: Kirigami.MessageType.Warning
            Layout.topMargin: Kit.Look.gap
            visible: text !== ""
            text: page.services.errorText
            actions: Kirigami.Action {
                text: i18n("Retry"); icon.name: "view-refresh"
                onTriggered: page.services.refresh()
            }
        }
    }

    // The cards are dealt once, when the page first has them and the window is in use. A window
    // that is not gets them at once, after a moment.
    property bool dealt: false
    readonly property bool dealing: Kit.Look.motion > 1
    onDealingChanged: if (!dealing) dealt = true
    Component.onCompleted: dealt = !dealing
    property real table: 0
    readonly property bool ready: services.loaded && !dealt

    function endDealing(): void {
        dealt = true;
    }

    function dealtOf(place: int): real {
        if (dealt)
            return 1;
        const through = Math.max(0, Math.min(1, table - Math.min(place, 11) * 0.2));
        return 1 - Math.pow(1 - through, 3);
    }

    NumberAnimation {
        running: page.ready && Kit.Look.lively
        target: page
        property: "table"
        from: 0
        to: 3.2
        duration: Kirigami.Units.longDuration * 6
        onStopped: Qt.callLater(page.endDealing)
    }
    Timer {
        running: page.ready && !Kit.Look.lively
        interval: Kirigami.Units.longDuration
        onTriggered: page.dealt = true
    }

    function takeFocus(): void {
        if (cameFrom)
            cameFrom.forceActiveFocus(Qt.TabFocusReason);
    }

    property Item cameFrom: null
    readonly property Item focused: Window.activeFocusItem
    onFocusedChanged: if (focused instanceof ServiceButton) cameFrom = focused

    Keys.onEscapePressed: window.closeUnit()

    Kit.FocusFollower { flickable: page.flickable }

    function showLibrary(state: string, origin: string): void {
        services.showOnly(state, origin);
        window.showPage("library");
    }

    component Cards: Hand {
        id: cards
        property int before: 0
        room: spread.width
        cardWidth: spread.cardWidth
        columns: spread.columns
        compact: spread.compact
        delegate: compact ? small : large

        Component {
            id: large
            ServiceCard {
                required property int index
                dealt: page.dealtOf(cards.before + index)
                width: cards.leafWidth
                height: cards.leafHeight
                landscape: cards.landscape
                pictures: page.pictures
                gallery: page.app.art
                frames: page.app.look.frames
                chosen: page.window.openKey === key
                onActivated: visualFocus ? page.window.openUnitByKeyboard(key) : page.window.openUnit(key)
                onMenuRequested: menu.popupFor(key, visualFocus ? this : null)
                onActionRequested: verb => page.window.request(key, verb)
            }
        }
        Component {
            id: small
            ServiceTile {
                width: cards.leafWidth
                height: cards.leafHeight
                pictures: page.pictures
                gallery: page.app.art
                chosen: page.window.openKey === key
                onActivated: visualFocus ? page.window.openUnitByKeyboard(key) : page.window.openUnit(key)
                onMenuRequested: menu.popupFor(key, visualFocus ? this : null)
                onActionRequested: verb => page.window.request(key, verb)
            }
        }
    }

    ColumnLayout {
        spacing: Kirigami.Units.largeSpacing

        Cover {
            id: cover
            objectName: "cover"
            Layout.fillWidth: true
            title: page.title
            subtitle: page.news
            tone: !page.services.ready || page.silent ? "warn" : page.services.failedCount > 0 ? "bad" : "good"
            actions: page.actions
            drawer: page.window.globalDrawer
            scene: page.app.art.hero
            seen: page.visible && page.Kirigami.ColumnView.inViewport
                && page.flickable.contentY < y + height
            compact: page.window.compact
            gallery: page.app.art

            DropArea {
                parent: page.cover
                anchors.fill: parent
                keys: ["text/uri-list"]
                onEntered: drag => drag.accepted = drag.hasUrls && drag.urls.length === 1
                onDropped: drop => page.window.changeCover(drop.urls[0])
                Loader {
                    anchors.fill: parent
                    active: parent.containsDrag
                    sourceComponent: Rectangle {
                        radius: page.cover.radius
                        color: Qt.alpha(page.cover.color, 0.88)
                        border.width: Kit.Look.ringWidth * 1.5
                        border.color: Kirigami.Theme.highlightColor
                        Kirigami.Heading {
                            anchors.centerIn: parent
                            width: Math.min(implicitWidth, parent.width - Kirigami.Units.gridUnit * 2)
                            text: i18n("Drop to use it as the cover")
                            level: 2
                            wrapMode: Text.Wrap
                            horizontalAlignment: Text.AlignHCenter
                        }
                    }
                }
            }
            Count {
                small: page.window.compact
                value: page.services.runningCount
                label: i18n("Active")
                detail: i18n("Running, or done starting")
                tone: "good"
                onClicked: page.showLibrary("running", "all")
            }
            Count {
                small: page.window.compact
                value: page.services.failedCount
                label: i18n("Failed")
                tone: page.services.failedCount > 0 ? "bad" : "neutral"
                onClicked: page.showLibrary("failed", "all")
            }
            Count {
                small: page.window.compact
                value: page.services.customCount
                label: i18n("Yours")
                detail: i18n("Unit files written on this machine")
                suit: "yours"
                onClicked: page.showLibrary("all", "custom")
            }
            Count {
                small: page.window.compact
                value: page.services.totalCount
                label: i18nc("every service", "All")
                detail: i18n("%1 system · %2 user", page.services.systemCount, page.services.userCount)
                onClicked: page.showLibrary("all", "all")
            }
        }

        Flow {
            id: spread
            readonly property bool compact: page.window.compact
            readonly property real gap: Math.round(Kirigami.Units.largeSpacing * (compact ? 1 : 1.5))
            readonly property real smallest: Kirigami.Units.gridUnit * (compact ? 14 : 10)
            readonly property int fitting: Math.max(compact ? 1 : 2, Math.floor((width + gap) / (smallest + gap)))
            readonly property int longest: Math.max(needing.count + pins.count, yours.count)
            readonly property int columns: compact ? fitting : Math.max(Math.ceil(fitting / 1.5), Math.min(fitting, longest))
            readonly property real cardWidth: Math.floor((width - gap * (columns - 1)) / columns)
            readonly property int urgent: needing.count > 0 && pins.count > 0 ? needing.count + pins.count : 0
            readonly property bool halved: !compact && urgent === 2 && columns > 2 && width >= Kirigami.Units.gridUnit * 34
            readonly property bool shared: halved || urgent === columns || (compact && urgent > 0 && urgent < columns)
            Layout.fillWidth: true
            Layout.topMargin: Kirigami.Units.gridUnit * (compact ? 0.5 : 1)
            spacing: gap

            Cards {
                id: needing
                title: i18n("Needs attention")
                alone: !spread.shared
                halved: spread.halved
                model: page.services.attention
                bottomPadding: Kirigami.Units.gridUnit
            }
            Cards {
                id: pins
                objectName: "pinnedCards"
                title: i18n("Pinned")
                alone: !spread.shared
                halved: spread.halved
                before: needing.count
                model: page.services.pinned
                bottomPadding: Kirigami.Units.gridUnit
            }
            Cards {
                id: yours
                objectName: "yourCards"
                title: i18n("Your services")
                before: needing.count + pins.count
                model: page.services.custom
                bottomPadding: Kirigami.Units.gridUnit
            }
        }
        Kit.Placeholder {
            Layout.fillWidth: true
            Layout.topMargin: Kirigami.Units.gridUnit
            visible: page.services.loaded && page.services.pinned.count === 0 && page.services.totalCount > 0
            picture: page.pictures.back[0]
            text: i18n("Nothing pinned yet")
            explanation: i18n("Pin the services you look after to keep them here: right-click one, or use Pin on its page.")
            helpfulAction: Kirigami.Action {
                text: i18n("Open Library"); icon.name: "view-list-icons"
                onTriggered: page.showLibrary("all", "all")
            }
        }
    }

    UnitMenu { id: menu }
}
