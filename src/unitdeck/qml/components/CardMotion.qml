import QtQuick
import org.kde.kirigami as Kirigami
import Blob.Kit as Kit

// How a card moves: it lifts under the pointer or the focus, leans with a sheen, is dealt, and
// turns over. It only exists while there is something to move.
Sheen {
    id: motion

    property real dealt: 1
    property bool awake: false
    property real lift: awake && button.near ? 1 : 0
    property real leanX: awake && tilting ? (0.5 - target.y) * steepest : 0
    property real leanY: awake && tilting ? (target.x - 0.5) * steepest : 0
    property real turn: 0
    property bool early: false
    readonly property real steepest: 7
    readonly property bool tilting: Kit.Look.motion > 0 && button.near && !turning.running
    readonly property bool resting: lift === 0 && leanX === 0 && leanY === 0 && presence === 0 && !turning.running
    onRestingChanged: if (awake) button.moving = !resting
    lit: awake && tilting
    Component.onCompleted: {
        awake = true;
        if (Kit.Look.motion > 0)
            Qt.callLater(soften);
    }
    Component.onDestruction: {
        for (const [text, kind] of softened)
            if (text)
                text.renderType = kind;
    }

    // The desktop's own glyphs sit on whole pixels and break up when they are tilted.
    property var softened: []
    function soften(): void {
        const pending = [button.contentItem], found = [];
        while (pending.length > 0) {
            const item = pending.pop();
            pending.push(...item.children);
            if (item.renderType !== undefined && item.renderType !== Text.QtRendering) {
                found.push([item, item.renderType]);
                item.renderType = Text.QtRendering;
            } else if (item.fillMode !== undefined) {
                item.antialiasing = true;
            }
        }
        softened = found;
    }

    readonly property matrix4x4 pose: {
        const across = button.width / 2, down = button.height / 2;
        const x = (leanX + turn) * Math.PI / 180, y = leanY * Math.PI / 180;
        const far = 1 / (Math.max(button.width, button.height) * 3.5);
        const still = 1 - dealt;
        const roll = still * -0.12;
        const drop = still * Kirigami.Units.gridUnit * 4 - lift * Kirigami.Units.smallSpacing;
        return Qt.matrix4x4(1, 0, 0, across + still * Kirigami.Units.gridUnit * 3, 0, 1, 0, down + drop, 0, 0, 1, 0, 0, 0, 0, 1)
            .times(Qt.matrix4x4(Math.cos(roll), -Math.sin(roll), 0, 0, Math.sin(roll), Math.cos(roll), 0, 0, 0, 0, 1, 0, 0, 0, 0, 1))
            .times(Qt.matrix4x4(Math.cos(y), 0, 0, 0, Math.sin(x) * Math.sin(y), Math.cos(x), 0, 0, 0, 0, 1, 0,
                                far * Math.cos(x) * Math.sin(y), -far * Math.sin(x), 0, 1))
            .times(Qt.matrix4x4(1, 0, 0, -across, 0, 1, 0, -down, 0, 0, 1, 0, 0, 0, 0, 1));
    }

    function turnOver(): void {
        turning.restart();
    }

    function settle(): void {
        turning.stop();
        turn = 0;
        early = false;
    }

    Behavior on lift { NumberAnimation { duration: Kirigami.Units.longDuration; easing.type: Easing.OutCubic } }
    Behavior on leanX { SmoothedAnimation { velocity: -1; duration: Kirigami.Units.longDuration } }
    Behavior on leanY { SmoothedAnimation { velocity: -1; duration: Kirigami.Units.longDuration } }

    SequentialAnimation {
        id: turning
        PropertyAction { target: motion; property: "early"; value: true }
        NumberAnimation { target: motion; property: "turn"; from: 0; to: 90; duration: Kirigami.Units.longDuration * 1.2; easing.type: Easing.InQuad }
        PropertyAction { target: motion; property: "early"; value: false }
        NumberAnimation { target: motion; property: "turn"; from: -90; to: 0; duration: Kirigami.Units.longDuration * 1.8; easing.type: Easing.OutCubic }
    }
}
