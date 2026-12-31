pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Templates as T
import org.kde.kirigami as Kirigami
import Blob.Kit

T.ComboBox {
    id: control

    implicitWidth: Math.max(Kirigami.Units.gridUnit * 6, implicitContentWidth + leftPadding + rightPadding)
    implicitHeight: Math.max(Look.controlHeight, implicitContentHeight + topPadding + bottomPadding)
    implicitContentWidthPolicy: T.ComboBox.WidestText
    baselineOffset: contentItem.y + contentItem.baselineOffset
    hoverEnabled: true
    wheelEnabled: true
    spacing: Kirigami.Units.smallSpacing
    verticalPadding: Kirigami.Units.smallSpacing
    leftPadding: mirrored ? indicator.width + spacing + Kirigami.Units.largeSpacing : Kirigami.Units.gridUnit * 0.8
    rightPadding: mirrored ? Kirigami.Units.gridUnit * 0.8 : indicator.width + spacing + Kirigami.Units.largeSpacing

    delegate: ItemDelegate {
        required property var model
        required property int index
        width: ListView.view?.width ?? implicitWidth
        text: model[control.textRole]
        highlighted: control.highlightedIndex === index
        font.bold: control.currentIndex === index
    }

    function unfold(event: KeyEvent): void {
        event.accepted = !editable && !popup.visible;
        if (event.accepted)
            popup.open();
    }

    Keys.onReturnPressed: event => unfold(event)
    Keys.onEnterPressed: event => unfold(event)

    indicator: Kirigami.Icon {
        x: control.mirrored ? Kirigami.Units.largeSpacing : control.width - width - Kirigami.Units.largeSpacing
        y: (control.height - height) / 2
        width: Kirigami.Units.iconSizes.small
        height: width
        source: "arrow-down-symbolic"
        isMask: true
        color: control.enabled ? Kirigami.Theme.textColor : Kirigami.Theme.disabledTextColor
        rotation: control.popup.opened ? 180 : 0
        Behavior on rotation {
            NumberAnimation { duration: Kirigami.Units.longDuration; easing.type: Easing.OutBack }
        }
    }

    contentItem: T.TextField {
        implicitWidth: contentWidth
        implicitHeight: contentHeight
        text: control.editable ? control.editText : control.displayText
        enabled: control.editable
        autoScroll: control.editable
        readOnly: control.down
        inputMethodHints: control.inputMethodHints
        validator: control.validator
        selectByMouse: control.selectTextByMouse
        font: control.font
        color: control.enabled ? control.Kirigami.Theme.textColor : control.Kirigami.Theme.disabledTextColor
        selectionColor: Kirigami.Theme.highlightColor
        selectedTextColor: Kirigami.Theme.highlightedTextColor
        verticalAlignment: Text.AlignVCenter
    }

    background: FieldFill {
        control: control
        active: control.visualFocus || control.popup.visible || (control.editable && control.activeFocus)
    }

    HoverHandler {
        enabled: !control.editable
        cursorShape: Qt.PointingHandCursor
    }

    popup: T.Popup {
        id: list
        y: control.height + Kirigami.Units.smallSpacing
        z: Kirigami.OverlayZStacking.z
        width: Math.max(control.width, Kirigami.Units.gridUnit * 8)
        height: Math.min(implicitHeight, (control.Window.height || implicitHeight) - topMargin - bottomMargin)
        implicitHeight: contentHeight + topPadding + bottomPadding
        padding: Kirigami.Units.smallSpacing * 1.5
        margins: Kirigami.Units.largeSpacing
        transformOrigin: Popup.Top

        enter: Transition {
            NumberAnimation { property: "opacity"; from: 0; to: 1; duration: Kirigami.Units.shortDuration }
            NumberAnimation { property: "scale"; from: 0.94; to: 1; duration: Kirigami.Units.longDuration; easing.type: Easing.OutBack }
        }
        exit: Transition {
            NumberAnimation { property: "opacity"; from: 1; to: 0; duration: Kirigami.Units.shortDuration }
        }

        contentItem: ListView {
            implicitHeight: contentHeight
            clip: true
            model: list.visible ? control.delegateModel : null
            currentIndex: control.highlightedIndex
            highlightMoveDuration: 0
            boundsBehavior: Flickable.StopAtBounds
            T.ScrollBar.vertical: ScrollBar {}
        }

        background: Floating {}
    }
}
