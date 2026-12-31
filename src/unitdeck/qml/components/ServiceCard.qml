pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import Blob.Kit as Kit

// A service as a card: name, what it is, its state, quick controls. Dashboard and library grid.
Kit.Card {
    id: card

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
    required property string fileStateText
    required property string since
    required property bool pinned
    required property bool busy
    required property bool canStart
    required property bool canStop
    required property bool canRestart

    property bool tabStops: true

    signal activated()
    signal menuRequested()
    signal actionRequested(string verb)

    // Views reuse delegates for other services: a press still under way must not end up acting
    // on the next one. Only then, as switching "enabled" restyles everything inside.
    function dropPress(): void {
        if (card.pressed || controls.pressed) {
            enabled = false;
            enabled = true;
        }
    }

    focusPolicy: tabStops ? Qt.StrongFocus : Qt.NoFocus
    Keys.onMenuPressed: event => {
        event.accepted = tabStops;
        if (tabStops)
            menuRequested();
    }
    onClicked: activated()
    Accessible.name: card.title
    Accessible.description: i18n("%1, %2", statusText, description)

    TapHandler {
        acceptedButtons: Qt.RightButton
        onTapped: card.menuRequested()
    }
    TapHandler {  // touch: long-press opens the menu
        acceptedDevices: PointerDevice.TouchScreen
        onLongPressed: card.menuRequested()
    }

    contentItem: ColumnLayout {
        spacing: Kirigami.Units.largeSpacing

        RowLayout {
            Layout.fillWidth: true
            spacing: Kirigami.Units.largeSpacing
            Kit.BlobIcon {
                source: card.iconName
                seedText: card.tone
                tone: badge.toneColor
                lively: card.hovered
                Accessible.name: card.scopeText
            }
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 0
                QQC2.Label {
                    Layout.fillWidth: true
                    text: card.title
                    font.weight: Font.DemiBold
                    elide: Text.ElideRight
                    QQC2.ToolTip.visible: card.hovered && truncated
                    QQC2.ToolTip.text: card.title
                    QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
                }
                QQC2.Label {
                    Layout.fillWidth: true
                    text: card.scopeText
                    font: Kirigami.Theme.smallFont
                    color: Kit.Look.quiet(Kirigami.Theme.textColor, Kirigami.Theme.backgroundColor)
                    elide: Text.ElideRight
                }
            }
            Loader {
                Layout.preferredWidth: Kirigami.Units.iconSizes.small
                Layout.preferredHeight: Kirigami.Units.iconSizes.small
                Layout.alignment: Qt.AlignTop
                active: card.pinned
                visible: active
                sourceComponent: Kirigami.Icon {
                    source: "pin"
                    isMask: true
                    color: Kirigami.Theme.highlightColor
                    Accessible.name: i18n("Pinned")
                }
            }
        }
        QQC2.Label {
            Layout.fillWidth: true
            Layout.fillHeight: true
            text: card.description
            color: Kit.Look.quiet(Kirigami.Theme.textColor, Kirigami.Theme.backgroundColor)
            wrapMode: Text.Wrap
            maximumLineCount: 2
            elide: Text.ElideRight
            verticalAlignment: Text.AlignTop
        }
        RowLayout {
            Layout.fillWidth: true
            spacing: Kirigami.Units.smallSpacing
            Kit.Badge { id: badge; text: card.statusText; tone: card.tone; dot: true }
            Kit.Badge { text: card.originText; tone: card.origin === "custom" ? "accent" : "neutral" }
            Item { Layout.fillWidth: true }
            UnitControls {
                id: controls
                canStart: card.canStart
                canStop: card.canStop
                canRestart: card.canRestart
                busy: card.busy
                tabStops: card.tabStops
                onRequested: verb => card.actionRequested(verb)
            }
        }
    }
}
