import QtQuick
import QtQuick.Window

Item {
    id: art

    property string slot: ""
    property var pictures: ({})
    property QtObject gallery: null
    property real ratio: 5 / 7
    readonly property bool ready: image.status === Image.Ready
    readonly property int step: 64
    readonly property int needed: Math.ceil(Math.max(width, height * ratio) * Screen.devicePixelRatio / step) * step

    Image {
        id: image
        anchors.fill: parent
        source: art.needed > 0 ? art.pictures[art.slot] ?? "" : ""
        sourceSize.width: art.needed
        asynchronous: true
        retainWhileLoading: true
        fillMode: Image.PreserveAspectCrop
        onStatusChanged: if (status === Image.Error) art.gallery?.failed(art.slot, source)
    }
}
