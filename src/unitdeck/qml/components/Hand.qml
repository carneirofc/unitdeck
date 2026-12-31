import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import Blob.Kit as Kit

Column {
    id: hand

    required property string title
    required property real cardWidth
    required property int columns
    property alias model: dealt.model
    property alias delegate: dealt.delegate
    readonly property int across: Math.max(1, Math.min(dealt.count, columns))

    visible: dealt.count > 0
    width: Math.ceil(cards.spacing * (across - 1) + cardWidth * across)
    property alias count: dealt.count
    spacing: Kirigami.Units.largeSpacing * 1.5

    SectionTitle {
        width: parent.width
        text: hand.title
    }
    Flow {
        id: cards
        width: parent.width
        spacing: Math.round(Kirigami.Units.largeSpacing * 1.5)
        Repeater { id: dealt }
    }
}
