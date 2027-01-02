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
    property url picture

    signal linkActivated(string link)

    spacing: Kirigami.Units.largeSpacing

    Accessible.role: Accessible.StaticText
    Accessible.name: explanation === "" ? text : text + ". " + explanation

    readonly property Kirigami.Action art: Kirigami.Action { id: art }

    Rectangle {
        Layout.alignment: Qt.AlignHCenter
        Layout.bottomMargin: Kirigami.Units.largeSpacing
        visible: drawn.status === Image.Ready
        implicitWidth: Kirigami.Units.gridUnit * 7
        implicitHeight: Math.round(implicitWidth * 1.4)
        radius: Look.cardRadius
        color: Look.mix(Kirigami.Theme.backgroundColor, Look.wash, 0.07)
        border.width: 1
        border.color: Look.mix(color, Kirigami.Theme.textColor, 0.16)
        rotation: -4
        antialiasing: true
        Image {
            id: drawn
            anchors.fill: parent
            anchors.margins: Kirigami.Units.smallSpacing
            source: placeholder.picture
            sourceSize.width: Math.ceil(width * Screen.devicePixelRatio)
            asynchronous: true
            fillMode: Image.PreserveAspectCrop
            antialiasing: true
        }
    }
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
