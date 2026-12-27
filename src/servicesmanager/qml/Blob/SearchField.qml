pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Templates as T
import org.kde.kirigami as Kirigami
import Blob.Kit

T.SearchField {
    id: control

    readonly property real wing: Kirigami.Units.iconSizes.small + Kirigami.Units.largeSpacing * 2

    implicitWidth: Kirigami.Units.gridUnit * 12
    implicitHeight: Math.max(Look.controlHeight, implicitContentHeight + topPadding + bottomPadding)
    hoverEnabled: true
    leftPadding: wing
    rightPadding: wing

    component Mark: Item {
        id: mark
        required property string sign
        implicitWidth: control.wing
        implicitHeight: control.height
        Kirigami.Icon {
            anchors.centerIn: parent
            width: Kirigami.Units.iconSizes.small
            height: width
            source: mark.sign
            isMask: true
            color: Kirigami.Theme.textColor
        }
    }

    searchIndicator.indicator: Mark {
        x: control.mirrored ? control.width - width : 0
        sign: "search-symbolic"
    }
    clearIndicator.indicator: Mark {
        x: control.mirrored ? 0 : control.width - width
        visible: control.text !== ""
        sign: "edit-clear-symbolic"
        HoverHandler { cursorShape: Qt.PointingHandCursor }
    }

    delegate: ItemDelegate {
        required property var model
        required property int index
        width: ListView.view?.width ?? implicitWidth
        text: model[control.textRole]
        highlighted: control.highlightedIndex === index
    }

    contentItem: T.TextField {
        implicitHeight: contentHeight
        text: control.text
        placeholderText: control.placeholderText
        font: control.font
        color: Kirigami.Theme.textColor
        selectionColor: Kirigami.Theme.highlightColor
        selectedTextColor: Kirigami.Theme.highlightedTextColor
        selectByMouse: control.selectTextByMouse
        verticalAlignment: Text.AlignVCenter
        Text {
            anchors.fill: parent
            visible: control.text === ""
            text: control.placeholderText
            font: control.font
            color: Look.quiet(Kirigami.Theme.textColor, Kirigami.Theme.backgroundColor)
            verticalAlignment: Text.AlignVCenter
            elide: Text.ElideRight
        }
    }

    background: FieldFill {
        control: control
        active: control.activeFocus || control.contentItem.activeFocus
    }

    popup: T.Popup {
        y: control.height + Kirigami.Units.smallSpacing
        width: control.width
        height: Math.min(contentItem.implicitHeight + topPadding + bottomPadding,
                         control.Window.height - topMargin - bottomMargin)
        padding: Kirigami.Units.smallSpacing * 1.5
        margins: Kirigami.Units.largeSpacing
        contentItem: ListView {
            implicitHeight: contentHeight
            clip: true
            model: control.delegateModel
            currentIndex: control.highlightedIndex
        }
        background: Floating {}
    }
}
