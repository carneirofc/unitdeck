import org.kde.kirigami as Kirigami

Kirigami.Action {
    required property var window

    text: window.compact ? i18n("Show Large Cards") : i18n("Show Compact")
    icon.name: window.compact ? "view-list-icons" : "view-list-details"
    displayHint: Kirigami.DisplayHint.IconOnly
    onTriggered: window.compact = !window.compact
}
