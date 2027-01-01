import QtQuick
import org.kde.kirigami as Kirigami
import Blob.Kit as Kit

FocusScope {
    id: editor

    property var source: ""
    property real aspect: 3
    property real midX: 0.5
    property real midY: 0.4
    property real size: 0.6
    readonly property real most: Math.min(1, aspect / 0.8)
    readonly property real tall: Math.max(0.12, Math.min(most, size))
    readonly property real wide: tall * 0.8 / aspect
    readonly property real fromLeft: Math.max(0, Math.min(1 - wide, midX - wide / 2))
    readonly property real fromTop: Math.max(0, Math.min(1 - tall, midY - tall / 2))
    readonly property var region: [fromLeft, fromTop, Math.min(1, fromLeft + wide), Math.min(1, fromTop + tall)]

    implicitHeight: Kirigami.Units.gridUnit * 15
    activeFocusOnTab: true

    Accessible.role: Accessible.Slider
    Accessible.focusable: true
    Accessible.name: i18n("The part that always stays visible")
    Accessible.description: i18n("%1 % from the left, %2 % from the top, %3 % high",
                                 Math.round((fromLeft + wide / 2) * 100), Math.round((fromTop + tall / 2) * 100), Math.round(tall * 100))

    function show(part: var): void {
        const known = part.length === 4;
        size = known ? part[3] - part[1] : 0.6;
        midX = known ? (part[0] + part[2]) / 2 : 0.5;
        midY = known ? (part[1] + part[3]) / 2 : 0.4;
    }

    function move(byX: real, byY: real): void {
        midX = fromLeft + wide / 2 + byX;
        midY = fromTop + tall / 2 + byY;
    }

    function grow(by: real): void {
        size = tall + by;
    }

    Keys.onPressed: event => {
        const step = event.modifiers & Qt.ShiftModifier ? 0.1 : 0.02;
        event.accepted = true;
        switch (event.key) {
        case Qt.Key_Left: move(-step / aspect, 0); break;
        case Qt.Key_Right: move(step / aspect, 0); break;
        case Qt.Key_Up: move(0, -step); break;
        case Qt.Key_Down: move(0, step); break;
        case Qt.Key_Plus: case Qt.Key_Equal: grow(0.04); break;
        case Qt.Key_Minus: grow(-0.04); break;
        default: event.accepted = false;
        }
    }

    Item {
        id: sheet
        anchors.centerIn: parent
        width: Math.round(Math.min(editor.width, editor.height * editor.aspect))
        height: Math.round(width / editor.aspect)
        clip: true

        ArtPicture {
            anchors.fill: parent
            ratio: editor.aspect
            slot: "cover"
            pictures: ({ cover: editor.source ? [editor.source] : [] })
        }
        component Shade: Rectangle { color: Qt.rgba(0, 0, 0, 0.5) }
        Shade { width: parent.width; height: frame.y }
        Shade { y: frame.y + frame.height; width: parent.width; height: parent.height - y }
        Shade { y: frame.y; width: frame.x; height: frame.height }
        Shade { x: frame.x + frame.width; y: frame.y; width: parent.width - x; height: frame.height }

        MouseArea {
            property real holdX: 0
            property real holdY: 0
            anchors.fill: parent
            preventStealing: true
            cursorShape: pressed ? Qt.ClosedHandCursor : Qt.OpenHandCursor
            onPressed: mouse => {
                editor.forceActiveFocus(Qt.MouseFocusReason);
                const x = mouse.x / width, y = mouse.y / height;
                const inside = x >= editor.fromLeft && x <= editor.region[2] && y >= editor.fromTop && y <= editor.region[3];
                holdX = inside ? editor.fromLeft + editor.wide / 2 - x : 0;
                holdY = inside ? editor.fromTop + editor.tall / 2 - y : 0;
                positionChanged(mouse);
            }
            onPositionChanged: mouse => {
                editor.midX = mouse.x / width + holdX;
                editor.midY = mouse.y / height + holdY;
            }
            onWheel: wheel => editor.grow(wheel.angleDelta.y > 0 ? 0.04 : -0.04)
        }
        Rectangle {
            id: frame
            objectName: "focusFrame"
            x: Math.round(editor.fromLeft * parent.width)
            y: Math.round(editor.fromTop * parent.height)
            width: Math.round(editor.wide * parent.width)
            height: Math.round(editor.tall * parent.height)
            color: "transparent"
            radius: Kit.Look.chipRadius
            border.width: Kit.Look.ringWidth * (editor.activeFocus ? 2 : 1)
            border.color: "white"
            Rectangle {
                anchors.fill: parent
                anchors.margins: parent.border.width
                color: "transparent"
                radius: Kit.Look.nested(parent.radius, parent.border.width)
                border.width: 1
                border.color: Qt.rgba(0, 0, 0, 0.7)
            }
        }
    }
}
