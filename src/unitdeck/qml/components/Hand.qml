import QtQuick
import org.kde.kirigami as Kirigami

Column {
    id: hand

    required property string title
    required property real room
    required property real cardWidth
    required property int columns
    property bool alone: true
    property bool halved: false
    property bool compact: false
    property alias model: dealt.model
    property alias delegate: dealt.delegate
    readonly property alias count: dealt.count
    readonly property bool landscape: !compact && (halved || (alone && count < columns))
    readonly property int across: halved ? 2 : Math.max(1, Math.min(count, Math.floor(room / (Kirigami.Units.gridUnit * 13))))
    readonly property real leafWidth: !landscape ? cardWidth : Math.floor((room - cards.spacing * (across - 1)) / across)
    readonly property real leafHeight: compact ? Kirigami.Units.gridUnit * 3 : landscape ? Kirigami.Units.gridUnit * 9.5 : Math.round(cardWidth * 1.4)

    visible: count > 0
    width: halved ? leafWidth : alone ? room : cards.spacing * (count - 1) + cardWidth * count
    spacing: Kirigami.Units.largeSpacing * (compact ? 1 : 1.5)

    SectionTitle {
        width: parent.width
        text: hand.title
    }
    Flow {
        id: cards
        width: parent.width
        spacing: Math.round(Kirigami.Units.largeSpacing * (hand.compact ? 1 : 1.5))
        Repeater { id: dealt }
    }
}
