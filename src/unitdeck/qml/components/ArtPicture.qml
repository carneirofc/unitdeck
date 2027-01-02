import QtQuick
import QtQuick.Window
import org.kde.kirigami as Kirigami
import Blob.Kit as Kit

Item {
    id: art

    property string slot: ""
    property var pictures: ({})
    property int face: 0
    property QtObject gallery: null
    property real ratio: 5 / 7
    property bool fades: true
    readonly property var choices: pictures[slot] ?? []
    readonly property bool ready: image.status === Image.Ready
    readonly property alias image: image
    readonly property int step: 64
    readonly property int needed: Math.ceil(Math.max(width, height * ratio) * Screen.devicePixelRatio / step) * step

    readonly property url wanted: needed > 0 && choices.length > 0 ? choices[face % choices.length] : ""
    property url last
    property string lastPlace: ""

    // Another deck's picture comes in softly; another service's, where a card is used again, at once.
    onWantedChanged: {
        const place = slot + face;
        if (fades && Kit.Look.motion > 0 && visible && place === lastPlace && last.toString() !== "") {
            past.sourceComponent = null;
            past.sourceComponent = before;
        }
        lastPlace = place;
        last = wanted;
    }

    Image {
        id: image
        anchors.fill: parent
        source: art.wanted
        sourceSize.width: art.needed
        asynchronous: true
        retainWhileLoading: true
        fillMode: Image.PreserveAspectCrop
        onStatusChanged: if (status === Image.Error) art.gallery?.failed(art.slot, source)
    }
    Loader {
        id: past
        anchors.fill: parent
    }
    Component {
        id: before
        Image {
            id: old
            Component.onCompleted: source = art.last
            sourceSize.width: art.needed
            fillMode: Image.PreserveAspectCrop
            NumberAnimation on opacity {
                running: image.status !== Image.Loading
                from: 1
                to: 0
                duration: Kirigami.Units.veryLongDuration
                easing.type: Easing.InOutQuad
                onFinished: past.sourceComponent = null
            }
        }
    }
}
