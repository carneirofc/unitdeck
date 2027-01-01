import QtQuick
import org.kde.kirigami as Kirigami
import Blob.Kit as Kit

// The light and the motes on a cover's painting. Time only passes while it runs, a few steps a
// second: each step draws the window again.
Item {
    id: light

    required property CoverStage host
    required property bool running
    property real time: 0
    property real drift: Kit.Look.motion > 1 ? 1 : 0
    property real beam: 0
    property point pointer
    property real lean: 0
    readonly property int pace: 80

    Timer {
        interval: light.pace
        repeat: true
        running: light.running
        onTriggered: light.time += light.pace / 1000
    }
    Loader {
        anchors.fill: parent
        active: light.GraphicsInfo.api !== GraphicsInfo.Software && light.host.ready
        sourceComponent: ShaderEffect {
            readonly property real time: light.time
            readonly property real drift: light.drift
            readonly property real beam: light.beam
            readonly property real kind: Math.max(0, ["wisps", "blots", "glow", "ash"].indexOf(light.host.scene.motes))
            readonly property real unit: Kirigami.Units.gridUnit
            readonly property point pointer: light.pointer
            readonly property size extent: Qt.size(width, height)
            readonly property point lean: Qt.point(light.lean, 0)
            readonly property vector4d place: Qt.vector4d(light.host.art.x + light.lean, light.host.art.y, light.host.art.width, light.host.art.height)
            readonly property vector4d spared: {
                const face = light.host.portrait;
                return Qt.vector4d(face.x + light.lean, face.y, face.x + light.lean + face.width, face.y + face.height);
            }
            readonly property real from: light.host.pose === "above" ? 0 : light.host.from
            readonly property color glow: light.host.scene.metal
            readonly property color tint: light.host.scene.motes === "ash" ? light.host.scene.inks.quiet : light.host.scene.inks.visited
            readonly property var paint: light.host.art.image
            fragmentShader: "shaders/cover.frag.qsb"
        }
    }
}
