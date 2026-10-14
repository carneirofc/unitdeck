import QtQuick
import org.kde.kirigami as Kirigami
import org.kde.kirigamiaddons.formcard as FormCard

// KDE-style preferences: FormCard sections, applied live (no OK/Apply for simple prefs).
// Each control reads the controller and writes back through a setter slot that validates;
// a rejected value shows as the field's status message.
FormCard.FormCardPage {
    id: page

    readonly property QtObject app: applicationWindow().app
    readonly property QtObject settings: app.settings

    title: i18n("Settings")

    FormCard.FormHeader { title: i18n("Watching") }
    FormCard.FormCard {
        FormCard.FormSpinBoxDelegate {
            label: i18n("Check for changes every (seconds)")
            from: 1; to: 300
            value: page.settings.refreshSeconds
            status: Kirigami.MessageType.Error
            statusMessage: page.settings.problem
            onValueModified: page.settings.setRefreshSeconds(value)
        }
        FormCard.FormDelegateSeparator {}
        FormCard.FormSpinBoxDelegate {
            label: i18n("Log lines to show")
            from: 50; to: 5000; stepSize: 50
            value: page.settings.journalLines
            onValueModified: page.settings.setJournalLines(value)
        }
    }

    FormCard.FormHeader { title: i18n("Library") }
    FormCard.FormCard {
        FormCard.FormSwitchDelegate {
            text: i18n("Show transient and missing services")
            description: i18n("Services the desktop creates for running apps, and services other units refer to that have no unit file.")
            checked: page.settings.showTransient
            onToggled: page.settings.setShowTransient(checked)
        }
    }

    FormCard.FormHeader { title: i18n("Unit files") }
    FormCard.FormCard {
        FormCard.FormButtonDelegate {
            text: i18n("Reload unit files")
            description: i18n("After editing a unit file: systemctl daemon-reload, system and user level.")
            icon.name: "document-revert"
            onClicked: page.app.services.daemonReload("all")
        }
    }
}
