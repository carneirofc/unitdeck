import QtQuick
import org.kde.kirigami as Kirigami
import Blob.Kit as Kit

// Light on a card's paint and metal, which follows the pointer; for the keyboard it rests.
Item {
    id: sheen

    required property ServiceButton button
    required property Item metalwork
    required property real leaf
    required property rect paint
    property bool metal: true
    property bool lit: button.near
    property real presence: 0
    readonly property bool led: hover.hovered
    readonly property point target: led && button.width > 0
        ? Qt.point(hover.point.position.x / button.width, hover.point.position.y / button.height) : Qt.point(0.3, 0.22)

    Component.onCompleted: presence = Qt.binding(() => lit ? 1 : 0)
    Behavior on presence { NumberAnimation { duration: Kirigami.Units.longDuration; easing.type: Easing.OutCubic } }

    HoverHandler {
        id: hover
        parent: sheen.button
        enabled: sheen.button.enabled
    }
    ShaderEffect {
        anchors.fill: parent
        visible: GraphicsInfo.api !== GraphicsInfo.Software
        readonly property real presence: sheen.presence
        readonly property real metal: sheen.metal ? 1 : 0
        readonly property size extent: Qt.size(width, height)
        readonly property size leaf: Qt.size(sheen.leaf, height)
        readonly property point pointer: Qt.point(sheen.target.x * width, sheen.target.y * height)
        readonly property vector4d paint: Qt.vector4d(sheen.paint.x, sheen.paint.y, sheen.paint.x + sheen.paint.width, sheen.paint.y + sheen.paint.height)
        readonly property color glow: Kit.Look.wash
        readonly property var frame: sheen.metalwork
        fragmentShader: "shaders/sheen.frag.qsb"
    }
}
