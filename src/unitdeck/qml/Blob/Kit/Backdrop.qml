pragma ComponentBehavior: Bound

import QtQuick
import org.kde.kirigami as Kirigami

Rectangle {
    id: backdrop

    property Item island: null
    property int scene: 0
    property color accent: Kirigami.Theme.highlightColor
    property real strength: 0.09
    property bool followsPointer: true
    property url weave
    readonly property bool woven: weave.toString() !== ""

    readonly property bool shaded: GraphicsInfo.api !== GraphicsInfo.Software && GraphicsInfo.api !== GraphicsInfo.Unknown
    readonly property real span: Math.max(width, height)

    Kirigami.Theme.colorSet: Kirigami.Theme.Window
    Kirigami.Theme.inherit: false
    color: Kirigami.Theme.backgroundColor

    function sway(base: real, reach: real, phase: real): real {
        return base + Math.sin(scene * 1.7 + phase) * reach;
    }

    component Glide: NumberAnimation {
        duration: Kirigami.Units.veryLongDuration * 3
        easing.type: Easing.InOutCubic
    }

    QtObject {
        id: pool
        property real firstX: backdrop.sway(0.02, 0.05, 0)
        property real firstY: backdrop.sway(0.12, 0.08, 1)
        property real secondX: backdrop.sway(0.88, 0.07, 2)
        property real secondY: backdrop.sway(0.02, 0.06, 0)
        property real thirdX: backdrop.sway(0.55, 0.16, 4)
        property real thirdY: backdrop.sway(1.02, 0.06, 3)
        property real turn: backdrop.scene * 1.3
        Behavior on firstX { Glide {} }
        Behavior on firstY { Glide {} }
        Behavior on secondX { Glide {} }
        Behavior on secondY { Glide {} }
        Behavior on thirdX { Glide {} }
        Behavior on thirdY { Glide {} }
        Behavior on turn { Glide {} }
    }

    HoverHandler {
        id: pointer
        property point last
        parent: backdrop.Window.window?.contentItem ?? backdrop
        enabled: !backdrop.woven && backdrop.followsPointer && backdrop.shaded && Kirigami.Units.longDuration > 1
        onPointChanged: {
            const at = point.position;
            chaser.stirred += Math.hypot(at.x - last.x, at.y - last.y) / Kirigami.Units.gridUnit * 0.012;
            last = at;
        }
    }

    Item {
        id: chaser
        property real stirred: 0
        property real stir: stirred
        property real presence: pointer.hovered ? 1 : 0
        x: pointer.point.position.x
        y: pointer.point.position.y
        Behavior on x { SpringAnimation { spring: 1.6; damping: 0.24; epsilon: 0.5 } }
        Behavior on y { SpringAnimation { spring: 1.6; damping: 0.24; epsilon: 0.5 } }
        Behavior on stir { SmoothedAnimation { velocity: 0.6; maximumEasingTime: Kirigami.Units.humanMoment } }
        Behavior on presence { Glide {} }
    }

    Loader {
        anchors.fill: parent
        sourceComponent: backdrop.woven ? cloth : backdrop.shaded ? liquid : drops
    }

    Component {
        id: cloth
        Image {
            source: backdrop.weave
            fillMode: Image.Tile
            opacity: 0.16
            asynchronous: true
        }
    }

    Component {
        id: liquid
        ShaderEffect {
            readonly property real strength: backdrop.strength
            readonly property real stir: chaser.stir + pool.turn
            readonly property real melt: backdrop.span * 0.11
            readonly property color ground: backdrop.color
            readonly property color tint: backdrop.accent
            readonly property vector4d extent: Qt.vector4d(width, height, 0, 0)
            readonly property vector4d first: Qt.vector4d(width * pool.firstX, height * pool.firstY, backdrop.span * 0.2, 0.4)
            readonly property vector4d second: Qt.vector4d(width * pool.secondX, height * pool.secondY, backdrop.span * 0.23, 2.1)
            readonly property vector4d third: Qt.vector4d(width * pool.thirdX, height * pool.thirdY, backdrop.span * 0.17, 4)
            readonly property vector4d pointer: Qt.vector4d(chaser.x, chaser.y, Kirigami.Units.gridUnit * 3.5, chaser.presence)
            blending: false
            fragmentShader: "shaders/liquid.frag.qsb"
        }
    }

    Component {
        id: drops
        Item {
            clip: true
            component Drop: BlobShape {
                required property real across
                required property real down
                required property real size
                width: backdrop.span * size
                height: width
                x: backdrop.width * across - width / 2
                y: backdrop.height * down - height / 2
                rotation: pool.turn * 30 + seed
            }
            Drop {
                seed: 3; size: 0.42; across: pool.firstX; down: pool.firstY
                color: Look.mix(backdrop.color, backdrop.accent, backdrop.strength)
            }
            Drop {
                seed: 11; size: 0.5; across: pool.secondX; down: pool.secondY
                color: Look.mix(backdrop.color, backdrop.accent, backdrop.strength * 1.4)
            }
            Drop {
                seed: 23; size: 0.38; across: pool.thirdX; down: pool.thirdY
                color: Look.mix(backdrop.color, backdrop.accent, backdrop.strength * 0.7)
            }
        }
    }

    Rectangle {
        Kirigami.Theme.colorSet: Kirigami.Theme.View
        Kirigami.Theme.inherit: false
        visible: backdrop.island !== null
        x: backdrop.island ? backdrop.island.parent.x + backdrop.island.x : 0
        y: backdrop.island ? backdrop.island.parent.y + backdrop.island.y : 0
        width: backdrop.island?.width ?? 0
        height: backdrop.island?.height ?? 0
        radius: Look.islandRadius
        color: Qt.alpha(Kirigami.Theme.backgroundColor, backdrop.woven ? 1 : 0.76)
    }
}
