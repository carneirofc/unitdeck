pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Templates as T
import org.kde.kirigami as Kirigami
import Blob.Kit as Kit

T.AbstractButton {
    id: button

    required property string key
    required property string title
    required property string description
    required property string scopeText
    required property string statusText
    required property string tone
    required property string suit
    required property int face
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

    property UnitControls controls: null
    property bool held: false
    readonly property bool near: enabled && (hovered || activeFocus || highlighted || held)
    property bool moving: false
    property bool open: near
    onNearChanged: near ? settle() : Qt.callLater(settle)
    readonly property bool ringed: visualFocus || highlighted || chosen
    readonly property string name: title.replace(/\.service$/, "")
    readonly property color stock: Kit.Look.mix(Kirigami.Theme.backgroundColor, Kit.Look.wash, 0.07)
    readonly property color rim: ringed ? Kirigami.Theme.highlightColor
        : tone === "bad" ? Kirigami.Theme.negativeTextColor
        : Kit.Look.mix(stock, Kirigami.Theme.textColor, 0.16)

    signal activated()
    signal menuRequested()
    signal actionRequested(string verb)

    function settle(): void {
        open = near;
    }

    function dropPress(): void {
        if (button.pressed || (controls?.pressed ?? false)) {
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
    Accessible.name: button.title
    Accessible.description: i18n("%1, %2, %3, %4", statusText, scopeText, originText, description)

    HoverHandler { cursorShape: Qt.PointingHandCursor }
    TapHandler {
        acceptedButtons: Qt.RightButton
        onTapped: button.menuRequested()
    }
    TapHandler {
        acceptedDevices: PointerDevice.TouchScreen
        onLongPressed: button.menuRequested()
    }
}
