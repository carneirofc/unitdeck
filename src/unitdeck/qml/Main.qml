pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import Blob.Kit as Kit

// The window shell: navigation, toasts, confirmations. Pages own their content.
// No colour, pixel size or duration literal anywhere: Kirigami.Theme and Kirigami.Units
// carry the colours in use (the deck's or Plasma's), fonts, icon theme, scale and animation speed.
Kirigami.ApplicationWindow {
    id: root

    required property QtObject app
    property string currentPage: ""
    property bool compact: app.loadState("libraryView", "grid") === "list"
    onCompactChanged: app.saveState("libraryView", compact ? "list" : "grid")

    readonly property var pageUrls: ({
        "dashboard": "pages/DashboardPage.qml",
        "library": "pages/LibraryPage.qml",
        "settings": "pages/SettingsPage.qml"
    })

    title: "UnitDeck"
    width: app.windowWidth > 0 ? app.windowWidth : Kirigami.Units.gridUnit * 64
    height: app.windowHeight > 0 ? app.windowHeight : Kirigami.Units.gridUnit * 40
    minimumWidth: Kirigami.Units.gridUnit * 22
    minimumHeight: Kirigami.Units.gridUnit * 20

    background: Kit.Backdrop {
        island: root.pageStack
        weave: root.app.look.weave
        scene: Object.keys(root.pageUrls).indexOf(root.currentPage)
    }

    readonly property bool ownColours: app.settings.colours === "unitdeck"
    readonly property bool dark: Kit.Look.luminance(Kirigami.Theme.backgroundColor) < 0.2

    Binding {
        target: Kit.Look
        property: "wash"
        value: root.ownColours && root.dark ? Kirigami.Theme.linkColor : Kirigami.Theme.highlightColor
    }

    Binding {
        target: Kit.Look
        property: "motion"
        value: Kirigami.Units.longDuration > 1 ? root.app.effects.level : 0
    }
    Binding {
        target: Kit.Look
        property: "lively"
        value: root.active && root.visible && root.visibility !== Window.Minimized
    }

    pageStack.globalToolBar.style: Kirigami.ApplicationHeaderStyle.None
    pageStack.anchors.topMargin: Kit.Look.gap
    pageStack.anchors.bottomMargin: Kit.Look.gap
    pageStack.anchors.leftMargin: globalDrawer.modal ? Kit.Look.gap : 0
    pageStack.anchors.rightMargin: Kit.Look.gap
    pageStack.columnView.columnResizeMode: pageStack.wideMode
        ? Kirigami.ColumnView.DynamicColumns : Kirigami.ColumnView.SingleColumn

    // Pages are created once and kept: their scroll position and state survive switching.
    Kirigami.PagePool { id: pool }

    function showPage(name: string): void {
        if (!(name in pageUrls))
            name = "dashboard";
        const page = pool.loadPage(Qt.resolvedUrl(pageUrls[name]));
        if (pageStack.depth === 1 && pageStack.currentItem === page)
            return;
        app.details.close();
        pageStack.clear();
        pageStack.push(page);
        currentPage = name;
        app.saveState("page", name);
        pageEnter.page = page;
        pageEnter.restart();
    }

    readonly property string openKey: pageStack.depth > 1 ? (app.details.row.key ?? "") : ""

    // A service's page: a second column next to the list when there is room, else on top.
    function openUnit(key: string): void {
        app.details.open(key);
        const page = pool.loadPage(Qt.resolvedUrl("pages/UnitPage.qml"));
        if (pageStack.depth > 1 && pageStack.get(1) === page) {
            pageStack.currentIndex = 1;
        } else {
            while (pageStack.depth > 1)
                pageStack.removePage(pageStack.depth - 1);
            pageStack.push(page);
        }
    }

    function openUnitByKeyboard(key: string): void {
        openUnit(key);
        Qt.callLater(() => pageStack.get(1)?.takeFocus());
    }

    function closeUnit(): void {
        if (pageStack.depth < 2)
            return;
        pageStack.pop();
        Qt.callLater(() => pageStack.currentItem?.takeFocus());
    }

    // Every action goes through here: the ones that can cut other programs off ask first.
    function request(key: string, verb: string): void {
        const row = app.services.rowFor(key);
        if (!row.key)
            return;
        const risky = verb === "mask"
            || (row.scope === "system" && (verb === "stop" || verb === "restart"));
        if (!risky) {
            app.services.act(key, verb);
            return;
        }
        confirm.key = key;
        confirm.verb = verb;
        if (verb === "stop") {
            confirm.title = i18n("Stop %1?", row.name);
            confirm.subtitle = i18n("Programs that rely on this system service may stop working until it runs again.");
            confirm.actionText = i18n("Stop Service");
        } else if (verb === "restart") {
            confirm.title = i18n("Restart %1?", row.name);
            confirm.subtitle = i18n("It stops for a moment: programs using it may lose their connection.");
            confirm.actionText = i18n("Restart Service");
            confirm.actionIcon = "view-refresh";
        } else {
            confirm.title = i18n("Mask %1?", row.name);
            confirm.subtitle = i18n("A masked service cannot be started, not even by other services, until it is unmasked.");
            confirm.actionText = i18n("Mask Service");
            confirm.actionIcon = "lock";
        }
        confirm.open();
    }

    // The cover's chooser, for the dashboard and the settings; with a file, straight to placing it.
    function changeCover(file: url): void {
        if (!coverChooser.item)
            coverChooser.setSource("components/CoverChooser.qml", { parent: root.QQC2.Overlay.overlay, app: root.app });
        coverChooser.item.open();
        if (file.toString() !== "")
            app.art.choose("cover", file);
    }

    // By its address, so that its types are only read when it is opened.
    Loader { id: coverChooser }

    function showAbout(): void {
        pageStack.pushDialogLayer(Qt.createComponent("org.kde.kirigamiaddons.formcard", "AboutPage"),
                                  { aboutData: app.aboutData });
    }

    Component.onCompleted: {
        Kit.Look.words = { back: i18n("Back"), close: i18n("Close"), menu: i18n("Menu"), remove: i18n("Remove") };
        Kit.Look.displayFont = app.displayFont;
        showPage(app.loadState("page", "dashboard"));
    }

    // One shared enter animation, retargeted per page. If it is cut short (a fast page
    // switch), onStopped puts the page back to fully visible.
    ParallelAnimation {
        id: pageEnter
        property Item page
        NumberAnimation { target: pageEnter.page; property: "opacity"; from: 0; to: 1
                          duration: Kirigami.Units.longDuration; easing.type: Easing.OutCubic }
        NumberAnimation { target: pageEnter.page; property: "scale"; from: 0.98; to: 1
                          duration: Kirigami.Units.longDuration; easing.type: Easing.OutCubic }
        onStopped: if (page) { page.opacity = 1; page.scale = 1; }
    }

    component PageAction: Kirigami.Action {
        required property string name
        checkable: true
        checked: root.currentPage === name
        onTriggered: root.showPage(name)
    }

    // Wide: a sidebar. Medium: icons only. Narrow: a menu over the content.
    globalDrawer: Kit.Sidebar {
        title: "UnitDeck"
        iconName: root.app.iconSource
        modal: root.width < Kirigami.Units.gridUnit * 32
        rail: root.width < Kirigami.Units.gridUnit * 45
        actions: [
            PageAction { name: "dashboard"; text: i18n("Dashboard"); icon.name: "go-home-symbolic"
                         shortcut: "Ctrl+1" },
            PageAction { name: "library"; text: i18n("Library"); icon.name: "view-list-icons"
                         shortcut: "Ctrl+2" }
        ]
        footerActions: [
            PageAction { name: "settings"; text: i18n("Settings"); icon.name: "configure"
                         shortcut: StandardKey.Preferences },
            Kirigami.Action { text: i18n("About UnitDeck"); icon.name: "help-about"
                              onTriggered: root.showAbout() },
            Kirigami.Action { text: i18n("Quit"); icon.name: "application-exit"
                              shortcut: StandardKey.Quit; onTriggered: root.close() }
        ]
    }

    // Controllers speak; the window shows. Errors stay longer.
    Connections {
        target: root.app
        function onMessage(text: string): void { root.showPassiveNotification(text) }
        function onProblem(text: string): void { root.showPassiveNotification(text, "long") }
    }

    Kit.PromptDialog {
        id: confirm
        property string key: ""
        property string verb: ""
        property string actionText: ""
        property string actionIcon: ""
        standardButtons: Kirigami.Dialog.NoButton
        customFooterActions: [
            Kirigami.Action {
                text: confirm.actionText
                icon.name: confirm.verb === "stop" ? "" : confirm.actionIcon
                icon.source: confirm.verb === "stop" ? Qt.resolvedUrl("../data/signs/stop.svg") : ""
                onTriggered: { root.app.services.act(confirm.key, confirm.verb); confirm.close(); }
            },
            Kirigami.Action {
                text: i18n("Cancel"); icon.name: "dialog-cancel"
                onTriggered: confirm.close()
            }
        ]
    }

    onClosing: app.saveWindow(width, height)
}
