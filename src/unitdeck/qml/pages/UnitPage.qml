pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import Blob.Kit as Kit
import "../components"

// One service: what it is and where it comes from, its log (followed live), its unit file.
Kirigami.Page {
    id: page

    readonly property var window: applicationWindow()
    readonly property QtObject app: window.app
    readonly property QtObject details: app.details
    readonly property var row: details.row
    readonly property bool hasUnit: row.key !== undefined

    title: hasUnit ? row.title : i18n("Service")
    padding: 0
    Kirigami.Theme.colorSet: Kirigami.Theme.View
    Kirigami.Theme.inherit: false
    Kirigami.ColumnView.fillWidth: false
    Kirigami.ColumnView.maximumWidth: page.window.width + relayouts
    Kirigami.ColumnView.preferredWidth: Kirigami.Units.gridUnit * (roomy ? 26 : 20)

    property bool roomy: true
    property int relayouts: 0

    function measure(): void {
        roomy = window.pageStack.width >= Kirigami.Units.gridUnit * 47;
        relayouts = 1 - relayouts;
    }

    Component.onCompleted: measure()
    onWidthChanged: resizeSettled.restart()
    Connections {
        target: page.window.pageStack
        function onWidthChanged(): void { resizeSettled.restart() }
    }
    Timer {
        id: resizeSettled
        interval: Kirigami.Units.longDuration
        onTriggered: page.measure()
    }

    function takeFocus(): void {
        tabs.currentItem.forceActiveFocus(Qt.TabFocusReason);
    }

    Keys.onEscapePressed: window.closeUnit()

    function request(verb: string): void {
        window.request(row.key, verb);
    }

    actions: [
        Kirigami.Action {
            text: page.row.canStop ? i18n("Stop") : i18n("Start")
            icon.source: Qt.resolvedUrl("../../data/signs/" + (page.row.canStop ? "stop" : "start") + ".svg")
            enabled: page.hasUnit && !page.row.busy && (page.row.canStop || page.row.canStart)
            displayHint: Kirigami.DisplayHint.KeepVisible | Kirigami.DisplayHint.IconOnly
            onTriggered: page.request(page.row.canStop ? "stop" : "start")
        },
        Kirigami.Action {
            text: i18n("Restart"); icon.name: "view-refresh"
            enabled: page.hasUnit && !page.row.busy && !!page.row.canRestart
            displayHint: Kirigami.DisplayHint.KeepVisible | Kirigami.DisplayHint.IconOnly
            onTriggered: page.request("restart")
        },
        Kirigami.Action {
            text: page.row.canDisable ? i18n("Disable Autostart") : i18n("Enable Autostart")
            icon.name: "system-run"
            checkable: true
            checked: !!page.row.canDisable
            enabled: page.hasUnit && !page.row.busy && (!!page.row.canDisable || !!page.row.canEnable)
            displayHint: Kirigami.DisplayHint.AlwaysHide
            onTriggered: page.request(page.row.canDisable ? "disable" : "enable")
        },
        Kirigami.Action {
            text: page.row.pinned ? i18n("Unpin") : i18n("Pin")
            icon.name: "pin"
            checkable: true
            checked: !!page.row.pinned
            enabled: page.hasUnit
            displayHint: Kirigami.DisplayHint.AlwaysHide
            onTriggered: page.app.services.togglePin(page.row.key)
        },
        Kirigami.Action {
            text: i18n("Reload Configuration"); icon.name: "document-revert"
            enabled: page.hasUnit && !page.row.busy && !!page.row.canReload
            displayHint: Kirigami.DisplayHint.AlwaysHide
            onTriggered: page.request("reload")
        },
        Kirigami.Action {
            text: i18n("Open Unit File"); icon.name: "document-edit"
            enabled: page.details.hasFile
            displayHint: Kirigami.DisplayHint.AlwaysHide
            onTriggered: page.details.openUnitFile()
        },
        Kirigami.Action {
            text: i18n("Show in File Manager"); icon.name: "system-file-manager"
            enabled: page.details.hasFile
            displayHint: Kirigami.DisplayHint.AlwaysHide
            onTriggered: page.details.revealUnitFile()
        },
        Kirigami.Action {
            text: i18n("Copy Name"); icon.name: "edit-copy"
            enabled: page.hasUnit
            displayHint: Kirigami.DisplayHint.AlwaysHide
            onTriggered: page.details.copyName()
        },
        Kirigami.Action {
            text: i18n("Reload Unit Files"); icon.name: "document-revert"
            enabled: page.hasUnit
            displayHint: Kirigami.DisplayHint.AlwaysHide
            onTriggered: page.app.services.daemonReload(page.row.scope)
        },
        Kirigami.Action {
            text: i18n("Clear Failure"); icon.name: "edit-clear-history"
            enabled: page.hasUnit && !!page.row.canResetFailed
            displayHint: Kirigami.DisplayHint.AlwaysHide
            onTriggered: page.request("reset-failed")
        },
        Kirigami.Action {
            text: page.row.canUnmask ? i18n("Unmask") : i18n("Mask…")
            icon.name: page.row.canUnmask ? "unlock" : "lock"
            enabled: page.hasUnit && !page.row.busy && (!!page.row.canUnmask || !!page.row.canMask)
            displayHint: Kirigami.DisplayHint.AlwaysHide
            onTriggered: page.request(page.row.canUnmask ? "unmask" : "mask")
        }
    ]

    header: Kit.PageHeader {
        subtitle: page.row.description ?? ""
        visible: page.hasUnit

        QQC2.ToolBar {
            Layout.fillWidth: true
            horizontalPadding: Kit.Look.side
            contentItem: ColumnLayout {
                spacing: Kirigami.Units.smallSpacing
                RowLayout {
                    spacing: Kirigami.Units.smallSpacing
                    StateBand { text: page.row.statusText ?? ""; tone: page.row.tone ?? "neutral"; wide: false }
                    Kit.Badge { text: page.row.scopeText ?? "" }
                    Kit.Badge { text: page.row.fileStateText ?? "" }
                    QQC2.Label {
                        Layout.fillWidth: true
                        text: page.row.since ?? ""
                        font: Kirigami.Theme.smallFont
                        color: Kit.Look.quiet(Kirigami.Theme.textColor, Kirigami.Theme.backgroundColor)
                        elide: Text.ElideRight
                    }
                    QQC2.BusyIndicator {
                        Layout.preferredWidth: Kirigami.Units.iconSizes.smallMedium
                        Layout.preferredHeight: Kirigami.Units.iconSizes.smallMedium
                        running: !!page.row.busy || page.details.loading
                        visible: running
                    }
                }
            }
        }
        Kit.Notice {
            Layout.fillWidth: true
            Layout.leftMargin: Kit.Look.side
            Layout.rightMargin: Kit.Look.side
            type: Kirigami.MessageType.Error
            visible: page.row.status === "failed"
            text: i18n("This service failed. Its log usually says why.")
            actions: [
                Kirigami.Action {
                    text: i18n("Restart"); icon.name: "view-refresh"
                    onTriggered: page.request("restart")
                },
                Kirigami.Action {
                    text: i18n("Clear Failure"); icon.name: "edit-clear-history"
                    onTriggered: page.request("reset-failed")
                }
            ]
        }
        QQC2.TabBar {
            id: tabs
            Layout.leftMargin: Kit.Look.side
            Layout.bottomMargin: Kirigami.Units.smallSpacing
            QQC2.TabButton { text: i18n("Overview") }
            QQC2.TabButton { text: i18n("Log") }
            QQC2.TabButton { text: i18n("Unit File") }
        }
    }

    CopyMenu { id: copyMenu }

    Kit.Placeholder {
        anchors.centerIn: parent
        width: parent.width - Kirigami.Units.gridUnit * 4
        visible: !page.hasUnit
        icon.name: "preferences-system-services"
        text: i18n("No service selected")
    }

    StackLayout {
        anchors.fill: parent
        visible: page.hasUnit
        currentIndex: tabs.currentIndex

        // Overview: label/value pairs laid out by hand (a Repeater in a FormLayout whose
        // model changes trips over destroyed items).
        QQC2.ScrollView {
            id: overview
            objectName: "overview"
            contentWidth: availableWidth
            ColumnLayout {
                width: overview.availableWidth
                spacing: Kirigami.Units.gridUnit
                SuitIntro {
                    Layout.fillWidth: true
                    Layout.leftMargin: Kit.Look.side
                    Layout.rightMargin: Kit.Look.side
                    Layout.topMargin: Kirigami.Units.largeSpacing
                    suit: page.row.suit ?? ""
                    face: page.row.face ?? 0
                    tone: page.row.tone ?? "neutral"
                    pictures: page.app.art.pictures
                    gallery: page.app.art
                    frames: page.app.look.frames
                }
                Kit.FormCard {
                    Item { implicitHeight: Kirigami.Units.largeSpacing }
                    Repeater {
                        model: page.details.factRows
                        delegate: RowLayout {
                            id: fact
                            required property string label
                            required property string value
                            Layout.fillWidth: true
                            Layout.leftMargin: Kirigami.Units.gridUnit
                            Layout.rightMargin: Kirigami.Units.gridUnit
                            Layout.topMargin: Kirigami.Units.smallSpacing
                            Layout.bottomMargin: Kirigami.Units.smallSpacing
                            spacing: Kirigami.Units.largeSpacing
                            QQC2.Label {
                                Layout.preferredWidth: Kirigami.Units.gridUnit * 7
                                Layout.alignment: Qt.AlignTop
                                text: fact.label
                                color: Kit.Look.quiet(Kirigami.Theme.textColor, Kirigami.Theme.backgroundColor)
                                wrapMode: Text.Wrap
                            }
                            SelectableText {
                                menu: copyMenu
                                Layout.fillWidth: true
                                text: fact.value
                                wrapMode: Text.Wrap
                            }
                        }
                    }
                    Item { implicitHeight: Kirigami.Units.largeSpacing }
                }
                Item { implicitHeight: Kirigami.Units.gridUnit }
            }
        }

        // The log: the last lines, then new ones as they come; follows the tail unless the
        // user scrolled up.
        ColumnLayout {
            spacing: 0
            QQC2.ToolBar {
                Layout.fillWidth: true
                horizontalPadding: Kit.Look.side
                contentItem: RowLayout {
                    QQC2.Label {
                        Layout.fillWidth: true
                        text: page.details.following ? i18n("Following the log") : i18n("Not following")
                        color: Kit.Look.quiet(Kirigami.Theme.textColor, Kirigami.Theme.backgroundColor)
                        elide: Text.ElideRight
                    }
                    QQC2.ToolButton {
                        text: page.details.following ? i18n("Pause") : i18n("Follow")
                        icon.name: page.details.following ? "media-playback-pause" : "media-playback-start"
                        onClicked: page.details.following ? page.details.stopLog() : page.details.reloadLog()
                    }
                    QQC2.ToolButton {
                        text: i18n("Copy")
                        icon.name: "edit-copy"
                        enabled: lines.count > 0
                        onClicked: page.details.copyLog()
                    }
                }
            }
            Kit.Notice {
                Layout.fillWidth: true
                Layout.leftMargin: Kit.Look.side
                Layout.rightMargin: Kit.Look.side
                type: Kirigami.MessageType.Warning
                visible: text !== ""
                text: page.details.logNote
            }
            QQC2.ScrollView {
                Layout.fillWidth: true
                Layout.fillHeight: true
                // While its tab is hidden a page has its implicit size, and a ScrollView's is all
                // of its content: the list would create every line of the log.
                Layout.preferredHeight: Kirigami.Units.gridUnit * 10
                ListView {
                    id: lines
                    objectName: "log"
                    property bool following: true
                    model: page.details.log
                    onMovementEnded: following = atYEnd
                    function follow(): void {
                        if (following)
                            Qt.callLater(positionViewAtEnd);
                    }
                    onCountChanged: follow()
                    onHeightChanged: follow()  // the tab was opened, or the window resized
                    reuseItems: true
                    delegate: RowLayout {
                        id: line
                        required property string time
                        required property string source
                        required property string text
                        required property string tone
                        width: ListView.view.width
                        spacing: Kirigami.Units.largeSpacing
                        QQC2.Label {
                            Layout.leftMargin: Kit.Look.side
                            Layout.alignment: Qt.AlignTop
                            text: line.time
                            font: Kirigami.Theme.fixedWidthFont
                            color: Kit.Look.quiet(Kirigami.Theme.textColor, Kirigami.Theme.backgroundColor)
                        }
                        SelectableText {
                            menu: copyMenu
                            Layout.fillWidth: true
                            Layout.rightMargin: Kirigami.Units.largeSpacing
                            text: line.text
                            font: Kirigami.Theme.fixedWidthFont
                            wrapMode: Text.Wrap
                            color: line.tone === "bad" ? Kirigami.Theme.negativeTextColor
                                 : line.tone === "warn" ? Kirigami.Theme.neutralTextColor
                                 : Kirigami.Theme.textColor
                        }
                    }
                    Kit.Placeholder {
                        anchors.centerIn: parent
                        width: parent.width - Kirigami.Units.gridUnit * 4
                        visible: lines.count === 0
                        icon.name: "view-list-text"
                        text: i18n("Nothing logged")
                        explanation: i18n("This service has not written to the journal recently.")
                    }
                }
            }
        }

        // The unit file and its drop-ins, as systemctl cat shows them.
        Item {
            QQC2.ScrollView {
                anchors.fill: parent
                anchors.leftMargin: Kit.Look.side
                anchors.rightMargin: Kirigami.Units.smallSpacing
                anchors.bottomMargin: Kit.Look.side
                QQC2.TextArea {
                    objectName: "unitFile"
                    readOnly: true
                    text: page.details.unitFile
                    textFormat: TextEdit.PlainText
                    font: Kirigami.Theme.fixedWidthFont
                    wrapMode: TextEdit.NoWrap
                    selectByMouse: true
                }
            }
        }
    }
}
