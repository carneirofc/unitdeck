import QtQuick
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

// Everything one can do to a service, for right-click and the Menu key.
QQC2.Menu {
    id: unitMenu

    property var row: ({})
    readonly property var window: applicationWindow()

    function popupFor(key: string, beside: Item): void {
        row = window.app.services.rowFor(key);
        if (!row.key)
            return;
        if (beside)
            popup(beside, Kirigami.Units.gridUnit, beside.height);
        else
            popup();
    }

    QQC2.MenuItem {
        text: i18n("Details")
        icon.name: "document-properties"
        onTriggered: unitMenu.window.openUnit(unitMenu.row.key)
    }
    QQC2.MenuSeparator {}
    QQC2.MenuItem {
        text: i18n("Start"); icon.name: "media-playback-start"
        enabled: !!unitMenu.row.canStart && !unitMenu.row.busy
        onTriggered: unitMenu.window.request(unitMenu.row.key, "start")
    }
    QQC2.MenuItem {
        text: i18n("Stop"); icon.name: "media-playback-stop"
        enabled: !!unitMenu.row.canStop && !unitMenu.row.busy
        onTriggered: unitMenu.window.request(unitMenu.row.key, "stop")
    }
    QQC2.MenuItem {
        text: i18n("Restart"); icon.name: "view-refresh"
        enabled: !!unitMenu.row.canRestart && !unitMenu.row.busy
        onTriggered: unitMenu.window.request(unitMenu.row.key, "restart")
    }
    QQC2.MenuItem {
        text: i18n("Reload Configuration"); icon.name: "document-revert"
        enabled: !!unitMenu.row.canReload && !unitMenu.row.busy
        onTriggered: unitMenu.window.request(unitMenu.row.key, "reload")
    }
    QQC2.MenuSeparator {}
    QQC2.MenuItem {
        text: unitMenu.row.canDisable ? i18n("Disable Autostart") : i18n("Enable Autostart")
        icon.name: "system-run"
        enabled: (!!unitMenu.row.canDisable || !!unitMenu.row.canEnable) && !unitMenu.row.busy
        onTriggered: unitMenu.window.request(unitMenu.row.key, unitMenu.row.canDisable ? "disable" : "enable")
    }
    QQC2.MenuItem {
        text: unitMenu.row.pinned ? i18n("Unpin from Dashboard") : i18n("Pin to Dashboard")
        icon.name: "pin"
        onTriggered: unitMenu.window.app.services.togglePin(unitMenu.row.key)
    }
    QQC2.MenuSeparator {}
    QQC2.MenuItem {
        text: i18n("Clear Failure"); icon.name: "edit-clear-history"
        enabled: !!unitMenu.row.canResetFailed && !unitMenu.row.busy
        onTriggered: unitMenu.window.request(unitMenu.row.key, "reset-failed")
    }
    QQC2.MenuItem {
        text: unitMenu.row.canUnmask ? i18n("Unmask") : i18n("Mask…")
        icon.name: unitMenu.row.canUnmask ? "unlock" : "lock"
        enabled: (!!unitMenu.row.canUnmask || !!unitMenu.row.canMask) && !unitMenu.row.busy
        onTriggered: unitMenu.window.request(unitMenu.row.key, unitMenu.row.canUnmask ? "unmask" : "mask")
    }
}
