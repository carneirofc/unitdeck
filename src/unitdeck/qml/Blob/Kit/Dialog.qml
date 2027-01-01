import QtQuick
import org.kde.kirigami as Kirigami

Kirigami.Dialog {
    id: root

    background: Floating { radius: Look.islandRadius }

    // The scroll bar has its room inside the margin.
    rightPadding: Math.max(0, leftPadding - (contentItem?.barRoom ?? 0))

    // The title and the buttons stand on the edges of what lies between them.
    readonly property list<QtObject> edges: [
        Binding { target: root.header; property: "leftPadding"; value: root.leftPadding },
        Binding { target: root.header; property: "topPadding"; value: Kirigami.Units.largeSpacing * 1.5 },
        Binding { target: root.footer; property: "rightPadding"; value: root.leftPadding },
        Binding { target: root.footer; property: "bottomPadding"; value: Kirigami.Units.largeSpacing * 1.5 }
    ]
}
