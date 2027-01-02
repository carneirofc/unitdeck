pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import QtQuick.Templates as T
import org.kde.kirigami as Kirigami

Kirigami.OverlayDrawer {
    id: sidebar

    property string title: ""
    property string iconName: ""
    property bool rail: false
    property list<T.Action> actions
    property list<T.Action> footerActions
    property Component banner: null

    readonly property bool compact: collapsed && !modal
    readonly property real itemSize: Math.round(Kirigami.Units.gridUnit * 2.3)

    signal chosen()

    function sectioned(list: var): var {
        const rows = [];
        for (const entry of list) {
            const nested = (entry as Kirigami.Action)?.children ?? [];
            if (nested.length === 0) {
                rows.push({ heading: "", entry: entry });
                continue;
            }
            rows.push({ heading: entry.text, entry: null });
            for (const inner of nested)
                rows.push({ heading: "", entry: inner });
        }
        return rows;
    }

    edge: Application.layoutDirection === Qt.RightToLeft ? Qt.RightEdge : Qt.LeftEdge
    handleVisible: false
    collapsible: true
    collapsed: rail
    focus: modal
    collapsedSize: itemSize
    padding: 0
    leftPadding: Kirigami.Units.largeSpacing
    rightPadding: Kirigami.Units.largeSpacing
    topPadding: Look.gap
    bottomPadding: Look.gap

    Kirigami.Theme.colorSet: Kirigami.Theme.Window
    Kirigami.Theme.inherit: false

    function unroll(): void {
        if (modal)
            return;
        collapsible = true;
        collapsed = Qt.binding(() => rail);
        drawerOpen = true;
    }

    onModalChanged: if (!modal) Qt.callLater(unroll)
    onOpened: if (modal) scroller.nextItemInFocusChain(true)?.forceActiveFocus(Qt.TabFocusReason)
    Component.onCompleted: handle.visible = false

    background: Item {
        Kirigami.ShadowedRectangle {
            anchors.fill: parent
            anchors.margins: Kirigami.Units.smallSpacing
            visible: sidebar.modal
            radius: Look.islandRadius
            color: Look.mix(Kirigami.Theme.backgroundColor, Look.wash, 0.06)
            shadow {
                size: Kirigami.Units.gridUnit * 2
                color: Qt.rgba(0, 0, 0, 0.4)
            }
        }
    }

    contentItem: Flickable {
        id: scroller
        implicitWidth: Math.max(Kirigami.Units.gridUnit * 12, column.implicitWidth)
        contentWidth: width
        contentHeight: column.height
        boundsBehavior: Flickable.StopAtBounds
        clip: contentHeight > height

        Rectangle {
            id: bead

            property Item target: null
            property real head: target ? target.y : 0
            property real foot: target ? target.y + target.height : 0
            property bool sinking: true
            readonly property real stretch: target ? Math.max(0, foot - head - target.height) : 0
            readonly property real pinch: Math.min(column.width / 6, stretch * 0.12)

            function settle(next: Item): void {
                sinking = !target || next.y >= target.y;
                target = next;
            }

            visible: target !== null && target.visible
            x: column.x + pinch
            y: head
            width: column.width - pinch * 2
            height: Math.max(0, foot - head)
            radius: Look.controlRadius
            color: Kirigami.Theme.highlightColor

            Behavior on head {
                NumberAnimation {
                    duration: bead.sinking ? Kirigami.Units.veryLongDuration : Kirigami.Units.longDuration
                    easing.type: bead.sinking ? Easing.OutBack : Easing.OutCubic
                }
            }
            Behavior on foot {
                NumberAnimation {
                    duration: bead.sinking ? Kirigami.Units.longDuration : Kirigami.Units.veryLongDuration
                    easing.type: bead.sinking ? Easing.OutCubic : Easing.OutBack
                }
            }
        }

        ColumnLayout {
            id: column
            width: scroller.width
            height: Math.max(implicitHeight, scroller.height)
            spacing: Kirigami.Units.smallSpacing

            RowLayout {
                Layout.fillWidth: true
                Layout.preferredHeight: Math.round(Kirigami.Units.gridUnit * 4)
                Layout.leftMargin: sidebar.compact ? 0 : Kirigami.Units.smallSpacing
                spacing: Kirigami.Units.largeSpacing
                Kirigami.Icon {
                    Layout.alignment: sidebar.compact ? Qt.AlignCenter : Qt.AlignVCenter
                    Layout.preferredWidth: sidebar.compact ? Kirigami.Units.iconSizes.medium : Kirigami.Units.gridUnit * 2.4
                    Layout.preferredHeight: Layout.preferredWidth
                    source: sidebar.iconName
                }
                Kirigami.Heading {
                    Layout.fillWidth: true
                    visible: !sidebar.compact
                    level: 2
                    font.family: Look.displayFont
                    font.weight: Font.Bold
                    text: sidebar.title
                    textFormat: Text.PlainText
                    elide: Text.ElideRight
                }
            }

            Loader {
                Layout.fillWidth: true
                active: sidebar.banner !== null
                visible: active
                sourceComponent: sidebar.banner
            }

            component Rows: Repeater {
                delegate: Loader {
                    id: slot
                    required property var modelData
                    Layout.fillWidth: true
                    visible: (modelData.entry as Kirigami.Action)?.visible ?? true
                    sourceComponent: modelData.entry ? link : heading

                    Component {
                        id: link
                        SidebarItem {
                            action: slot.modelData.entry
                            compact: sidebar.compact
                            onCheckedChanged: if (checked) bead.settle(slot)
                            Component.onCompleted: if (checked) bead.settle(slot)
                            onClicked: {
                                sidebar.chosen();
                                if (sidebar.modal)
                                    sidebar.close();
                            }
                        }
                    }
                    Component {
                        id: heading
                        QQC2.Label {
                            topPadding: Kirigami.Units.largeSpacing
                            leftPadding: Kirigami.Units.gridUnit * 0.9
                            text: sidebar.compact ? "" : slot.modelData.heading
                            font: Kirigami.Theme.smallFont
                            color: Look.quiet(Kirigami.Theme.textColor, Kirigami.Theme.backgroundColor)
                            elide: Text.ElideRight
                        }
                    }
                }
            }

            Rows { model: sidebar.sectioned(sidebar.actions) }
            Item { Layout.fillHeight: true }
            Rows { model: sidebar.sectioned(sidebar.footerActions) }
        }
    }
}
