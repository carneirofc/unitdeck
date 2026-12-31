pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.kirigami.delegates as KD
import Blob.Kit as Kit

// A service as a list row: the style draws hover/selection; IconTitleSubtitle lays it out.
QQC2.ItemDelegate {
    id: row

    required property int index
    required property string key
    required property string name
    required property string title
    required property string description
    required property string scopeText
    required property string suit
    required property string statusText
    required property string tone
    required property string origin
    required property string originText
    required property string since
    required property bool pinned
    required property bool busy
    required property bool canStart
    required property bool canStop
    required property bool canRestart

    property bool held: false
    readonly property bool near: hovered || highlighted || busy || held

    signal activated()
    signal menuRequested()
    signal actionRequested(string verb)

    // Views reuse delegates for other services: a press still under way must not end up acting
    // on the next one. Only then, as switching "enabled" restyles everything inside.
    function dropPress(): void {
        if (row.pressed || (more.item?.pressed ?? false)) {
            enabled = false;
            enabled = true;
        }
    }

    highlighted: ListView.isCurrentItem
    focusPolicy: Qt.NoFocus
    background: Kit.RowFill { control: row; chosen: row.highlighted; soft: true }
    onClicked: { ListView.view.currentIndex = index; activated(); }
    Accessible.name: row.title
    Accessible.description: i18n("%1, %2", statusText, description)

    TapHandler {
        acceptedButtons: Qt.RightButton
        onTapped: { row.ListView.view.currentIndex = row.index; row.menuRequested(); }
    }

    contentItem: RowLayout {
        spacing: Kirigami.Units.largeSpacing
        SuitSign {
            Layout.preferredWidth: Kirigami.Units.iconSizes.small
            Layout.preferredHeight: Kirigami.Units.iconSizes.small
            Layout.leftMargin: Kirigami.Units.smallSpacing
            suit: row.suit
            Accessible.name: row.originText
        }
        KD.TitleSubtitle {
            Layout.fillWidth: true
            title: row.title
            subtitle: row.description
            subtitleColor: Kit.Look.quiet(Kirigami.Theme.textColor, Kirigami.Theme.backgroundColor)
        }
        Loader {
            Layout.preferredWidth: Kirigami.Units.iconSizes.small
            Layout.preferredHeight: Kirigami.Units.iconSizes.small
            active: row.pinned
            visible: active
            sourceComponent: Kirigami.Icon { source: "pin"; isMask: true; color: Kirigami.Theme.highlightColor; Accessible.name: i18n("Pinned") }
        }
        QQC2.Label {
            visible: row.since !== "" && row.width > Kirigami.Units.gridUnit * 36
            text: row.since
            font: Kirigami.Theme.smallFont
            color: Kit.Look.quiet(Kirigami.Theme.textColor, Kirigami.Theme.backgroundColor)
        }
        QQC2.Label {
            visible: row.width > Kirigami.Units.gridUnit * 28
            text: row.scopeText
            textFormat: Text.PlainText
            font: Kirigami.Theme.smallFont
            color: Kit.Look.quiet(Kirigami.Theme.textColor, Kirigami.Theme.backgroundColor)
        }
        StateBand {
            tone: row.tone
            text: row.statusText
            wide: false
        }
        Loader {
            id: more
            Layout.preferredWidth: Kit.Look.controlHeight * 2
            Layout.preferredHeight: Kit.Look.controlHeight
            active: row.near
            sourceComponent: UnitControls {
                canStart: row.canStart
                canStop: row.canStop
                canRestart: row.canRestart
                busy: row.busy
                tabStops: false
                onRequested: verb => row.actionRequested(verb)
                onHeldChanged: row.held = held
                Component.onDestruction: row.held = false
            }
        }
    }
}
