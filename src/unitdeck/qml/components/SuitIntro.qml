import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import Blob.Kit as Kit

RowLayout {
    id: intro

    property string suit: ""
    property string tone: "neutral"
    property var pictures: ({})
    property QtObject gallery: null
    property url frames
    property int face: 0

    readonly property var story: {
        switch (suit) {
        case "yours": return [i18n("One of yours"), i18n("Its unit file was written on this machine, by you or an administrator.")];
        case "package": return [i18n("From a package"), i18n("Its unit file came with installed software. Edits belong in a drop-in file.")];
        case "generated": return [i18n("Generated"), i18n("systemd made its unit file from other settings, such as autostart entries.")];
        case "transient": return [i18n("Transient"), i18n("A running program created it. It has no lasting unit file and goes when it stops.")];
        default: return [i18n("Missing"), i18n("Other units refer to it, but it has no unit file.")];
        }
    }

    spacing: Kirigami.Units.gridUnit

    Rectangle {
        id: miniature
        readonly property real edge: Math.round(width * 0.058)
        implicitWidth: Kirigami.Units.gridUnit * 6.5
        implicitHeight: Math.round(implicitWidth * 1.4)
        radius: Kit.Look.cardRadius
        color: Kit.Look.mix(Kirigami.Theme.backgroundColor, Kit.Look.wash, 0.07)
        border.width: 1
        border.color: intro.tone === "bad" ? Kirigami.Theme.negativeTextColor
            : Kit.Look.mix(color, Kirigami.Theme.textColor, 0.16)
        ArtPicture {
            anchors.fill: parent
            anchors.margins: miniature.edge
            slot: intro.suit
            face: intro.face
            pictures: intro.pictures
            gallery: intro.gallery
            rotation: intro.tone === "bad" ? 180 : 0
            opacity: intro.tone === "neutral" ? 0.42 : 1
        }
        CardFrame {
            anchors.fill: parent
            suit: intro.suit === "" ? "missing" : intro.suit
            frames: intro.frames
        }
    }
    ColumnLayout {
        Layout.fillWidth: true
        spacing: Kirigami.Units.smallSpacing
        RowLayout {
            spacing: Kirigami.Units.largeSpacing
            SuitSign { suit: intro.suit }
            Kirigami.Heading {
                Layout.fillWidth: true
                level: 2
                text: intro.story[0]
                font.family: Kit.Look.displayFont
                font.weight: Font.DemiBold
                wrapMode: Text.Wrap
            }
        }
        QQC2.Label {
            Layout.fillWidth: true
            text: intro.story[1]
            color: Kit.Look.quiet(Kirigami.Theme.textColor, Kirigami.Theme.backgroundColor)
            wrapMode: Text.Wrap
        }
    }
}
