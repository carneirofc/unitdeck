import QtQuick.Dialogs

FileDialog {
    title: i18n("Choose a Picture")
    nameFilters: [i18n("Pictures (%1)", "*.png *.jpg *.jpeg *.webp")]
}
