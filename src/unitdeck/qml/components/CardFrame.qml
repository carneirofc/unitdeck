import QtQuick
import QtQuick.Window

Image {
    property string suit: "missing"
    property bool plain: false
    readonly property int step: 64

    source: Qt.resolvedUrl("../../data/frames/" + suit + (plain ? "-plain" : "") + ".svg")
    sourceSize.width: Math.max(step, Math.ceil(width * Screen.devicePixelRatio / step) * step)
    asynchronous: true
    retainWhileLoading: true
}
