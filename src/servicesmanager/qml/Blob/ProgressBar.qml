import QtQuick
import QtQuick.Templates as T
import org.kde.kirigami as Kirigami

T.ProgressBar {
    id: control

    implicitWidth: Kirigami.Units.gridUnit * 10
    implicitHeight: Math.round(Kirigami.Units.smallSpacing * 1.5)

    background: Rectangle {
        radius: height / 2
        color: Qt.alpha(Kirigami.Theme.highlightColor, 0.18)
    }

    contentItem: Item {
        id: lane
        property real phase: 0
        readonly property real there: phase <= 1 ? phase : 2 - phase

        function eased(amount: real): real {
            const step = Math.max(0, Math.min(1, amount));
            return step * step * (3 - 2 * step);
        }

        readonly property real head: control.indeterminate ? eased(there * 1.6) : control.position
        readonly property real tail: control.indeterminate ? eased(there * 1.6 - 0.6) : 0

        Rectangle {
            x: (control.mirrored ? 1 - lane.head : lane.tail) * (parent.width - height)
            width: control.position <= 0 && !control.indeterminate
                ? 0 : (lane.head - lane.tail) * (parent.width - height) + height
            height: parent.height
            radius: height / 2
            color: Kirigami.Theme.highlightColor
            Behavior on width {
                enabled: !control.indeterminate
                NumberAnimation { duration: Kirigami.Units.longDuration; easing.type: Easing.OutCubic }
            }
        }

        NumberAnimation on phase {
            running: control.indeterminate && control.visible && Kirigami.Units.longDuration > 0
            from: 0
            to: 2
            duration: Kirigami.Units.humanMoment
            loops: Animation.Infinite
        }
    }
}
