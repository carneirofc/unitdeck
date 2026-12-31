import QtQuick
import QtQuick.Window

Item {
    id: art

    property string slot: ""
    property var pictures: ({})
    property int face: 0
    property QtObject gallery: null
    property real ratio: 5 / 7
    readonly property var choices: pictures[slot] ?? []
    readonly property bool ready: image.status === Image.Ready
    readonly property int step: 64
    readonly property int needed: Math.ceil(Math.max(width, height * ratio) * Screen.devicePixelRatio / step) * step

    Image {
        id: image
        anchors.fill: parent
        source: art.needed > 0 && art.choices.length > 0 ? art.choices[art.face % art.choices.length] : ""
        sourceSize.width: art.needed
        asynchronous: true
        retainWhileLoading: true
        fillMode: Image.PreserveAspectCrop
        onStatusChanged: if (status === Image.Error) art.gallery?.failed(art.slot, source)
    }
}
