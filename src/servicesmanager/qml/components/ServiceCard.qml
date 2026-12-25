pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami

// A service as a card: name, what it is, its state, quick controls. Dashboard and library grid.
Kirigami.AbstractCard {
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

    showClickFeedback: true
    focusPolicy: Qt.NoFocus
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
        spacing: Kirigami.Units.smallSpacing

        RowLayout {
            Layout.fillWidth: true
            spacing: Kirigami.Units.smallSpacing
            Kirigami.Icon {
                Layout.preferredWidth: Kirigami.Units.iconSizes.smallMedium
                Layout.preferredHeight: Kirigami.Units.iconSizes.smallMedium
                source: card.iconName
                Accessible.name: card.scopeText
            }
            QQC2.Label {
                id: nameLabel
                Layout.fillWidth: true
                text: card.title
                font.bold: true
                elide: Text.ElideRight
                QQC2.ToolTip.visible: card.hovered && truncated
                QQC2.ToolTip.text: card.title
                QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
            }
            Loader {
                Layout.preferredWidth: Kirigami.Units.iconSizes.small
                Layout.preferredHeight: Kirigami.Units.iconSizes.small
                active: card.pinned
                visible: active
                sourceComponent: Kirigami.Icon { source: "pin"; Accessible.name: i18n("Pinned") }
            }
        }
        QQC2.Label {
            Layout.fillWidth: true
            Layout.fillHeight: true
            text: card.description
            color: Kirigami.Theme.disabledTextColor
            wrapMode: Text.Wrap
            maximumLineCount: 2
            elide: Text.ElideRight
            verticalAlignment: Text.AlignTop
        }
        RowLayout {
            Layout.fillWidth: true
            spacing: Kirigami.Units.smallSpacing
            ToneBadge { text: card.statusText; tone: card.tone }
            ToneBadge { text: card.originText; tone: card.origin === "custom" ? "accent" : "neutral" }
            QQC2.Label {
                Layout.fillWidth: true
                text: card.scopeText
                font: Kirigami.Theme.smallFont
                color: Kirigami.Theme.disabledTextColor
                elide: Text.ElideRight
            }
            UnitControls {
                id: controls
                canStart: card.canStart
                canStop: card.canStop
                canRestart: card.canRestart
                busy: card.busy
                onRequested: verb => card.actionRequested(verb)
            }
        }
    }
}
