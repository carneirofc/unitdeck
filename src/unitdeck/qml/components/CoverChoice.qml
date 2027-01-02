import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Templates as T
import org.kde.kirigami as Kirigami
import Blob.Kit as Kit

T.AbstractButton {
    id: choice

    property var picture: ""
    property string note: ""
    property string emptyIcon: ""
    property bool chosen: false
    readonly property real edge: Kirigami.Units.smallSpacing
    readonly property bool empty: picture.toString() === ""

    checkable: false
    hoverEnabled: true
    focusPolicy: Qt.StrongFocus
    Keys.onReturnPressed: click()
    Keys.onEnterPressed: click()
    Accessible.role: Accessible.RadioButton
    Accessible.name: text
    Accessible.description: note
    Accessible.checked: chosen
    implicitHeight: preview.height + label.implicitHeight + edge * 5

    HoverHandler { cursorShape: Qt.PointingHandCursor }

    background: Rectangle {
        radius: Kit.Look.controlRadius
        color: Qt.alpha(Kit.Look.wash, choice.chosen ? 0.16 : choice.hovered ? 0.1 : 0)
        border.width: choice.visualFocus ? Kit.Look.ringWidth * 1.5 : choice.chosen ? Kit.Look.ringWidth : 1
        border.color: choice.visualFocus || choice.chosen ? Kirigami.Theme.highlightColor
            : Qt.alpha(Kirigami.Theme.textColor, 0.2)
    }

    contentItem: Item {
        Item {
            id: preview
            x: choice.edge * 1.5
            y: x
            width: choice.width - x * 2
            height: Math.round(width / 3)
            clip: true
            ArtPicture {
                anchors.fill: parent
                visible: !choice.empty
                ratio: 3
                slot: "cover"
                pictures: ({ cover: choice.empty ? [] : [choice.picture] })
            }
            Rectangle {
                anchors.fill: parent
                visible: choice.empty
                radius: Kit.Look.chipRadius
                color: Qt.alpha(Kirigami.Theme.textColor, 0.05)
                Kirigami.Icon {
                    anchors.centerIn: parent
                    width: Kirigami.Units.iconSizes.medium
                    height: width
                    source: choice.emptyIcon
                    opacity: 0.7
                }
            }
        }
        Row {
            x: preview.x + Kirigami.Units.smallSpacing
            y: preview.y + preview.height + choice.edge
            spacing: Kirigami.Units.smallSpacing
            StateSign {
                anchors.verticalCenter: parent.verticalCenter
                visible: choice.chosen
                tone: "accent"
            }
            QQC2.Label {
                id: label
                text: choice.text
                textFormat: Text.PlainText
                font.weight: choice.chosen ? Font.DemiBold : Font.Normal
            }
            QQC2.Label {
                anchors.baseline: label.baseline
                width: Math.min(implicitWidth, preview.width - x - parent.spacing * 2)
                text: choice.note
                textFormat: Text.PlainText
                elide: Text.ElideRight
                font: Kirigami.Theme.smallFont
                color: Kit.Look.quiet(Kirigami.Theme.textColor, Kirigami.Theme.backgroundColor)
            }
        }
    }
}
