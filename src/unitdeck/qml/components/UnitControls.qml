import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami

// Quick controls for one service: start or stop, restart. A spinner while an action runs.
RowLayout {
    id: controls

    property bool canStart: false
    property bool canStop: false
    property bool canRestart: false
    property bool busy: false
    property bool tabStops: true
    readonly property bool pressed: startStop.pressed || restart.pressed
    readonly property bool held: pressed || startStop.activeFocus || restart.activeFocus

    signal requested(string verb)

    spacing: 0

    Loader {  // there are many of these, and they are hardly ever busy
        Layout.preferredWidth: Kirigami.Units.iconSizes.medium
        Layout.preferredHeight: Kirigami.Units.iconSizes.medium
        active: controls.busy
        visible: active
        sourceComponent: QQC2.BusyIndicator { Accessible.name: i18n("Working…") }
    }
    QQC2.ToolButton {
        id: startStop
        visible: !controls.busy
        enabled: controls.canStop || controls.canStart
        text: controls.canStop ? i18n("Stop") : i18n("Start")
        icon.source: Qt.resolvedUrl("../../data/signs/" + (controls.canStop ? "stop" : "start") + ".svg")
        display: QQC2.AbstractButton.IconOnly
        focusPolicy: controls.tabStops ? Qt.StrongFocus : Qt.NoFocus
        QQC2.ToolTip.text: text
        QQC2.ToolTip.visible: hovered
        QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
        onClicked: controls.requested(controls.canStop ? "stop" : "start")
    }
    QQC2.ToolButton {
        id: restart
        visible: !controls.busy
        enabled: controls.canRestart
        text: i18n("Restart")
        icon.name: "view-refresh"
        display: QQC2.AbstractButton.IconOnly
        focusPolicy: controls.tabStops ? Qt.StrongFocus : Qt.NoFocus
        QQC2.ToolTip.text: text
        QQC2.ToolTip.visible: hovered
        QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
        onClicked: controls.requested("restart")
    }
}
