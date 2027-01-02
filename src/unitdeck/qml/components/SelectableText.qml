import QtQuick
import org.kde.kirigami as Kirigami

// Text to select and copy, for long lists. Kirigami.SelectableLabel builds a whole context
// menu inside every label, which makes it 13 times slower to create: here a page has one
// CopyMenu, and its texts share it.
TextEdit {
    id: edit

    required property CopyMenu menu

    readOnly: true
    selectByMouse: true
    activeFocusOnTab: false
    persistentSelection: menu.visible && menu.target === edit
    textFormat: TextEdit.PlainText
    font: Kirigami.Theme.defaultFont
    color: Kirigami.Theme.textColor
    selectedTextColor: Kirigami.Theme.highlightedTextColor
    selectionColor: Kirigami.Theme.highlightColor
    Accessible.name: text
    Accessible.role: Accessible.StaticText

    HoverHandler { cursorShape: Qt.IBeamCursor }
    TapHandler {
        acceptedDevices: PointerDevice.Mouse | PointerDevice.TouchPad | PointerDevice.Stylus
        acceptedButtons: Qt.RightButton
        onPressedChanged: if (pressed) edit.menu.popupFor(edit)
    }
}
