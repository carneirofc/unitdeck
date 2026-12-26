import QtQuick
import QtQuick.Shapes

Shape {
    id: blob

    property int seed: 1
    property int points: 7
    property real wobble: 0.16
    property real turn: 0
    property color color: "transparent"

    function reach(index: int): real {
        const noise = Math.sin((index + 1) * 12.9898 + seed * 78.233) * 43758.5453;
        const drift = Math.sin(turn * Math.PI * 2 + index * 2.4) * 0.5;
        return 1 - wobble * (noise - Math.floor(noise) + drift * (turn === 0 ? 0 : 1)) * 0.9;
    }

    function outline(wide: real, high: real): string {
        if (wide <= 0 || high <= 0)
            return "";
        const spots = [];
        for (let i = 0; i < points; ++i) {
            const angle = i / points * Math.PI * 2 - Math.PI / 2;
            const far = reach(i);
            spots.push([wide / 2 * (1 + Math.cos(angle) * far), high / 2 * (1 + Math.sin(angle) * far)]);
        }
        const at = i => spots[(i + points) % points];
        const say = spot => spot[0].toFixed(2) + " " + spot[1].toFixed(2);
        let path = "M " + say(at(0));
        for (let i = 0; i < points; ++i) {
            const before = at(i - 1), from = at(i), to = at(i + 1), after = at(i + 2);
            const leave = [from[0] + (to[0] - before[0]) / 5, from[1] + (to[1] - before[1]) / 5];
            const arrive = [to[0] - (after[0] - from[0]) / 5, to[1] - (after[1] - from[1]) / 5];
            path += " C " + say(leave) + " " + say(arrive) + " " + say(to);
        }
        return path + " Z";
    }

    preferredRendererType: Shape.CurveRenderer

    ShapePath {
        strokeWidth: -1
        strokeColor: "transparent"
        fillColor: blob.color
        PathSvg { path: blob.outline(blob.width, blob.height) }
    }
}
