pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import Blob.Kit as Kit
import "../components"

// At a glance: counts that open the library filtered, what failed, what is pinned, and the
// services that are the user's own (unit files written on this machine, not by a package).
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

    header: Kit.PageHeader {
        subtitle: page.services.ready
            ? i18np("%1 service on this machine", "%1 services on this machine", page.services.totalCount) : ""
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

    component Section: Kirigami.Heading {
        Layout.fillWidth: true
        Layout.topMargin: Kirigami.Units.gridUnit
        level: 3
        font.weight: Font.DemiBold
    }

    component Cards: Kit.CardGrid {
        id: cards
        required property QtObject model
        minimumCardWidth: Kirigami.Units.gridUnit * 17
        Repeater {
            model: cards.model
            delegate: ServiceCard {
                Layout.fillWidth: true
                Layout.fillHeight: true
                tinted: page.window.openKey === key
                onActivated: visualFocus ? page.window.openUnitByKeyboard(key) : page.window.openUnit(key)
                onMenuRequested: menu.popupFor(key, visualFocus ? this : null)
                onActionRequested: verb => page.window.request(key, verb)
            }
        }
    }

    ColumnLayout {
        spacing: Kirigami.Units.largeSpacing

        Kirigami.LoadingPlaceholder {
            Layout.alignment: Qt.AlignCenter
            Layout.topMargin: Kirigami.Units.gridUnit * 4
            visible: !page.services.ready
            text: i18n("Asking systemd…")
        }

        Kit.CardGrid {
            visible: page.services.ready
            minimumCardWidth: Kirigami.Units.gridUnit * 13
            StatTile {
                value: page.services.runningCount
                label: i18n("Active")
                detail: i18n("Running, or done starting")
                iconName: "media-playback-start"
                tone: "good"
                onClicked: page.showLibrary("running", "all")
            }
            StatTile {
                objectName: "failedTile"
                value: page.services.failedCount
                label: i18n("Failed")
                iconName: "dialog-error-symbolic"
                tone: page.services.failedCount > 0 ? "bad" : "neutral"
                onClicked: page.showLibrary("failed", "all")
            }
            StatTile {
                value: page.services.customCount
                label: i18n("Yours")
                detail: i18n("Unit files written on this machine")
                iconName: "user-identity"
                tone: "accent"
                onClicked: page.showLibrary("all", "custom")
            }
            StatTile {
                value: page.services.totalCount
                label: i18n("All services")
                detail: i18n("%1 system · %2 user", page.services.systemCount, page.services.userCount)
                iconName: "view-list-icons"
                onClicked: page.showLibrary("all", "all")
            }
        }

        Section {
            visible: page.services.attention.count > 0
            text: i18n("Needs attention")
        }
        Cards {
            visible: page.services.attention.count > 0
            model: page.services.attention
        }

        Section {
            visible: page.services.loaded
            text: i18n("Pinned")
        }
        Cards {
            objectName: "pinnedCards"
            visible: page.services.pinned.count > 0
            model: page.services.pinned
        }
        Kit.Placeholder {
            Layout.fillWidth: true
            visible: page.services.loaded && page.services.pinned.count === 0
            icon.name: "pin"
            text: i18n("Nothing pinned yet")
            explanation: i18n("Pin the services you look after to keep them here: right-click one, or use Pin on its page.")
            helpfulAction: Kirigami.Action {
                text: i18n("Open Library"); icon.name: "view-list-icons"
                onTriggered: page.showLibrary("all", "all")
            }
        }

        Section {
            visible: page.services.custom.count > 0
            text: i18n("Your services")
        }
        Cards {
            visible: page.services.custom.count > 0
            model: page.services.custom
        }
    }

    UnitMenu { id: menu }
}
