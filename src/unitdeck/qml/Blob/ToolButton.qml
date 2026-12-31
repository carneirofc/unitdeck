import QtQuick
import QtQuick.Templates as T
import org.kde.kirigami as Kirigami
import Blob.Kit

T.ToolButton {
    id: control

    readonly property bool wordless: text === "" || display === T.AbstractButton.IconOnly

    implicitWidth: Math.max(implicitContentWidth + leftPadding + rightPadding, implicitHeight)
    implicitHeight: Math.max(implicitContentHeight + topPadding + bottomPadding, Look.controlHeight)
    baselineOffset: contentItem ? contentItem.y + contentItem.baselineOffset : 0
    hoverEnabled: Qt.styleHints.useHoverEffects
    verticalPadding: Kirigami.Units.smallSpacing
    horizontalPadding: wordless ? Kirigami.Units.smallSpacing : Kirigami.Units.gridUnit * 0.7
    spacing: Kirigami.Units.smallSpacing
    icon.width: Kirigami.Units.iconSizes.smallMedium
    icon.height: Kirigami.Units.iconSizes.smallMedium
    flat: true

    Kirigami.MnemonicData.enabled: enabled && visible
    Kirigami.MnemonicData.controlType: Kirigami.MnemonicData.SecondaryControl
    Kirigami.MnemonicData.label: wordless ? "" : text

    Shortcut {
        enabled: !(RegExp(/\&[^\&]/).test(control.text))
        sequence: control.Kirigami.MnemonicData.sequence
        onActivated: control.animateClick()
    }

    Keys.onReturnPressed: click()
    Keys.onEnterPressed: click()

    contentItem: ButtonContent {
        control: control
        ink: (control.background as ButtonFill)?.ink ?? Kirigami.Theme.textColor
        label: control.wordless ? control.text : control.Kirigami.MnemonicData.richTextLabel
        menuArrow: control.Accessible.role === Accessible.ButtonMenu
    }

    background: ButtonFill {
        control: control
        quiet: control.flat
        strong: control.highlighted || control.checked || control.Accessible.defaultButton
    }
}
