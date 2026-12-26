import QtQuick
import org.kde.kirigami as Kirigami

Kirigami.InlineMessage {
    id: notice

    readonly property color tone: {
        switch (type) {
        case Kirigami.MessageType.Positive: return Kirigami.Theme.positiveTextColor;
        case Kirigami.MessageType.Warning: return Kirigami.Theme.neutralTextColor;
        case Kirigami.MessageType.Error: return Kirigami.Theme.negativeTextColor;
        default: return Kirigami.Theme.highlightColor;
        }
    }

    Kirigami.Theme.colorSet: Kirigami.Theme.View
    Kirigami.Theme.inherit: false

    horizontalPadding: Kirigami.Units.largeSpacing
    verticalPadding: Kirigami.Units.smallSpacing
    leftPadding: horizontalPadding
    rightPadding: horizontalPadding
    topPadding: verticalPadding
    bottomPadding: verticalPadding

    background: Rectangle {
        radius: Look.cardRadius
        color: Look.mix(Kirigami.Theme.backgroundColor, notice.tone, 0.18)
    }
}
