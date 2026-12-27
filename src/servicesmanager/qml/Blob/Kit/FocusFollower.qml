import QtQuick
import org.kde.kirigami as Kirigami

Item {
    id: follower

    required property Flickable flickable
    readonly property Item focused: Window.activeFocusItem

    function holds(item: Item): bool {
        for (let owner = item; owner; owner = owner.parent)
            if (owner === flickable.contentItem)
                return true;
        return false;
    }

    onFocusedChanged: {
        if (!focused || !(focused.visualFocus ?? false) || !holds(focused))
            return;
        const room = Kirigami.Units.gridUnit * 2;
        const top = focused.mapToItem(flickable.contentItem, 0, 0).y - room;
        const bottom = top + focused.height + room * 2;
        const lowest = flickable.originY + Math.max(0, flickable.contentHeight - flickable.height);
        if (top < flickable.contentY)
            flickable.contentY = Math.max(flickable.originY, top);
        else if (bottom > flickable.contentY + flickable.height)
            flickable.contentY = Math.min(lowest, bottom - flickable.height);
    }
}
