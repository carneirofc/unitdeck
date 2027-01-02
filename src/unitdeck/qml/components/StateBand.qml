import QtQuick
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import Blob.Kit as Kit

Rectangle {
    id: band

    property string tone: "neutral"
    property string text: ""
    property string note: ""
    property bool wide: true

    readonly property color ground: tone === "bad" ? sign.toneColor
        : Kit.Look.mix(Kirigami.Theme.backgroundColor, sign.toneColor, tone === "neutral" ? 0.12 : 0.24)
    readonly property color ink: tone === "bad"
        ? Kit.Look.readableOn(ground, Kirigami.Theme.textColor, Kirigami.Theme.backgroundColor)
        : Kit.Look.legible(tone === "neutral" ? Kirigami.Theme.textColor : sign.toneColor, ground, Kirigami.Theme.textColor)
    readonly property real pad: Kirigami.Units.smallSpacing * 1.5

    implicitHeight: Math.round(label.implicitHeight + Kirigami.Units.smallSpacing)
    implicitWidth: label.x + label.implicitWidth + pad * 1.5
    radius: Kit.Look.chipRadius
    color: ground

    StateSign {
        id: sign
        x: band.pad
        anchors.verticalCenter: parent.verticalCenter
        tone: band.tone
        color: band.ink
    }
    QQC2.Label {
        id: label
        anchors.verticalCenter: parent.verticalCenter
        x: sign.x + sign.width + Kirigami.Units.smallSpacing
        width: band.wide ? Math.min(implicitWidth, band.width - x - band.pad) : implicitWidth
        text: band.text
        textFormat: Text.PlainText
        font.pointSize: Kirigami.Theme.smallFont.pointSize
        font.weight: Font.DemiBold
        color: band.ink
        elide: Text.ElideRight
    }
    QQC2.Label {
        anchors.verticalCenter: parent.verticalCenter
        anchors.right: parent.right
        anchors.rightMargin: band.pad
        visible: band.note !== "" && implicitWidth < band.width - label.x - label.width - band.pad * 2
        text: band.note
        textFormat: Text.PlainText
        font: Kirigami.Theme.smallFont
        color: band.ink
    }
}
