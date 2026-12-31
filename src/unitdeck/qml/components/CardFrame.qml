import QtQuick
import QtQuick.Window

Image {
    property string suit: "missing"
    property url frames
    readonly property int step: 64

    source: frames.toString() === "" ? "" : frames + suit + ".svg"
    sourceSize.width: Math.max(step, Math.ceil(width * Screen.devicePixelRatio / step) * step)
    asynchronous: true
    retainWhileLoading: true
}
