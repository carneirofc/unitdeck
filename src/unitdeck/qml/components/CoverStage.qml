import QtQuick
import org.kde.kirigami as Kirigami
import Blob.Kit as Kit

Item {
    id: stage

    property var scene: ({})
    property QtObject gallery: null
    property bool compact: false
    property color ground: "black"
    property real from: 0
    property real till: width
    property real reach: 0.5
    property real rest: height
    property real perch: 0
    property real slack: 0
    property bool alive: false
    property bool seen: true

    readonly property var face: scene.face ?? []
    readonly property var figure: scene.figure ?? []
    readonly property real aspect: scene.aspect ?? 3
    readonly property bool posed: face.length === 4
    readonly property bool whole: posed && !compact && fit(figure, rest, till - from) >= rest * 0.98
    readonly property var kept: !posed ? [0, 0, 1, 1]
        : pose === "above" ? (till >= (figure[2] - figure[0]) * aspect * perch ? figure : face)
        : whole ? figure : face
    readonly property string pose: !posed ? "plain"
        : whole || fit(face, rest, till - from) >= rest ? "beside"
        : !compact ? "above" : face[0] >= 0.5 ? "hidden" : "plain"
    readonly property real chin: Math.round(perch * 0.8)
    readonly property bool ready: art.ready
    readonly property alias art: art
    readonly property rect portrait: posed
        ? Qt.rect(art.x + face[0] * art.width, art.y + face[1] * art.height,
                  (face[2] - face[0]) * art.width, (face[3] - face[1]) * art.height)
        : Qt.rect(0, 0, 0, 0)
    readonly property bool covered: pose !== "beside" && reach > 0.8
    readonly property real veil: (scene.calm ?? false) && reach < 0.5 ? 0.76 : 0.88
    readonly property real clearing: pose === "beside"
        ? Math.min(reach + 0.22, portrait.x / Math.max(1, width)) : reach + 0.22

    function fit(part: var, space: real, room: real): real {
        return Math.min(space / (part[3] - part[1]), room / ((part[2] - part[0]) * aspect));
    }

    function between(low: real, value: real, high: real): real {
        return Math.max(low, Math.min(high, value));
    }

    clip: true

    Item {
        id: picture
        x: light.item?.lean ?? 0
        width: parent.width
        height: parent.height

        ArtPicture {
            id: art
            readonly property real full: Math.max((stage.width + stage.slack * 2) / stage.aspect, stage.height)
            readonly property real space: stage.pose === "above" ? stage.perch : stage.height
            readonly property real middle: stage.pose === "hidden" ? 0.5 : (stage.kept[1] + stage.kept[3]) / 2
            height: Math.ceil(stage.pose === "beside" ? Math.min(full, stage.fit(stage.kept, stage.rest, stage.till - stage.from))
                : stage.pose === "above" ? Math.max(stage.perch, stage.fit(stage.kept, stage.chin, stage.till))
                : stage.pose === "hidden" ? Math.max(full, stage.width / stage.aspect / stage.face[0])
                : full)
            width: height * stage.aspect
            x: {
                const right = stage.width + stage.slack - width;
                if (stage.pose === "beside")
                    return stage.between(stage.from - stage.kept[0] * width, right, stage.till - stage.kept[2] * width);
                if (stage.pose === "above") {
                    const centred = (stage.till - (stage.kept[0] + stage.kept[2]) * width) / 2;
                    return right < -stage.slack ? stage.between(right, centred, -stage.slack) : centred;
                }
                return stage.pose === "hidden" ? 0 : Math.round((stage.width - width) / 2);
            }
            y: Math.min(0, Math.max(space - height, (stage.pose === "above" ? stage.chin : space) / 2 - middle * height))
            slot: "cover"
            ratio: stage.aspect
            pictures: ({ cover: stage.scene.source ? [stage.scene.source] : [] })
            gallery: stage.gallery
            fades: false
        }
        Loader {
            id: light
            x: -picture.x
            width: parent.width
            height: parent.height
            active: stage.alive && !!stage.scene.source && Kit.Look.motion > 0
            sourceComponent: CoverLight {
                host: stage
                running: Kit.Look.moving && stage.seen && stage.visible
                pointer: Qt.point(hover.point.position.x - stage.x, hover.point.position.y - stage.y)
                beam: hover.hovered ? 1 : 0
                lean: !hover.hovered || stage.pose === "hidden" ? 0
                    : stage.slack * (1 - 2 * stage.between(0, hover.point.position.x / Math.max(1, stage.width), 1))
                Behavior on beam { NumberAnimation { duration: Kirigami.Units.veryLongDuration; easing.type: Easing.InOutQuad } }
                Behavior on lean { SmoothedAnimation { velocity: -1; duration: Kirigami.Units.veryLongDuration } }
            }
        }
        Rectangle {
            x: art.x - 1
            width: Math.round(Math.max(Kirigami.Units.gridUnit * 2, stage.posed ? stage.face[0] * art.width * 0.8 : 0))
            height: parent.height
            visible: art.x > 0
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0; color: stage.ground }
                GradientStop { position: 1; color: Qt.alpha(stage.ground, 0) }
            }
        }
        Rectangle {
            x: art.x + art.width + 1 - width
            width: Math.round(Math.max(Kirigami.Units.gridUnit * 2, stage.posed ? (1 - stage.face[2]) * art.width * 0.8 : 0))
            height: parent.height
            visible: art.x + art.width < stage.width
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0; color: Qt.alpha(stage.ground, 0) }
                GradientStop { position: 1; color: stage.ground }
            }
        }
    }
    HoverHandler {
        id: hover
        parent: stage.parent
        enabled: stage.alive && Kit.Look.motion > 0
    }
    Rectangle {
        anchors.fill: parent
        visible: stage.pose !== "above"
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0; color: Qt.alpha(stage.ground, stage.veil) }
            GradientStop { position: Math.min(0.98, stage.reach); color: Qt.alpha(stage.ground, stage.veil) }
            GradientStop { position: Math.min(0.99, stage.clearing); color: Qt.alpha(stage.ground, stage.covered ? stage.veil : 0) }
            GradientStop { position: 1; color: Qt.alpha(stage.ground, stage.covered ? stage.veil : 0) }
        }
    }
    Rectangle {
        id: vignette
        readonly property real soft: Kirigami.Units.gridUnit * 1.25 / Math.max(1, width)
        x: stage.till
        width: stage.width - x
        height: parent.height
        gradient: Gradient {
            orientation: Gradient.Horizontal
            GradientStop { position: 0; color: Qt.alpha(stage.ground, 0) }
            GradientStop { position: Math.min(0.9, vignette.soft); color: Qt.alpha(stage.ground, 0.72) }
            GradientStop { position: 1; color: Qt.alpha(stage.ground, 0.84) }
        }
    }
    Rectangle {
        y: stage.chin
        width: parent.width
        height: stage.perch - stage.chin
        visible: stage.pose === "above"
        gradient: Gradient {
            GradientStop { position: 0; color: Qt.alpha(stage.ground, 0) }
            GradientStop { position: 1; color: stage.ground }
        }
    }
    Rectangle {
        y: stage.perch - 1
        width: parent.width
        height: parent.height - y
        visible: stage.pose === "above"
        color: stage.ground
    }
}
