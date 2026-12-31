import QtQuick
import org.kde.kirigami as Kirigami

Item {
    id: picture

    property alias source: image.source
    property alias sourceSize: image.sourceSize
    property alias fillMode: image.fillMode
    property alias status: image.status
    property real radius: Look.cardRadius
    property string seedText: ""
    property string emptyIcon: "image-x-generic-symbolic"

    Rectangle {
        anchors.fill: parent
        visible: image.status !== Image.Ready
        radius: picture.radius
        color: Look.mix(Kirigami.Theme.backgroundColor, Kirigami.Theme.highlightColor, 0.12)

        BlobIcon {
            anchors.centerIn: parent
            iconSize: Math.min(Kirigami.Units.iconSizes.medium, picture.width / 3)
            source: picture.emptyIcon
            seedText: picture.seedText
        }
    }
    Kirigami.ShadowedImage {
        id: image
        anchors.fill: parent
        visible: status === Image.Ready
        asynchronous: true
        color: "transparent"
        radius: picture.radius
        fillMode: Image.PreserveAspectCrop
    }
}
