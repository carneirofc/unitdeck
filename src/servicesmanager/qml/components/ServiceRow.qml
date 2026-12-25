pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.kirigami.delegates as KD

// A service as a list row: the style draws hover/selection; IconTitleSubtitle lays it out.
QQC2.ItemDelegate {
    id: row

    required property int index
    required property string key
    required property string name
    required property string title
    required property string description
    required property string scopeText
    required property string iconName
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

    signal activated()
    signal menuRequested()
    signal actionRequested(string verb)

    // Views reuse delegates for other services: a press still under way must not end up acting
    // on the next one. Only then, as switching "enabled" restyles everything inside.
    function dropPress(): void {
        if (row.pressed || controls.pressed) {
            enabled = false;
            enabled = true;
        }
    }

    highlighted: ListView.isCurrentItem
    focusPolicy: Qt.NoFocus
    onClicked: { ListView.view.currentIndex = index; activated(); }
    Accessible.name: row.title
    Accessible.description: i18n("%1, %2", statusText, description)

    TapHandler {
        acceptedButtons: Qt.RightButton
        onTapped: { row.ListView.view.currentIndex = row.index; row.menuRequested(); }
    }

    contentItem: RowLayout {
        spacing: Kirigami.Units.largeSpacing
        KD.IconTitleSubtitle {
            Layout.fillWidth: true
            icon.name: row.iconName
            title: row.title
            subtitle: row.description
            selected: row.highlighted
        }
        Loader {
            Layout.preferredWidth: Kirigami.Units.iconSizes.small
            Layout.preferredHeight: Kirigami.Units.iconSizes.small
            active: row.pinned
            visible: active
            sourceComponent: Kirigami.Icon { source: "pin"; Accessible.name: i18n("Pinned") }
        }
        QQC2.Label {
            visible: row.since !== "" && row.width > Kirigami.Units.gridUnit * 36
            text: row.since
            font: Kirigami.Theme.smallFont
            color: Kirigami.Theme.disabledTextColor
        }
        ToneBadge {
            visible: text !== "" && row.width > Kirigami.Units.gridUnit * 28
            text: row.originText
            tone: row.origin === "custom" ? "accent" : "neutral"
        }
        ToneBadge { text: row.statusText; tone: row.tone }
        UnitControls {
            id: controls
            canStart: row.canStart
            canStop: row.canStop
            canRestart: row.canRestart
            busy: row.busy
            onRequested: verb => row.actionRequested(verb)
        }
    }
}
