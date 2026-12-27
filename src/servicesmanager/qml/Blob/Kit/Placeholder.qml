import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import QtQuick.Templates as T
import org.kde.kirigami as Kirigami

ColumnLayout {
    id: placeholder

    property string text: ""
    property string explanation: ""
    property T.Action helpfulAction: null
    property alias icon: art.icon

    signal linkActivated(string link)

    spacing: Kirigami.Units.largeSpacing

    Accessible.role: Accessible.StaticText
    Accessible.name: explanation === "" ? text : text + ". " + explanation

    readonly property Kirigami.Action art: Kirigami.Action { id: art }

    BlobIcon {
        Layout.alignment: Qt.AlignHCenter
        Layout.bottomMargin: Kirigami.Units.smallSpacing
        visible: source !== ""
        source: art.icon.name
        iconSize: Kirigami.Units.iconSizes.large
    }
    Kirigami.Heading {
        Layout.fillWidth: true
        text: placeholder.text
        textFormat: Text.PlainText
        level: 2
        font.weight: Font.DemiBold
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.Wrap
        Accessible.ignored: true
    }
    Kirigami.SelectableLabel {
        Layout.fillWidth: true
        Layout.maximumWidth: Kirigami.Units.gridUnit * 30
        Layout.alignment: Qt.AlignHCenter
        visible: text !== ""
        text: placeholder.explanation
        color: Look.quiet(Kirigami.Theme.textColor, Kirigami.Theme.backgroundColor)
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.Wrap
        onLinkActivated: link => placeholder.linkActivated(link)
    }
    QQC2.Button {
        Layout.alignment: Qt.AlignHCenter
        Layout.topMargin: Kirigami.Units.smallSpacing
        visible: placeholder.helpfulAction !== null && placeholder.helpfulAction.enabled
        highlighted: true
        action: placeholder.helpfulAction
    }
}
