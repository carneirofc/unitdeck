import QtQuick
import QtQuick.Templates as T
import org.kde.kirigami as Kirigami
import Blob.Kit

T.TabBar {
    id: control

    implicitWidth: contentWidth + leftPadding + rightPadding
    implicitHeight: contentHeight + topPadding + bottomPadding
    padding: Kirigami.Units.smallSpacing
    spacing: Kirigami.Units.smallSpacing
    contentWidth: contentItem.implicitWidth
    contentHeight: contentItem.implicitHeight

    contentItem: ListView {
        implicitWidth: contentWidth
        implicitHeight: currentItem?.implicitHeight ?? 0
        model: control.contentModel
        currentIndex: control.currentIndex
        spacing: control.spacing
        orientation: ListView.Horizontal
        boundsBehavior: Flickable.StopAtBounds
        flickableDirection: Flickable.AutoFlickIfNeeded
        highlightMoveDuration: Kirigami.Units.longDuration
        highlightResizeDuration: Kirigami.Units.longDuration
        highlightRangeMode: ListView.ApplyRange
        preferredHighlightBegin: Kirigami.Units.gridUnit * 2
        preferredHighlightEnd: width - Kirigami.Units.gridUnit * 2
        highlight: Rectangle {
            radius: Look.controlRadius
            color: Kirigami.Theme.highlightColor
        }
    }

    background: Rectangle {
        radius: Look.controlRadius
        color: Qt.alpha(Kirigami.Theme.highlightColor, 0.1)
        WheelHandler {
            acceptedDevices: PointerDevice.Mouse | PointerDevice.TouchPad
            onWheel: event => {
                const step = event.angleDelta.y < 0 ? 1 : -1;
                for (let i = control.currentIndex + step; i >= 0 && i < control.count; i += step) {
                    if (control.itemAt(i).enabled) {
                        control.currentIndex = i;
                        break;
                    }
                }
            }
        }
    }
}
