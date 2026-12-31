import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Templates as T
import org.kde.kirigami as Kirigami
import Blob.Kit as Kit

T.AbstractButton {
    id: count

    property int value: 0
    property string label: ""
    property string detail: ""
    property string tone: ""
    property string suit: ""
    property bool small: false

    implicitWidth: Math.max(number.implicitWidth, caption.implicitWidth) + leftPadding + rightPadding
    implicitHeight: number.implicitHeight + caption.implicitHeight + topPadding + bottomPadding
    horizontalPadding: Kirigami.Units.largeSpacing
    verticalPadding: Kirigami.Units.smallSpacing
    hoverEnabled: true
    focusPolicy: Qt.StrongFocus
    Keys.onReturnPressed: click()
    Keys.onEnterPressed: click()
    Accessible.name: i18n("%1: %2", label, value)
    Accessible.description: detail

    QQC2.ToolTip.text: detail
    QQC2.ToolTip.visible: detail !== "" && (hovered || visualFocus)
    QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay

    HoverHandler { cursorShape: Qt.PointingHandCursor }

    contentItem: Item {
        QQC2.Label {
            id: number
            text: count.value
            font.family: Kit.Look.displayFont
            font.pointSize: Kirigami.Theme.defaultFont.pointSize * (count.small ? 1.7 : 2.6)
            font.weight: Font.DemiBold
            color: count.tone === "bad" ? Kirigami.Theme.negativeTextColor : Kirigami.Theme.textColor
        }
        Row {
            id: caption
            anchors.top: number.bottom
            spacing: Kirigami.Units.smallSpacing
            StateSign {
                anchors.verticalCenter: parent.verticalCenter
                visible: count.tone !== ""
                tone: count.tone === "" ? "neutral" : count.tone
            }
            SuitSign {
                anchors.verticalCenter: parent.verticalCenter
                visible: count.suit !== ""
                width: Math.round(Kirigami.Units.iconSizes.small * 0.8)
                height: width
                suit: count.suit
                color: Kirigami.Theme.activeTextColor
            }
            QQC2.Label {
                text: count.label
                font.weight: Font.Medium
            }
        }
    }

    background: Rectangle {
        radius: Kit.Look.controlRadius
        color: Qt.alpha(Kit.Look.wash, count.down ? 0.3 : count.hovered ? 0.18 : 0)
        border.width: count.visualFocus ? Kit.Look.ringWidth : 0
        border.color: Kirigami.Theme.highlightColor
        Behavior on color { ColorAnimation { duration: Kirigami.Units.shortDuration } }
    }
}
