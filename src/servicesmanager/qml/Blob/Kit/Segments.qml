pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Templates as T
import org.kde.kirigami as Kirigami

T.Control {
    id: segments

    property var options: []
    property string value: ""

    signal chosen(string value)

    readonly property Item current: {
        const at = options.findIndex(option => option.value === value);
        return at >= 0 && at < slots.count ? slots.itemAt(at) : null;
    }

    implicitWidth: implicitContentWidth + leftPadding + rightPadding
    implicitHeight: implicitContentHeight + topPadding + bottomPadding
    padding: Look.ringWidth

    background: Rectangle {
        radius: Look.controlRadius
        color: Look.mix(Kirigami.Theme.backgroundColor, Kirigami.Theme.highlightColor, 0.1)

        Rectangle {
            property real near: segments.current ? segments.current.x : 0
            property real far: segments.current ? segments.current.x + segments.current.width : 0
            x: segments.leftPadding + near
            y: segments.topPadding
            width: Math.max(0, far - near)
            height: parent.height - segments.topPadding - segments.bottomPadding
            radius: Look.nested(Look.controlRadius, Look.ringWidth)
            color: Kirigami.Theme.highlightColor
            Behavior on near { NumberAnimation { duration: Kirigami.Units.longDuration; easing.type: Easing.OutBack } }
            Behavior on far { NumberAnimation { duration: Kirigami.Units.veryLongDuration; easing.type: Easing.OutBack } }
        }
    }

    contentItem: Row {
        Repeater {
            id: slots
            model: segments.options
            delegate: T.AbstractButton {
                id: slot
                required property var modelData
                text: modelData.text
                checked: segments.value === modelData.value
                implicitWidth: implicitContentWidth + leftPadding + rightPadding
                implicitHeight: Look.controlHeight - Look.ringWidth * 2
                horizontalPadding: Kirigami.Units.gridUnit * 0.8
                hoverEnabled: true
                focusPolicy: Qt.StrongFocus
                Accessible.role: Accessible.RadioButton
                Accessible.name: text
                Keys.onReturnPressed: click()
                Keys.onEnterPressed: click()
                onClicked: segments.chosen(modelData.value)
                HoverHandler { cursorShape: Qt.PointingHandCursor }
                contentItem: QQC2.Label {
                    text: slot.text
                    textFormat: Text.PlainText
                    verticalAlignment: Text.AlignVCenter
                    color: slot.checked
                        ? Look.readableOn(Kirigami.Theme.highlightColor, Kirigami.Theme.textColor, Kirigami.Theme.backgroundColor)
                        : Kirigami.Theme.textColor
                }
                background: Rectangle {
                    radius: Look.nested(Look.controlRadius, Look.ringWidth)
                    color: Qt.alpha(Kirigami.Theme.highlightColor, slot.hovered && !slot.checked ? 0.16 : 0)
                    border.width: slot.visualFocus ? Look.ringWidth : 0
                    border.color: slot.checked ? Kirigami.Theme.textColor : Kirigami.Theme.highlightColor
                }
            }
        }
    }
}
