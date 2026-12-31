import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import Blob.Kit as Kit

Rectangle {
    id: cover

    property string title: ""
    property string subtitle: ""
    property string tone: "good"
    property var actions: []
    property QtObject drawer: null
    property var pictures: ({})
    property QtObject gallery: null
    default property alias counts: row.data

    readonly property bool bare: !(pictures.cover ?? "").toString()
    readonly property real edge: Math.round(Kirigami.Units.smallSpacing * 1.25)
    readonly property real pad: Kirigami.Units.gridUnit * 1.4
    readonly property real reach: Math.min(1, (words.x + words.width) / Math.max(1, width))

    Kirigami.Theme.colorSet: Kirigami.Theme.Complementary
    Kirigami.Theme.inherit: false

    implicitHeight: Math.max(bare ? 0 : Kirigami.Units.gridUnit * 14, words.implicitHeight + pad * 2)
    radius: Kit.Look.cardRadius
    color: Kirigami.Theme.backgroundColor

    ArtPicture {
        anchors.fill: parent
        anchors.margins: cover.edge
        visible: !cover.bare
        clip: true
        slot: "cover"
        ratio: 3
        pictures: cover.pictures
        gallery: cover.gallery
    }
    Rectangle {
        anchors.fill: parent
        anchors.margins: cover.edge
        visible: !cover.bare
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0; color: Qt.alpha(cover.color, 0.84) }
            GradientStop { position: Math.min(0.98, cover.reach); color: Qt.alpha(cover.color, 0.8) }
            GradientStop { position: Math.min(0.99, cover.reach + 0.22); color: Qt.alpha(cover.color, cover.reach > 0.8 ? 0.7 : 0) }
            GradientStop { position: 1; color: Qt.alpha(cover.color, cover.reach > 0.8 ? 0.7 : 0) }
        }
    }
    Rectangle {
        anchors.fill: parent
        anchors.margins: cover.edge
        color: "transparent"
        border.width: 1
        border.color: Kirigami.Theme.activeTextColor
    }

    ColumnLayout {
        id: words
        x: cover.pad
        y: Math.round((cover.height - height) / 2)
        width: Math.min(implicitWidth, cover.width - cover.pad * 2)
        spacing: Kirigami.Units.smallSpacing

        RowLayout {
            spacing: Kirigami.Units.smallSpacing
            QQC2.ToolButton {
                visible: cover.drawer?.modal ?? false
                icon.name: "application-menu"
                text: Kit.Look.words.menu
                display: QQC2.AbstractButton.IconOnly
                QQC2.ToolTip.text: text
                QQC2.ToolTip.visible: hovered
                QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
                onClicked: cover.drawer.open()
            }
            Kirigami.Heading {
                Layout.fillWidth: true
                text: cover.title
                textFormat: Text.PlainText
                level: 1
                font.family: Kit.Look.displayFont
                font.pointSize: Kirigami.Theme.defaultFont.pointSize * 2.4
                font.weight: Font.DemiBold
                elide: Text.ElideRight
            }
        }
        RowLayout {
            visible: cover.subtitle !== ""
            spacing: Kirigami.Units.smallSpacing
            StateSign { tone: cover.tone }
            QQC2.Label {
                Layout.fillWidth: true
                text: cover.subtitle
                textFormat: Text.PlainText
                elide: Text.ElideRight
            }
        }
        RowLayout {
            id: row
            Layout.topMargin: Kirigami.Units.gridUnit
            Layout.leftMargin: -Kirigami.Units.largeSpacing
            spacing: Kirigami.Units.largeSpacing
        }
    }
    Rectangle {
        anchors.top: parent.top
        anchors.right: parent.right
        anchors.margins: cover.edge + Kirigami.Units.largeSpacing
        width: tools.width + Kirigami.Units.smallSpacing
        height: tools.height + Kirigami.Units.smallSpacing
        radius: Kit.Look.controlRadius
        color: Qt.alpha(cover.color, cover.bare ? 0 : 0.84)
        Kirigami.ActionToolBar {
            id: tools
            anchors.centerIn: parent
            width: maximumContentWidth + Kit.Look.controlHeight * 1.2
            height: Kit.Look.controlHeight
            alignment: Qt.AlignRight
            display: QQC2.AbstractButton.IconOnly
            actions: cover.actions
        }
    }
}
