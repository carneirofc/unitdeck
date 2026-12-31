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

    property var inks: ({})
    readonly property bool bare: (pictures.cover ?? []).length === 0
    readonly property real edge: Math.round(Kirigami.Units.smallSpacing * 1.25)
    readonly property real pad: Kirigami.Units.gridUnit * (compact ? 0.9 : 1.4)
    property bool calm: false
    property bool compact: false
    readonly property bool beside: compact
        && heading.implicitWidth + row.implicitWidth + tools.width + pad * 4 < width
    readonly property real veil: calm && reach < 0.5 ? 0.66 : 0.88
    readonly property real reach: Math.min(1, (words.x + words.width) / Math.max(1, width))

    Kirigami.Theme.inherit: false
    Kirigami.Theme.backgroundColor: inks.ground ?? parent.Kirigami.Theme.backgroundColor
    Kirigami.Theme.textColor: inks.text ?? parent.Kirigami.Theme.textColor
    Kirigami.Theme.disabledTextColor: inks.quiet ?? parent.Kirigami.Theme.disabledTextColor
    Kirigami.Theme.highlightColor: inks.accent ?? parent.Kirigami.Theme.highlightColor
    Kirigami.Theme.activeTextColor: inks.active ?? parent.Kirigami.Theme.activeTextColor
    Kirigami.Theme.positiveTextColor: inks.good ?? parent.Kirigami.Theme.positiveTextColor
    Kirigami.Theme.neutralTextColor: inks.warn ?? parent.Kirigami.Theme.neutralTextColor
    Kirigami.Theme.negativeTextColor: inks.bad ?? parent.Kirigami.Theme.negativeTextColor

    implicitHeight: Math.max(bare || compact ? 0 : Kirigami.Units.gridUnit * 14, words.implicitHeight + pad * 2)
    radius: Kit.Look.cardRadius
    color: bare ? "transparent" : Kirigami.Theme.backgroundColor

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
            GradientStop { position: 0; color: Qt.alpha(cover.color, cover.veil) }
            GradientStop { position: Math.min(0.98, cover.reach); color: Qt.alpha(cover.color, cover.veil) }
            GradientStop { position: Math.min(0.99, cover.reach + 0.22); color: Qt.alpha(cover.color, cover.reach > 0.8 ? cover.veil : 0) }
            GradientStop { position: 1; color: Qt.alpha(cover.color, cover.reach > 0.8 ? cover.veil : 0) }
        }
    }
    Rectangle {
        anchors.fill: parent
        anchors.margins: cover.edge
        visible: !cover.bare
        color: "transparent"
        border.width: 1
        border.color: Kirigami.Theme.activeTextColor
    }

    GridLayout {
        id: words
        x: cover.pad
        y: Math.round((cover.height - height) / 2)
        width: Math.min(implicitWidth, cover.width - cover.pad * 2)
        rowSpacing: Kirigami.Units.smallSpacing
        columnSpacing: cover.pad

        RowLayout {
            id: heading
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
                font.pointSize: Kirigami.Theme.defaultFont.pointSize * (cover.compact ? 1.8 : 2.4)
                font.weight: Font.DemiBold
                elide: Text.ElideRight
            }
        }
        RowLayout {
            Layout.row: 1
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
            Layout.row: cover.beside ? 0 : 2
            Layout.column: cover.beside ? 1 : 0
            Layout.rowSpan: cover.beside ? 2 : 1
            Layout.topMargin: cover.beside ? 0 : Kirigami.Units.gridUnit * (cover.compact ? 0.25 : 1)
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
        color: cover.color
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
