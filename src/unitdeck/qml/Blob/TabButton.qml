import QtQuick
import QtQuick.Templates as T
import org.kde.kirigami as Kirigami
import Blob.Kit

T.TabButton {
    id: control

    implicitWidth: implicitContentWidth + leftPadding + rightPadding
    implicitHeight: Math.max(implicitContentHeight + topPadding + bottomPadding, Look.controlHeight)
    width: implicitWidth
    hoverEnabled: true
    horizontalPadding: Kirigami.Units.gridUnit
    icon.width: Kirigami.Units.iconSizes.small
    icon.height: Kirigami.Units.iconSizes.small

    Kirigami.MnemonicData.enabled: enabled && visible
    Kirigami.MnemonicData.controlType: Kirigami.MnemonicData.SecondaryControl
    Kirigami.MnemonicData.label: text

    Shortcut {
        enabled: !(RegExp(/\&[^\&]/).test(control.text))
        sequence: control.Kirigami.MnemonicData.sequence
        onActivated: control.animateClick()
    }

    HoverHandler { cursorShape: Qt.PointingHandCursor }

    Keys.onReturnPressed: click()
    Keys.onEnterPressed: click()

    contentItem: ButtonContent {
        control: control
        label: control.Kirigami.MnemonicData.richTextLabel
        ink: control.checked
            ? Look.readableOn(Kirigami.Theme.highlightColor, Kirigami.Theme.textColor, Kirigami.Theme.backgroundColor)
            : control.enabled ? Kirigami.Theme.textColor : Kirigami.Theme.disabledTextColor
    }

    background: Rectangle {
        radius: Look.controlRadius
        color: Qt.alpha(Kirigami.Theme.highlightColor, control.hovered && !control.checked ? 0.16 : 0)
        border.width: control.visualFocus ? Look.ringWidth : 0
        border.color: control.checked ? Kirigami.Theme.textColor : Kirigami.Theme.highlightColor
    }
}
