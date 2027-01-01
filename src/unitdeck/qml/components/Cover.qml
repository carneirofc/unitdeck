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
        && heading.implicitWidth + row.spread + tools.width + pad * 4 < width
    readonly property real veil: calm && reach < 0.5 ? 0.76 : 0.88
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

    property var face: []
    readonly property bool posed: !bare && face.length === 4
    readonly property real faceWidth: posed ? (face[2] - face[0]) * 3 : 1
    readonly property real faceHeight: posed ? face[3] - face[1] : 1
    readonly property real low: Math.max(bare || compact ? 0 : Kirigami.Units.gridUnit * 14, words.implicitHeight + pad * 2)
    readonly property real gap: Kirigami.Units.largeSpacing
    readonly property real from: words.x + words.width + Kirigami.Units.gridUnit * 1.5 - edge
    readonly property real till: shelf.x - gap - edge
    readonly property bool roomy: (till - from) / faceWidth >= low - edge * 2
    readonly property string pose: !posed ? "plain" : roomy ? "beside" : compact ? "hidden" : "above"
    readonly property real perch: pose === "above" ? Kirigami.Units.gridUnit * 10 : 0
    readonly property real chin: Math.round(perch * 0.8)
    readonly property bool covered: pose !== "beside" && reach > 0.8
    readonly property real clearing: pose === "beside" ? Math.min(reach + 0.22, portrait.x / Math.max(1, width)) : reach + 0.22
    readonly property rect portrait: posed
        ? Qt.rect(edge + art.x + face[0] * art.width, edge + art.y + face[1] * art.height,
                  (face[2] - face[0]) * art.width, faceHeight * art.height)
        : Qt.rect(0, 0, 0, 0)

    implicitHeight: low + perch
    radius: Kit.Look.cardRadius
    color: bare ? "transparent" : Kirigami.Theme.backgroundColor

    Item {
        id: stage
        anchors.fill: parent
        anchors.margins: cover.edge
        visible: !cover.bare
        clip: true
        readonly property real full: Math.max(width / 3, height)
        readonly property color clear: Qt.alpha(cover.color, 0)

        ArtPicture {
            id: art
            readonly property real space: cover.pose === "above" ? cover.chin - cover.edge : stage.height
            readonly property real fitting: Math.min(space / cover.faceHeight,
                (cover.till - (cover.pose === "above" ? 0 : cover.from)) / cover.faceWidth)
            height: Math.ceil(cover.pose === "beside" ? Math.min(stage.full, fitting)
                : cover.pose === "above" ? fitting
                : cover.pose === "hidden" ? Math.max(stage.full, stage.width / 3 / Math.max(0.1, cover.face[0]))
                : stage.full)
            width: height * 3
            x: cover.pose === "beside" ? Math.min(stage.width - width, cover.till - cover.face[2] * width)
                : cover.pose === "above" ? (cover.till - (cover.face[0] + cover.face[2]) * width) / 2
                : cover.pose === "hidden" ? 0
                : Math.round((stage.width - width) / 2)
            y: {
                const middle = cover.posed && cover.pose !== "hidden" ? (cover.face[1] + cover.face[3]) / 2 : 0.5;
                return Math.min(0, Math.max(space - height, space / 2 - middle * height));
            }
            slot: "cover"
            ratio: 3
            pictures: cover.pictures
            gallery: cover.gallery
        }
        Rectangle {
            x: art.x - 1
            width: Math.round(cover.posed ? cover.face[0] * art.width * 0.8 : 0)
            height: parent.height
            visible: art.x > 0
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0; color: cover.color }
                GradientStop { position: 1; color: stage.clear }
            }
        }
        Rectangle {
            x: art.x + art.width + 1 - width
            width: Math.round(cover.posed ? (1 - cover.face[2]) * art.width * 0.8 : 0)
            height: parent.height
            visible: art.x + art.width < stage.width
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0; color: stage.clear }
                GradientStop { position: 1; color: cover.color }
            }
        }
        Rectangle {
            anchors.fill: parent
            visible: cover.pose !== "above"
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0; color: Qt.alpha(cover.color, cover.veil) }
                GradientStop { position: Math.min(0.98, cover.reach); color: Qt.alpha(cover.color, cover.veil) }
                GradientStop { position: Math.min(0.99, cover.clearing); color: Qt.alpha(cover.color, cover.covered ? cover.veil : 0) }
                GradientStop { position: 1; color: Qt.alpha(cover.color, cover.covered ? cover.veil : 0) }
            }
        }
        Rectangle {
            y: cover.perch - height
            width: parent.width
            height: cover.perch - cover.chin
            visible: cover.pose === "above"
            gradient: Gradient {
                GradientStop { position: 0; color: stage.clear }
                GradientStop { position: 1; color: cover.color }
            }
        }
        Rectangle {
            y: cover.perch - 1
            width: parent.width
            height: parent.height - y
            visible: cover.pose === "above"
            color: cover.color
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
        objectName: "coverWords"
        x: cover.pad
        y: cover.perch + Math.round((cover.height - cover.perch - height) / 2)
        width: Math.min(implicitWidth, cover.width - cover.pad * 2)
        rowSpacing: Kirigami.Units.smallSpacing
        columnSpacing: cover.pad

        RowLayout {
            id: heading
            objectName: "coverHeading"
            Layout.maximumWidth: cover.compact ? shelf.x - cover.pad : -1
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
                fontSizeMode: Text.HorizontalFit
                minimumPointSize: Kirigami.Theme.defaultFont.pointSize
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
        GridLayout {
            id: row
            objectName: "coverCounts"
            readonly property real spread: Array.from(visibleChildren).reduce(
                (sum, item) => sum + item.implicitWidth + columnSpacing, 0)
            columns: spread - Kirigami.Units.largeSpacing * 2 > cover.width - cover.pad * 2 ? 2 : -1
            Layout.row: cover.beside ? 0 : 2
            Layout.column: cover.beside ? 1 : 0
            Layout.rowSpan: cover.beside ? 2 : 1
            Layout.topMargin: cover.beside ? 0 : Kirigami.Units.gridUnit * (cover.compact ? 0.25 : 1)
            Layout.leftMargin: -Kirigami.Units.largeSpacing
            rowSpacing: 0
            columnSpacing: cover.width < Kirigami.Units.gridUnit * 20 ? 0 : Kirigami.Units.largeSpacing
        }
    }
    Rectangle {
        id: shelf
        objectName: "coverTools"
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
