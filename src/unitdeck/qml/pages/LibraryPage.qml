pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import Blob.Kit as Kit
import "../components"

// Every service of both levels, as large or compact cards, filtered by level, state and origin.
Kirigami.Page {
    id: page

    readonly property var window: applicationWindow()
    readonly property QtObject app: window.app
    readonly property QtObject services: app.services
    readonly property QtObject rows: services.library
    readonly property var pictures: app.art.pictures
    readonly property var stateOptions: [
        { value: "all", text: i18n("Any state") },
        { value: "running", text: i18n("Active") },
        { value: "failed", text: i18n("Failed") },
        { value: "inactive", text: i18n("Inactive") },
        { value: "enabled", text: i18n("Autostart enabled") },
        { value: "disabled", text: i18n("Autostart disabled") }
    ]
    readonly property var originOptions: [
        { value: "all", text: i18n("Any origin") },
        { value: "custom", text: i18n("Yours") },
        { value: "vendor", text: i18n("From packages") },
        { value: "generated", text: i18n("Generated") },
        { value: "transient", text: i18n("Transient") }
    ]

    title: i18n("Library")
    padding: 0
    // The content area is a "view" surface (lighter in Breeze), like Dolphin's.
    Kirigami.Theme.colorSet: Kirigami.Theme.View
    Kirigami.Theme.inherit: false
    Kirigami.ColumnView.fillWidth: true

    function activate(position: int): void {
        const key = rows.keyAt(position);
        if (key !== "")
            window.openUnitByKeyboard(key);
    }

    function takeFocus(): void {
        grid.forceActiveFocus(Qt.TabFocusReason);
    }

    Keys.onEscapePressed: window.closeUnit()

    actions: [
        Kirigami.Action {
            visible: false
            shortcut: StandardKey.Find
            enabled: page.visible
            onTriggered: search.forceActiveFocus()
        },
        ViewAction { window: page.window },
        Kirigami.Action {
            text: i18n("Refresh"); icon.name: "view-refresh"
            shortcut: StandardKey.Refresh
            enabled: page.visible
            displayHint: Kirigami.DisplayHint.IconOnly
            onTriggered: page.services.refresh()
        },
        Kirigami.Action {
            text: i18n("Clear Filters"); icon.name: "edit-clear-all"
            enabled: page.services.filtered
            displayHint: Kirigami.DisplayHint.AlwaysHide
            onTriggered: page.services.clearFilters()
        },
        Kirigami.Action {
            text: i18n("Reload Unit Files"); icon.name: "document-revert"
            displayHint: Kirigami.DisplayHint.AlwaysHide
            onTriggered: page.services.daemonReload("all")
        }
    ]

    header: Kit.PageHeader {
        subtitle: i18np("%1 service", "%1 services", page.rows.count)

        QQC2.ToolBar {
            Layout.fillWidth: true
            horizontalPadding: Kit.Look.side

            // A Flow in a zero-implicit-width Item: wraps on narrow windows instead of
            // forcing the page as wide as all its children.
            contentItem: Item {
                implicitWidth: 0
                implicitHeight: filters.implicitHeight
                Flow {
                    id: filters
                    width: parent.width
                    spacing: Kirigami.Units.largeSpacing

                    Kirigami.SearchField {
                        id: search
                        width: Math.min(Kirigami.Units.gridUnit * 16, filters.width)
                        placeholderText: i18n("Search services…")
                        text: page.services.search
                        focusSequences: []  // the page's own Find action focuses it
                        onTextChanged: page.services.setSearch(text)
                        Keys.onEscapePressed: event => {
                            event.accepted = text !== "";
                            clear();
                        }
                    }
                    Kit.Segments {
                        options: [
                            { value: "all", text: i18n("All Levels") },
                            { value: "system", text: i18n("System") },
                            { value: "user", text: i18n("User") }
                        ]
                        value: page.services.scopeFilter
                        onChosen: value => page.services.setScopeFilter(value)
                    }
                    QQC2.ComboBox {
                        objectName: "stateFilter"
                        textRole: "text"
                        valueRole: "value"
                        model: page.stateOptions
                        currentIndex: page.stateOptions.findIndex(o => o.value === page.services.stateFilter)
                        onActivated: page.services.setStateFilter(currentValue)
                    }
                    QQC2.ComboBox {
                        textRole: "text"
                        valueRole: "value"
                        objectName: "originFilter"
                        model: page.originOptions
                        currentIndex: page.originOptions.findIndex(o => o.value === page.services.originFilter)
                        onActivated: page.services.setOriginFilter(currentValue)
                    }
                }
            }
        }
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

    QQC2.ScrollView {
        anchors.fill: parent
        QQC2.ScrollBar.horizontal.policy: QQC2.ScrollBar.AlwaysOff
        GridView {
            id: grid
            objectName: "grid"
            readonly property bool compact: page.window.compact
            readonly property real smallest: Kirigami.Units.gridUnit * (compact ? 14 : 10.5)
            readonly property int columns: Math.max(compact ? 1 : 2, Math.floor((width - leftMargin) / smallest))
            readonly property real gap: Kirigami.Units.largeSpacing * (compact ? 1 : 1.5)
            model: page.rows
            leftMargin: Kit.Look.side
            topMargin: Kirigami.Units.smallSpacing * 2
            bottomMargin: Kirigami.Units.largeSpacing
            cellWidth: Math.floor((width - leftMargin) / columns)
            cellHeight: compact ? Kirigami.Units.gridUnit * 3 + gap : Math.round((cellWidth - gap) * 1.4 + gap)
            reuseItems: true
            cacheBuffer: Math.round(height)
            keyNavigationEnabled: true
            activeFocusOnTab: true
            currentIndex: -1
            onActiveFocusChanged: if (activeFocus && currentIndex < 0) currentIndex = 0
            onCompactChanged: { positionViewAtIndex(Math.max(0, currentIndex), GridView.Contain); fade.restart(); }
            populate: Transition { NumberAnimation { properties: "opacity"; from: 0; to: 1
                                   duration: Kirigami.Units.longDuration } }
            delegate: compact ? small : large
            Keys.onReturnPressed: page.activate(currentIndex)
            Keys.onMenuPressed: menu.popupFor(page.rows.keyAt(currentIndex), currentItem)
            OpacityAnimator { id: fade; target: grid; from: 0; to: 1
                              duration: Kirigami.Units.longDuration; easing.type: Easing.OutCubic }
        }
    }

    Component {
        id: large
        ServiceCard {
            required property int index
            width: grid.cellWidth - grid.gap
            height: grid.cellHeight - grid.gap
            pictures: page.pictures
            gallery: page.app.art
            frames: page.app.look.frames
            tabStops: false
            highlighted: GridView.isCurrentItem && grid.activeFocus
            chosen: page.window.openKey === key
            GridView.onPooled: { dropPress(); visible = false; }
            GridView.onReused: visible = true
            onActivated: page.window.openUnit(key)
            onMenuRequested: menu.popupFor(key, null)
            onActionRequested: verb => page.window.request(key, verb)
        }
    }
    Component {
        id: small
        ServiceTile {
            required property int index
            width: grid.cellWidth - grid.gap
            height: grid.cellHeight - grid.gap
            pictures: page.pictures
            gallery: page.app.art
            tabStops: false
            highlighted: GridView.isCurrentItem && grid.activeFocus
            chosen: page.window.openKey === key
            GridView.onPooled: { dropPress(); visible = false; }
            GridView.onReused: visible = true
            onActivated: page.window.openUnit(key)
            onMenuRequested: menu.popupFor(key, null)
            onActionRequested: verb => page.window.request(key, verb)
        }
    }

    UnitMenu { id: menu }

    Kirigami.LoadingPlaceholder {
        anchors.centerIn: parent
        visible: !page.services.ready
        text: i18n("Asking systemd…")
    }

    Kit.Placeholder {
        anchors.centerIn: parent
        width: parent.width - Kirigami.Units.gridUnit * 4
        visible: page.services.loaded && page.rows.count === 0
        picture: page.pictures.back[0]
        text: page.services.filtered ? i18n("No service matches") : i18n("No services found")
        explanation: page.services.filtered
            ? i18n("Try another search, or clear the filters.")
            : i18n("systemd did not list any service. Is it running?")
        helpfulAction: Kirigami.Action {
            text: page.services.filtered ? i18n("Clear Filters") : i18n("Refresh")
            icon.name: page.services.filtered ? "edit-clear-all" : "view-refresh"
            onTriggered: page.services.filtered ? page.services.clearFilters() : page.services.refresh()
        }
    }
}
