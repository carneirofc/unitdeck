import QtQuick
import org.kde.kirigami as Kirigami

Kirigami.PromptDialog {
    id: root

    contentPadding: Kirigami.Units.gridUnit
    padding: Kirigami.Units.smallSpacing
    background: Floating { radius: Look.islandRadius }

    // The buttons end where the text does.
    readonly property list<QtObject> edges: [
        Binding { target: root.footer; property: "rightPadding"; value: root.leftPadding + root.contentPadding },
        Binding { target: root.footer; property: "bottomPadding"; value: root.contentPadding }
    ]
}
