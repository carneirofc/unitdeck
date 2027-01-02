pragma ComponentBehavior: Bound

import QtQuick
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

Grid {
    id: tools

    property var actions: []
    property bool upright: true
    readonly property var shown: actions.filter(each => !(each.displayHint & Kirigami.DisplayHint.AlwaysHide))
    readonly property var rare: actions.filter(each => each.displayHint & Kirigami.DisplayHint.AlwaysHide)

    columns: upright ? 1 : shown.length + 1

    component Tool: QQC2.ToolButton {
        display: QQC2.AbstractButton.IconOnly
        QQC2.ToolTip.text: text
        QQC2.ToolTip.visible: hovered || visualFocus
        QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
    }

    Repeater {
        model: tools.shown
        delegate: Tool {
            required property var modelData
            objectName: modelData.objectName
            action: modelData
        }
    }
    Tool {
        id: more
        visible: tools.rare.length > 0
        icon.name: "overflow-menu"
        text: i18n("More Actions")
        down: pressed || (rest.item?.visible ?? false)
        onClicked: {
            rest.active = true;
            rest.item.popup(more, 0, height);
        }

        Loader {
            id: rest
            active: false
            sourceComponent: QQC2.Menu {
                Repeater {
                    model: tools.rare
                    delegate: QQC2.MenuItem {
                        required property var modelData
                        action: modelData
                    }
                }
            }
        }
    }
}
