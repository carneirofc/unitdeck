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
    property var scene: ({})
    property QtObject gallery: null
    property bool compact: false
    property bool still: false
    property bool seen: true
    default property alias counts: row.data

    readonly property var inks: scene.inks ?? ({})
    readonly property bool bare: !scene.source
    readonly property real edge: Math.round(Kirigami.Units.smallSpacing * 1.25)
    readonly property real pad: Kirigami.Units.gridUnit * (compact ? 1.6 : 1.7)
    readonly property bool beside: compact
        && heading.implicitWidth + row.spread + tools.width + pad * 4 < width
    readonly property real reach: Math.min(1, (words.x + words.width) / Math.max(1, width))
    readonly property real low: Math.max(bare || compact ? 0 : Math.max(Kirigami.Units.gridUnit * 15, Math.min(Kirigami.Units.gridUnit * 19, width * 0.295)),
                                         words.implicitHeight + (bare ? 0 : (compact ? inset : pad) * 2), tools.height + (bare ? 0 : inset * 2))
    readonly property real inset: Math.round(Kirigami.Units.gridUnit * (bare ? 0 : 0.95))
    readonly property string pose: bare ? "plain" : stage.pose
    readonly property real perch: pose === "above" ? Kirigami.Units.gridUnit * 13 : 0
    readonly property real chin: edge + stage.chin
    readonly property rect portrait: bare ? Qt.rect(0, 0, 0, 0)
        : Qt.rect(edge + stage.portrait.x, edge + stage.portrait.y, stage.portrait.width, stage.portrait.height)

    property var last: ({})
    onSceneChanged: {
        past.sourceComponent = null;
        if (!still && Kit.Look.motion > 0 && visible && last.source && scene.source && last.source !== scene.source)
            past.sourceComponent = before;
        last = scene;
    }

    Kirigami.Theme.inherit: false
    Kirigami.Theme.backgroundColor: inks.ground ?? parent.Kirigami.Theme.backgroundColor
    Kirigami.Theme.textColor: inks.text ?? parent.Kirigami.Theme.textColor
    Kirigami.Theme.disabledTextColor: inks.quiet ?? parent.Kirigami.Theme.disabledTextColor
    Kirigami.Theme.highlightColor: inks.accent ?? parent.Kirigami.Theme.highlightColor
    Kirigami.Theme.activeTextColor: inks.active ?? parent.Kirigami.Theme.activeTextColor
    Kirigami.Theme.positiveTextColor: inks.good ?? parent.Kirigami.Theme.positiveTextColor
    Kirigami.Theme.neutralTextColor: inks.warn ?? parent.Kirigami.Theme.neutralTextColor
    Kirigami.Theme.negativeTextColor: inks.bad ?? parent.Kirigami.Theme.negativeTextColor

    implicitHeight: Math.round(pose === "above" ? perch + words.implicitHeight + pad * 1.4 : low)
    radius: Kit.Look.cardRadius
    color: bare ? "transparent" : Kirigami.Theme.backgroundColor

    component Stage: CoverStage {
        gallery: cover.gallery
        compact: cover.compact
        from: words.x + words.width + Kirigami.Units.gridUnit * 1.5 - cover.edge
        till: tools.x - Kirigami.Units.gridUnit * 1.25 - cover.edge
        reach: cover.reach
        rest: cover.low - cover.edge * 2
        perch: cover.perch
        slack: Math.round(Kirigami.Units.gridUnit * 0.35)
    }

    Stage {
        id: stage
        anchors.fill: parent
        anchors.margins: cover.edge
        visible: !cover.bare
        scene: cover.scene
        ground: cover.color
        alive: !cover.still
        seen: cover.seen
    }
    Loader {
        id: past
        anchors.fill: stage
        sourceComponent: null
    }
    Component {
        id: before
        Stage {
            readonly property bool opposite: Math.abs(Kit.Look.luminance(ground) - Kit.Look.luminance(cover.color)) > 0.2
            Component.onCompleted: scene = cover.last
            ground: scene.inks?.ground ?? cover.color
            NumberAnimation on opacity {
                running: stage.ready
                from: 1
                to: 0
                duration: Kirigami.Units.veryLongDuration
                easing.type: Easing.InOutQuad
                onFinished: past.sourceComponent = null
            }
        }
    }
    BorderImage {
        width: parent.width * 2
        height: parent.height * 2
        scale: 0.5
        transformOrigin: Item.TopLeft
        visible: !cover.bare
        source: cover.scene.frame ?? ""
        border { left: 64; top: 64; right: 64; bottom: 64 }
        asynchronous: true
    }

    readonly property real legible: past.item?.opposite ? Math.max(0, 1 - past.item.opacity * 1.4) : 1

    GridLayout {
        id: words
        opacity: cover.legible
        objectName: "coverWords"
        x: cover.bare ? 0 : cover.pad
        y: cover.pose === "above" ? cover.height - height - cover.pad
            : Math.round((cover.height - height) / 2)
        width: Math.min(implicitWidth, cover.width - cover.pad * 2)
        rowSpacing: Kirigami.Units.smallSpacing
        columnSpacing: cover.pad

        RowLayout {
            id: heading
            objectName: "coverHeading"
            Layout.maximumWidth: cover.compact ? tools.x - cover.pad : -1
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
    CoverTools {
        id: tools
        opacity: cover.legible
        objectName: "coverTools"
        x: parent.width - width - cover.inset
        y: !upright && !cover.beside ? cover.inset : Math.round(((cover.perch > 0 ? cover.perch : parent.height) - height) / 2)
        upright: !cover.compact && !cover.bare
        actions: cover.actions
    }
}
