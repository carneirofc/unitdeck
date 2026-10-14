import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami

// A dashboard number: clicking it opens the library filtered to what it counts.
Kirigami.AbstractCard {
    id: tile

    property int value: 0
    property string label: ""
    property string detail: ""
    property string iconName: ""
    property string tone: "neutral"  // the number's colour: neutral | good | bad | accent

    showClickFeedback: true
    Accessible.name: i18n("%1: %2", label, value)

    contentItem: RowLayout {
        spacing: Kirigami.Units.largeSpacing
        Kirigami.Icon {
            Layout.preferredWidth: Kirigami.Units.iconSizes.medium
            Layout.preferredHeight: Kirigami.Units.iconSizes.medium
            source: tile.iconName
        }
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 0
            Kirigami.Heading {
                level: 1
                text: tile.value
                color: tile.tone === "bad" ? Kirigami.Theme.negativeTextColor
                     : tile.tone === "good" ? Kirigami.Theme.positiveTextColor
                     : tile.tone === "accent" ? Kirigami.Theme.highlightColor
                     : Kirigami.Theme.textColor
            }
            QQC2.Label {
                Layout.fillWidth: true
                text: tile.label
                elide: Text.ElideRight
            }
            QQC2.Label {
                Layout.fillWidth: true
                visible: text !== ""
                text: tile.detail
                font: Kirigami.Theme.smallFont
                color: Kirigami.Theme.disabledTextColor
                elide: Text.ElideRight
            }
        }
    }
}
