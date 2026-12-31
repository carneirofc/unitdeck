import QtQuick
import QtQuick.Shapes
import QtQuick.Templates as T
import org.kde.kirigami as Kirigami
import Blob.Kit

Rectangle {
    id: mark

    required property T.AbstractButton control
    property bool round: false
    readonly property bool partial: (control as T.CheckBox)?.checkState === Qt.PartiallyChecked
        || (control as T.CheckDelegate)?.checkState === Qt.PartiallyChecked
    readonly property bool on: control.checked || partial
    readonly property color ink: Look.readableOn(Kirigami.Theme.highlightColor, Kirigami.Theme.textColor,
                                                 Kirigami.Theme.backgroundColor)

    function pixelMetric(metric: string): real {
        return implicitWidth;
    }

    implicitWidth: Math.round(Kirigami.Units.gridUnit * 1.1)
    implicitHeight: implicitWidth
    radius: round ? height / 2 : Look.chipRadius
    opacity: control.enabled ? 1 : 0.4
    color: on ? Kirigami.Theme.highlightColor : Qt.alpha(Look.wash, control.hovered ? 0.24 : 0.12)
    border.width: on && !control.visualFocus ? 0 : Look.ringWidth
    border.color: control.visualFocus ? Kirigami.Theme.textColor : Qt.alpha(Kirigami.Theme.highlightColor, 0.55)

    Behavior on color { ColorAnimation { duration: Kirigami.Units.shortDuration } }

    Shape {
        anchors.fill: parent
        visible: mark.on && !mark.round
        preferredRendererType: Shape.CurveRenderer
        ShapePath {
            strokeWidth: Look.ringWidth
            strokeColor: mark.ink
            fillColor: "transparent"
            capStyle: ShapePath.RoundCap
            joinStyle: ShapePath.RoundJoin
            startX: mark.width * 0.28
            startY: mark.height * (mark.partial ? 0.5 : 0.52)
            PathLine {
                x: mark.width * (mark.partial ? 0.5 : 0.44)
                y: mark.height * (mark.partial ? 0.5 : 0.67)
            }
            PathLine {
                x: mark.width * 0.72
                y: mark.height * (mark.partial ? 0.5 : 0.35)
            }
        }
    }
    Rectangle {
        anchors.centerIn: parent
        visible: mark.on && mark.round
        width: parent.width * 0.4
        height: width
        radius: width / 2
        color: mark.ink
    }
}
