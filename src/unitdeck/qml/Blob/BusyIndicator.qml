import QtQuick
import QtQuick.Templates as T
import org.kde.kirigami as Kirigami
import Blob.Kit

T.BusyIndicator {
    id: control

    readonly property bool moving: running && visible && Kirigami.Units.longDuration > 0

    implicitWidth: implicitContentWidth + leftPadding + rightPadding
    implicitHeight: implicitContentHeight + topPadding + bottomPadding
    padding: Kirigami.Units.smallSpacing
    hoverEnabled: true

    contentItem: Item {
        implicitWidth: Kirigami.Units.iconSizes.medium
        implicitHeight: implicitWidth
        opacity: control.running ? 1 : 0
        Behavior on opacity { OpacityAnimator { duration: Kirigami.Units.longDuration } }

        component Lobe: BlobShape {
            id: lobe
            property bool clockwise: true
            anchors.centerIn: parent
            width: Math.min(parent.width, parent.height)
            height: width
            points: 5
            wobble: 0.34
            RotationAnimator on rotation {
                running: control.moving
                from: lobe.clockwise ? 0 : 360
                to: lobe.clockwise ? 360 : 0
                duration: Kirigami.Units.humanMoment * (lobe.clockwise ? 1 : 1.5)
                loops: Animation.Infinite
            }
        }
        Lobe { seed: 4; color: Qt.alpha(Kirigami.Theme.highlightColor, 0.4) }
        Lobe { seed: 9; clockwise: false; scale: 0.82; color: Kirigami.Theme.highlightColor }
    }
}
