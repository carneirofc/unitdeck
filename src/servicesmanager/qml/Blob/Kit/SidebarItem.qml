import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import QtQuick.Templates as T
import org.kde.kirigami as Kirigami

T.AbstractButton {
    id: item

    property bool compact: false
    readonly property color ink: checked
        ? Look.readableOn(Kirigami.Theme.highlightColor, Kirigami.Theme.textColor, Kirigami.Theme.backgroundColor)
        : Kirigami.Theme.textColor

    implicitWidth: implicitContentWidth + leftPadding + rightPadding
    implicitHeight: Math.round(Kirigami.Units.gridUnit * 2.3)
    horizontalPadding: compact ? 0 : Kirigami.Units.gridUnit * 0.9
    hoverEnabled: true
    focusPolicy: Qt.StrongFocus
    visible: (action as Kirigami.Action)?.visible ?? true

    QQC2.ToolTip.visible: hovered && (compact || shortcutText !== "")
    QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
    QQC2.ToolTip.text: compact ? text + (shortcutText === "" ? "" : " (" + shortcutText + ")") : shortcutText
    readonly property string shortcutText: hint.nativeText

    Accessible.name: text

    Shortcut {
        id: hint
        enabled: false
        sequences: item.action?.shortcut ? [item.action.shortcut] : []
    }

    Keys.onReturnPressed: click()
    Keys.onDownPressed: nextItemInFocusChain(true)?.forceActiveFocus(Qt.TabFocusReason)
    Keys.onUpPressed: nextItemInFocusChain(false)?.forceActiveFocus(Qt.BacktabFocusReason)

    contentItem: RowLayout {
        spacing: Kirigami.Units.largeSpacing * 1.5
        Kirigami.Icon {
            Layout.alignment: item.compact ? Qt.AlignCenter : Qt.AlignVCenter
            Layout.preferredWidth: Kirigami.Units.iconSizes.smallMedium
            Layout.preferredHeight: Kirigami.Units.iconSizes.smallMedium
            source: item.icon.name
            isMask: true
            color: item.ink
            scale: item.down ? 0.85 : item.hovered ? 1.12 : 1
            Behavior on scale {
                NumberAnimation { duration: Kirigami.Units.longDuration; easing.type: Easing.OutBack }
            }
        }
        QQC2.Label {
            Layout.fillWidth: true
            visible: !item.compact
            text: item.text
            textFormat: Text.PlainText
            color: item.ink
            font.weight: item.checked ? Font.DemiBold : Font.Normal
            elide: Text.ElideRight
            Accessible.ignored: true
        }
    }

    background: Rectangle {
        radius: item.down ? Look.controlRadius * 0.6 : Look.controlRadius
        color: Qt.alpha(Kirigami.Theme.highlightColor, item.checked ? 0 : item.down ? 0.26 : item.hovered ? 0.14 : 0)
        border.width: item.visualFocus ? Look.ringWidth : 0
        border.color: item.checked ? Kirigami.Theme.textColor : Kirigami.Theme.highlightColor
        Behavior on color { ColorAnimation { duration: Kirigami.Units.shortDuration } }
        Behavior on radius {
            NumberAnimation { duration: Kirigami.Units.longDuration; easing.type: Easing.OutBack }
        }
        Spotlight {
            anchors.fill: parent
            control: item
            radius: parent.radius
            tint: item.checked ? item.ink : Kirigami.Theme.highlightColor
            rim: !item.checked
        }
    }
}
