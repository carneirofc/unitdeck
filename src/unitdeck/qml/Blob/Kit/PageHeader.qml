pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami

ColumnLayout {
    id: header

    property string subtitle: ""
    property var actions: page?.actions ?? []

    readonly property Kirigami.Page page: parent as Kirigami.Page
    readonly property QtObject shell: QQC2.ApplicationWindow.window
    readonly property Kirigami.PageRow row: shell?.pageStack ?? null
    readonly property int place: page?.Kirigami.ColumnView.index ?? 0
    readonly property Kirigami.OverlayDrawer drawer: shell?.globalDrawer ?? null

    spacing: Kirigami.Units.smallSpacing

    RowLayout {
        Layout.fillWidth: true
        Layout.topMargin: Math.round(Kirigami.Units.gridUnit * 0.75)
        Layout.bottomMargin: Kirigami.Units.smallSpacing
        Layout.leftMargin: lead.visible ? Kirigami.Units.largeSpacing : Look.side
        Layout.rightMargin: Look.side
        spacing: Kirigami.Units.largeSpacing

        QQC2.ToolButton {
            id: lead
            readonly property bool returns: header.place > 0
            visible: returns || (header.drawer?.modal ?? false)
            readonly property bool closes: returns && (header.row?.wideMode ?? false)
            icon.name: closes ? "window-close-symbolic" : returns ? "go-previous-symbolic" : "application-menu"
            text: closes ? Look.words.close : returns ? Look.words.back : Look.words.menu
            display: QQC2.AbstractButton.IconOnly
            QQC2.ToolTip.text: text
            QQC2.ToolTip.visible: hovered
            QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
            onClicked: {
                if (!returns)
                    header.drawer.open();
                else if (closes)
                    header.row.pop();
                else
                    header.row.goBack();
            }
        }
        ColumnLayout {
            Layout.fillWidth: true
            Layout.minimumWidth: Math.min(heading.implicitWidth, header.width * 0.55)
            spacing: 0
            Kirigami.Heading {
                id: heading
                Layout.fillWidth: true
                text: header.page?.title ?? ""
                textFormat: Text.PlainText
                level: 1
                font.family: Look.displayFont
                font.pointSize: Kirigami.Theme.defaultFont.pointSize * 1.7
                font.weight: Font.Bold
                elide: Text.ElideRight
                maximumLineCount: 1
            }
            QQC2.Label {
                Layout.fillWidth: true
                visible: text !== ""
                text: header.subtitle
                textFormat: Text.PlainText
                font: Kirigami.Theme.smallFont
                color: Look.quiet(Kirigami.Theme.textColor, Kirigami.Theme.backgroundColor)
                elide: Text.ElideRight
            }
        }
        Kirigami.ActionToolBar {
            id: tools
            Layout.fillWidth: true
            Layout.preferredWidth: room
            Layout.maximumWidth: room
            readonly property real room: maximumContentWidth + Look.controlHeight * 1.5
            Layout.minimumHeight: Look.controlHeight
            alignment: Qt.AlignRight
            actions: header.actions
            onVisibleWidthChanged: Qt.callLater(orderForTab)
            Component.onCompleted: Qt.callLater(orderForTab)

            function orderForTab(): void {
                const layout = tools.contentItem;
                const shown = Array.from(layout.children).filter(button => button.visible);
                const onScreen = shown.slice().sort((a, b) => tools.mirrored ? b.x - a.x : a.x - b.x);
                if (shown.some(button => button.activeFocus) || shown.every((button, at) => button === onScreen[at]))
                    return;
                for (const button of onScreen) {
                    button.parent = null;
                    button.parent = layout;
                }
            }
        }
    }
}
