import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Templates as T
import org.kde.kirigami as Kirigami
import Blob.Kit as Kit

T.AbstractButton {
    id: choice

    required property var deck
    property bool chosen: false
    readonly property real edge: Kirigami.Units.smallSpacing

    text: deck.name
    checkable: false
    hoverEnabled: true
    focusPolicy: Qt.StrongFocus
    Keys.onReturnPressed: click()
    Keys.onEnterPressed: click()
    Accessible.role: Accessible.RadioButton
    Accessible.name: text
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
            height: Math.round(width * 0.5)

            ArtPicture {
                width: parent.width
                height: Math.round(parent.height * 0.72)
                ratio: 3
                slot: "cover"
                pictures: choice.deck.pictures
            }
            Row {
                id: suits
                anchors.bottom: parent.bottom
                anchors.horizontalCenter: parent.horizontalCenter
                spacing: choice.edge
                Repeater {
                    model: ["yours", "package", "generated", "transient"]
                    delegate: Rectangle {
                        required property string modelData
                        height: Math.round(preview.height * 0.62)
                        width: Math.round(height / 1.4)
                        radius: Kit.Look.chipRadius / 2
                        color: choice.deck.metal
                        ArtPicture {
                            anchors.fill: parent
                            anchors.margins: 2
                            slot: parent.modelData
                            pictures: choice.deck.pictures
                        }
                    }
                }
            }
        }
        Row {
            anchors.horizontalCenter: parent.horizontalCenter
            y: preview.y + preview.height + choice.edge
            spacing: choice.edge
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
        }
    }
}
