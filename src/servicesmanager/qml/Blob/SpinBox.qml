pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Templates as T
import org.kde.kirigami as Kirigami
import Blob.Kit

T.SpinBox {
    id: control

    implicitWidth: contentItem.implicitWidth + leftPadding + rightPadding
    implicitHeight: Math.max(Look.controlHeight, contentItem.implicitHeight + topPadding + bottomPadding)
    baselineOffset: contentItem.y + contentItem.baselineOffset
    readonly property string caption: {
        for (let owner = parent, step = 0; owner && step < 6; owner = owner.parent, ++step)
            if (typeof owner.label === "string")
                return owner.label;
        return "";
    }
    Accessible.name: caption
    hoverEnabled: true
    wheelEnabled: true
    editable: true
    leftPadding: height
    rightPadding: height

    validator: IntValidator {
        locale: control.locale.name
        bottom: Math.min(control.from, control.to)
        top: Math.max(control.from, control.to)
    }
    inputMethodHints: Qt.ImhFormattedNumbersOnly
    locale: {
        const plain = Qt.locale();
        plain.numberOptions = plain.numberOptions | Locale.OmitGroupSeparator;
        return plain;
    }

    contentItem: T.TextField {
        implicitWidth: Math.max(Math.ceil(widest.width), Math.ceil(contentWidth)) + Kirigami.Units.largeSpacing
        implicitHeight: Math.ceil(contentHeight)
        text: control.displayText
        font: control.font
        color: control.enabled ? Kirigami.Theme.textColor : Kirigami.Theme.disabledTextColor
        selectionColor: Kirigami.Theme.highlightColor
        selectedTextColor: Kirigami.Theme.highlightedTextColor
        selectByMouse: true
        hoverEnabled: false
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
        readOnly: !control.editable
        validator: control.validator
        inputMethodHints: control.inputMethodHints
        Accessible.name: control.Accessible.name
        Accessible.description: control.Accessible.description

        TextMetrics {
            id: widest
            font: control.font
            text: control.textFromValue(control.to, control.locale)
        }
    }

    component Stroke: Rectangle {
        required property bool possible
        anchors.centerIn: parent
        radius: Math.min(width, height) / 2
        opacity: possible ? 1 : 0.4
        color: Kirigami.Theme.textColor
    }

    component Step: Rectangle {
        id: step
        required property bool grows
        required property bool held
        required property bool lit
        required property bool possible
        implicitWidth: control.height - Kirigami.Units.smallSpacing
        implicitHeight: implicitWidth
        y: (control.height - height) / 2
        radius: Look.nested(Look.controlRadius, held ? Look.ringWidth * 2 : Look.ringWidth)
        color: Qt.alpha(Kirigami.Theme.highlightColor,
                        !possible ? 0 : held ? 0.45 : lit ? 0.3 : 0.14)
        Behavior on radius {
            NumberAnimation { duration: Kirigami.Units.longDuration; easing.type: Easing.OutBack }
        }
        HoverHandler {
            enabled: step.possible
            cursorShape: Qt.PointingHandCursor
        }
        Stroke {
            possible: step.possible
            width: Math.round(Kirigami.Units.iconSizes.small * 0.75)
            height: Look.ringWidth
        }
        Stroke {
            possible: step.possible
            visible: step.grows
            width: Look.ringWidth
            height: Math.round(Kirigami.Units.iconSizes.small * 0.75)
        }
    }

    up.indicator: Step {
        grows: true
        held: control.up.pressed
        lit: control.up.hovered
        possible: control.enabled && control.value < control.to
        x: control.mirrored ? Kirigami.Units.smallSpacing / 2 : control.width - width - Kirigami.Units.smallSpacing / 2
    }
    down.indicator: Step {
        grows: false
        held: control.down.pressed
        lit: control.down.hovered
        possible: control.enabled && control.value > control.from
        x: control.mirrored ? control.width - width - Kirigami.Units.smallSpacing / 2 : Kirigami.Units.smallSpacing / 2
    }

    background: FieldFill { control: control }
}
