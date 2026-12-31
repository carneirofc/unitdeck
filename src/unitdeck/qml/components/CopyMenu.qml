import QtQuick
import QtQuick.Controls as QQC2

// The right-click menu shared by a page's SelectableText items.
QQC2.Menu {
    id: menu

    property TextEdit target: null

    function popupFor(edit: TextEdit): void {
        target = edit;
        popup();
    }

    QQC2.MenuItem {
        text: i18n("Copy"); icon.name: "edit-copy"
        enabled: menu.target !== null && menu.target.selectedText !== ""
        onTriggered: menu.target.copy()
    }
    QQC2.MenuItem {
        text: i18n("Select All"); icon.name: "edit-select-all"
        enabled: menu.target !== null
        onTriggered: { menu.target.forceActiveFocus(); menu.target.selectAll(); }
    }
}
