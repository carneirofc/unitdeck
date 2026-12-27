import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import Blob.Kit as Kit

// A dashboard number: clicking it opens the library filtered to what it counts.
Kit.Card {
    id: tile

    property int value: 0
    property string label: ""
    property string detail: ""
    property string iconName: ""
    property string tone: "neutral"  // the number's colour: neutral | good | bad | accent

    readonly property color toneColor: tone === "bad" ? Kirigami.Theme.negativeTextColor
        : tone === "good" ? Kirigami.Theme.positiveTextColor : Kirigami.Theme.highlightColor

    Layout.fillWidth: true
    Layout.fillHeight: true
    padding: Kirigami.Units.gridUnit
    tinted: tone !== "neutral"
    tint: toneColor
    Accessible.name: i18n("%1: %2", label, value)

    contentItem: RowLayout {
        spacing: Kirigami.Units.gridUnit
        Kit.BlobIcon {
            source: tile.iconName
            seedText: tile.iconName
            tone: tile.toneColor
            filled: true
            lively: tile.hovered
            iconSize: Kirigami.Units.iconSizes.medium
        }
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 0
            QQC2.Label {
                text: tile.value
                font.pointSize: Kirigami.Theme.defaultFont.pointSize * 2.2
                font.weight: Font.Bold
            }
            QQC2.Label {
                Layout.fillWidth: true
                text: tile.label
                font.weight: Font.DemiBold
                elide: Text.ElideRight
            }
            QQC2.Label {
                Layout.fillWidth: true
                visible: text !== ""
                text: tile.detail
                font: Kirigami.Theme.smallFont
                color: Kit.Look.quiet(Kirigami.Theme.textColor, Kirigami.Theme.backgroundColor)
                wrapMode: Text.Wrap
                maximumLineCount: 2
                elide: Text.ElideRight
            }
        }
    }
}
