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
        Kirigami.Action {
            text: i18n("Refresh"); icon.name: "view-refresh"
            shortcut: StandardKey.Refresh
            enabled: page.visible
            onTriggered: page.services.refresh()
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
    readonly property string news: {
        if (!services.ready)
            return i18n("Asking systemd…");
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
            visible: text !== ""
            text: page.services.errorText
            actions: Kirigami.Action {
                text: i18n("Retry"); icon.name: "view-refresh"
                onTriggered: page.services.refresh()
            }
        }
    }

    function takeFocus(): void {
        if (cameFrom)
            cameFrom.forceActiveFocus(Qt.TabFocusReason);
    }

    property Item cameFrom: null
    readonly property Item focused: Window.activeFocusItem
    onFocusedChanged: if (focused instanceof ServiceCard) cameFrom = focused

    Keys.onEscapePressed: window.closeUnit()

    Kit.FocusFollower { flickable: page.flickable }

    function showLibrary(state: string, origin: string): void {
        services.showOnly(state, origin);
        window.showPage("library");
    }

    component Cards: Hand {
        id: cards
        room: spread.width
        cardWidth: spread.cardWidth
        columns: spread.columns
        delegate: ServiceCard {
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

    ColumnLayout {
        spacing: Kirigami.Units.largeSpacing

        Cover {
            objectName: "cover"
            Layout.fillWidth: true
            title: page.title
            subtitle: page.news
            tone: !page.services.ready ? "warn" : page.services.failedCount > 0 ? "bad" : "good"
            actions: page.actions
            drawer: page.window.globalDrawer
            pictures: page.pictures
            inks: page.app.art.coverInks
            calm: page.app.art.cover === "default"
            gallery: page.app.art

            Count {
                value: page.services.runningCount
                label: i18n("Active")
                detail: i18n("Running, or done starting")
                tone: "good"
                onClicked: page.showLibrary("running", "all")
            }
            Count {
                value: page.services.failedCount
                label: i18n("Failed")
                tone: page.services.failedCount > 0 ? "bad" : "neutral"
                onClicked: page.showLibrary("failed", "all")
            }
            Count {
                value: page.services.customCount
                label: i18n("Yours")
                detail: i18n("Unit files written on this machine")
                suit: "yours"
                onClicked: page.showLibrary("all", "custom")
            }
            Count {
                value: page.services.totalCount
                label: i18nc("every service", "All")
                detail: i18n("%1 system · %2 user", page.services.systemCount, page.services.userCount)
                onClicked: page.showLibrary("all", "all")
            }
        }

        Flow {
            id: spread
            readonly property real gap: Math.round(Kirigami.Units.largeSpacing * 1.5)
            readonly property real smallest: Kirigami.Units.gridUnit * 10
            readonly property int fitting: Math.max(2, Math.floor((width + gap) / (smallest + gap)))
            readonly property int longest: Math.max(needing.count + pins.count, yours.count)
            readonly property int columns: Math.max(Math.ceil(fitting / 1.5), Math.min(fitting, longest))
            readonly property real cardWidth: Math.floor((width - gap * (columns - 1)) / columns)
            readonly property int urgent: needing.count > 0 && pins.count > 0 ? needing.count + pins.count : 0
            readonly property bool halved: urgent === 2 && columns > 2 && width >= Kirigami.Units.gridUnit * 34
            readonly property bool shared: halved || urgent === columns
            Layout.fillWidth: true
            Layout.topMargin: Kirigami.Units.gridUnit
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
                model: page.services.pinned
                bottomPadding: Kirigami.Units.gridUnit
            }
            Cards {
                id: yours
                title: i18n("Your services")
                model: page.services.custom
                bottomPadding: Kirigami.Units.gridUnit
            }
        }
        Kit.Placeholder {
            Layout.fillWidth: true
            visible: page.services.loaded && page.services.pinned.count === 0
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
