import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import Blob.Kit as Kit

RowLayout {
    id: choice

    required property string slot
    required property string name
    property string note: i18n("From the deck")
    property QtObject gallery: null
    property real ratio: 5 / 7
    readonly property bool owned: gallery?.owned.includes(slot) ?? false
    readonly property bool working: gallery?.busy === slot

    signal picking()

    Layout.fillWidth: true
    Layout.leftMargin: Kirigami.Units.largeSpacing * 1.5
    Layout.rightMargin: Kirigami.Units.largeSpacing * 1.5
    Layout.topMargin: Kirigami.Units.largeSpacing
    Layout.bottomMargin: Kirigami.Units.largeSpacing
    spacing: Kirigami.Units.gridUnit

    Item {
        implicitWidth: Kirigami.Units.gridUnit * 6
        implicitHeight: Kirigami.Units.gridUnit * 3.4
        ArtPicture {
            anchors.centerIn: parent
            height: Math.min(parent.height, parent.width / ratio)
            width: height * ratio
            ratio: choice.ratio
            slot: choice.slot
            pictures: choice.gallery?.pictures ?? {}
            gallery: choice.gallery
        }
    }
    ColumnLayout {
        Layout.fillWidth: true
        spacing: 0
        QQC2.Label {
            Layout.fillWidth: true
            text: choice.name
            elide: Text.ElideRight
        }
        QQC2.Label {
            Layout.fillWidth: true
            text: choice.working ? i18n("Checking the picture…")
                : choice.owned && choice.slot !== "cover" ? i18n("Your picture") : choice.note
            font: Kirigami.Theme.smallFont
            color: Kit.Look.quiet(Kirigami.Theme.textColor, Kirigami.Theme.backgroundColor)
            elide: Text.ElideRight
        }
    }
    QQC2.ToolButton {
        objectName: "reset-" + choice.slot
        visible: choice.owned
        enabled: choice.gallery?.busy === ""
        text: i18n("Use the deck's picture for %1", choice.name)
        icon.name: "edit-reset"
        display: QQC2.AbstractButton.IconOnly
        QQC2.ToolTip.text: text
        QQC2.ToolTip.visible: hovered || visualFocus
        QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
        onClicked: choice.gallery.reset(choice.slot)
    }
    QQC2.Button {
        objectName: "choose-" + choice.slot
        enabled: choice.gallery?.busy === ""
        text: i18n("Choose…")
        Accessible.name: i18n("Choose a picture for %1", choice.name)
        onClicked: choice.picking()
    }
}
